import base64
import json
import time
import re

import httpx

from app.config import settings


ONEMAP_AUTH_URL = (
    "https://www.onemap.gov.sg/api/auth/post/getToken"
)

# In-memory token cache
_cached_token: str | None = settings.onemap_access_token or None
_cached_expiry: float | None = None


class OneMapAuthenticationError(Exception):
    """Raised when OneMap authentication fails."""


def _get_jwt_expiry(token: str) -> float | None:
    """Read the expiry claim from a JWT without verifying its signature."""

    try:
        payload = token.split(".")[1]
        payload += "=" * (-len(payload) % 4)

        decoded = base64.urlsafe_b64decode(payload)
        claims = json.loads(decoded)

        if not isinstance(claims, dict):
            return None

        expiry = claims.get("exp")

        if expiry is None or isinstance(expiry, bool):
            return None

        return float(expiry)

    except (IndexError, ValueError, TypeError, json.JSONDecodeError):
        return None


if _cached_token:
    _cached_expiry = _get_jwt_expiry(_cached_token)


async def _request_new_token(
    client: httpx.AsyncClient,
) -> str:
    """Authenticate with OneMap and cache the returned token."""

    global _cached_token, _cached_expiry

    if not settings.onemap_email or not settings.onemap_password:
        raise OneMapAuthenticationError(
            "OneMap email or password is not configured."
        )

    try:
        response = await client.post(
            ONEMAP_AUTH_URL,
            json={
                "email": settings.onemap_email,
                "password": settings.onemap_password,
            },
        )

        response.raise_for_status()
        data = response.json()

        token = data.get("access_token")
        expiry = data.get("expiry_timestamp")

        if not token or not expiry:
            raise OneMapAuthenticationError(
                "OneMap did not return a valid access token."
            )

        _cached_token = token
        _cached_expiry = float(expiry)

        return _cached_token

    except httpx.HTTPError as exc:
        raise OneMapAuthenticationError(
            "Unable to authenticate with OneMap."
        ) from exc

    except (ValueError, TypeError) as exc:
        raise OneMapAuthenticationError(
            "Invalid authentication response from OneMap."
        ) from exc



ONEMAP_SEARCH_URL = (
    "https://www.onemap.gov.sg/api/common/elastic/search"
)


class OneMapAPIError(Exception):
    """Raised when the OneMap Search API fails."""


def _is_authentication_error(data: dict) -> bool:
    """Identify authentication errors returned inside API responses."""

    error = data.get("error")

    if not isinstance(error, str):
        return False

    error = error.lower()

    return any(
        phrase in error
        for phrase in (
            "authentication token",
            "invalid authentication",
            "token expired",
            "token missing",
        )
    )


async def _search_onemap(
    client: httpx.AsyncClient,
    postal_code: str,
    token: str,
) -> dict:
    """Send a postal-code search request to OneMap."""

    try:
        response = await client.get(
            ONEMAP_SEARCH_URL,
            headers={
                "Authorization": token,
            },
            params={
                "searchVal": postal_code,
                "returnGeom": "Y",
                "getAddrDetails": "Y",
                "pageNum": 1,
            },
        )

        if response.status_code == 401:
            raise OneMapAuthenticationError(
                "OneMap rejected the access token."
            )

        response.raise_for_status()

        data = response.json()

        if not isinstance(data, dict):
            raise OneMapAPIError(
                "Unexpected response from OneMap."
            )

        return data

    except OneMapAuthenticationError:
        raise

    except httpx.HTTPError as exc:
        raise OneMapAPIError(
            "Unable to retrieve address information from OneMap."
        ) from exc

    except ValueError as exc:
        raise OneMapAPIError(
            "OneMap returned an invalid response."
        ) from exc


async def search_postal_code(
    postal_code: str,
    client: httpx.AsyncClient | None = None,
) -> dict | None:
    """
    Search OneMap using a six-digit postal code.

    Returns the exact matching address result,
    or None if no matching postal code exists.
    """

    if not isinstance(postal_code, str) or not re.fullmatch(
        r"\d{6}", postal_code
    ):
        raise ValueError(
            "Postal code must contain exactly six digits."
        )

    async def perform_search(
        http_client: httpx.AsyncClient,
    ) -> dict | None:

        token = await get_onemap_access_token(http_client)

        for attempt in range(2):
            try:
                data = await _search_onemap(
                    http_client,
                    postal_code,
                    token,
                )

            except OneMapAuthenticationError:
                if attempt == 1:
                    raise

                token = await get_onemap_access_token(
                    http_client,
                    force_refresh=True,
                )
                continue

            if _is_authentication_error(data):
                if attempt == 1:
                    raise OneMapAuthenticationError(
                        "OneMap rejected the renewed access token."
                    )

                token = await get_onemap_access_token(
                    http_client,
                    force_refresh=True,
                )
                continue

            if data.get("error"):
                raise OneMapAPIError(
                    f"OneMap Search API error: {data['error']}"
                )

            results = data.get("results")

            if not isinstance(results, list):
                raise OneMapAPIError(
                    "OneMap returned an unexpected search result."
                )

            for result in results:
                if (
                    isinstance(result, dict)
                    and str(result.get("POSTAL", "")).strip()
                    == postal_code
                ):
                    return result

            return None

        return None

    if client is not None:
        return await perform_search(client)

    async with httpx.AsyncClient(timeout=30.0) as new_client:
        return await perform_search(new_client)


async def get_onemap_access_token(
    client: httpx.AsyncClient | None = None,
    force_refresh: bool = False,
) -> str:
    """Return a usable cached token or request a fresh one."""

    global _cached_token, _cached_expiry

    token_is_valid = (
        _cached_token is not None
        and (
            _cached_expiry is None
            or time.time() < _cached_expiry - 300
        )
    )

    if not force_refresh and token_is_valid:
        return _cached_token

    if client is not None:
        return await _request_new_token(client)

    async with httpx.AsyncClient(timeout=30.0) as new_client:
        return await _request_new_token(new_client)
