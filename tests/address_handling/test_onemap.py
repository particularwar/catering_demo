import pytest
import json
import httpx
import base64

from app.services.address_handling import onemap
from app.services.address_handling.onemap import search_postal_code

@pytest.mark.parametrize(
    "postal_code",
    [
        "",
        "12345",
        "1234567",
        "12345A",
        "ABCDEF",
        "123 456",
        None,
        123456,
    ],
)
async def test_search_postal_code_rejects_invalid_input(
    postal_code,
):
    with pytest.raises(ValueError):
        await search_postal_code(postal_code)

@pytest.mark.asyncio
async def test_search_onemap_sends_correct_request():
    captured_request = None

    async def handler(request):
        nonlocal captured_request
        captured_request = request

        return httpx.Response(
            200,
            json={
                "found": 1,
                "results": [
                    {
                        "POSTAL": "123456",
                        "ADDRESS": "123 Example Road",
                    }
                ],
            },
        )

    transport = httpx.MockTransport(handler)

    async with httpx.AsyncClient(transport=transport) as client:
        result = await onemap._search_onemap(
            client,
            "123456",
            "test-token",
        )

    assert result["found"] == 1

    assert str(captured_request.url).startswith(
        onemap.ONEMAP_SEARCH_URL
    )

    assert captured_request.headers["Authorization"] == "test-token"

    assert dict(captured_request.url.params) == {
        "searchVal": "123456",
        "returnGeom": "Y",
        "getAddrDetails": "Y",
        "pageNum": "1",
    }

@pytest.mark.asyncio
async def test_search_postal_code_returns_exact_match(monkeypatch):
    async def fake_get_token(client, force_refresh=False):
        return "test-token"

    async def fake_search(client, postal_code, token):
        return {
            "found": 2,
            "results": [
                {
                    "POSTAL": "654321",
                    "ADDRESS": "Other Address",
                },
                {
                    "POSTAL": "123456",
                    "ADDRESS": "123 Example Road",
                    "BLK_NO": "123",
                    "ROAD_NAME": "Example Road",
                    "BUILDING": "Example Building",
                },
            ],
        }

    monkeypatch.setattr(
        onemap, "get_onemap_access_token", fake_get_token
    )
    monkeypatch.setattr(
        onemap, "_search_onemap", fake_search
    )

    result = await onemap.search_postal_code(
        "123456",
        client=object(),
    )

    assert result is not None
    assert result["POSTAL"] == "123456"
    assert result["ADDRESS"] == "123 Example Road"


@pytest.mark.asyncio
async def test_search_postal_code_returns_none_when_no_exact_match(
    monkeypatch,
):
    async def fake_get_token(client, force_refresh=False):
        return "test-token"

    async def fake_search(client, postal_code, token):
        return {
            "found": 1,
            "results": [
                {
                    "POSTAL": "654321",
                    "ADDRESS": "Other Address",
                }
            ],
        }

    monkeypatch.setattr(
        onemap, "get_onemap_access_token", fake_get_token
    )
    monkeypatch.setattr(
        onemap, "_search_onemap", fake_search
    )

    result = await onemap.search_postal_code(
        "123456",
        client=object(),
    )

    assert result is None

@pytest.mark.asyncio
async def test_search_onemap_raises_authentication_error_on_401():
    async def handler(request):
        return httpx.Response(401)

    transport = httpx.MockTransport(handler)

    async with httpx.AsyncClient(transport=transport) as client:
        with pytest.raises(onemap.OneMapAuthenticationError):
            await onemap._search_onemap(
                client,
                "123456",
                "invalid-token",
            )


@pytest.mark.asyncio
async def test_search_onemap_raises_api_error_on_server_failure():
    async def handler(request):
        return httpx.Response(500)

    transport = httpx.MockTransport(handler)

    async with httpx.AsyncClient(transport=transport) as client:
        with pytest.raises(onemap.OneMapAPIError):
            await onemap._search_onemap(
                client,
                "123456",
                "test-token",
            )

@pytest.mark.asyncio
async def test_search_onemap_raises_api_error_on_invalid_json():
    async def handler(request):
        return httpx.Response(
            200,
            content=b"not-json",
        )

    transport = httpx.MockTransport(handler)

    async with httpx.AsyncClient(transport=transport) as client:
        with pytest.raises(onemap.OneMapAPIError):
            await onemap._search_onemap(
                client,
                "123456",
                "test-token",
            )


@pytest.mark.asyncio
async def test_search_onemap_raises_api_error_on_non_dict_response():
    async def handler(request):
        return httpx.Response(
            200,
            json=["unexpected", "response"],
        )

    transport = httpx.MockTransport(handler)

    async with httpx.AsyncClient(transport=transport) as client:
        with pytest.raises(onemap.OneMapAPIError):
            await onemap._search_onemap(
                client,
                "123456",
                "test-token",
            )

@pytest.mark.asyncio
async def test_request_new_token_authenticates_and_caches_token(monkeypatch):
    expiry = 9999999999
    captured_request = None

    monkeypatch.setattr(
        onemap.settings, "onemap_email", "test@example.com"
    )
    monkeypatch.setattr(
        onemap.settings, "onemap_password", "test-password"
    )
    monkeypatch.setattr(onemap, "_cached_token", None)
    monkeypatch.setattr(onemap, "_cached_expiry", None)

    async def handler(request):
        nonlocal captured_request
        captured_request = request

        return httpx.Response(
            200,
            json={
                "access_token": "new-test-token",
                "expiry_timestamp": expiry,
            },
        )

    transport = httpx.MockTransport(handler)

    async with httpx.AsyncClient(transport=transport) as client:
        token = await onemap._request_new_token(client)

    assert token == "new-test-token"
    assert onemap._cached_token == "new-test-token"
    assert onemap._cached_expiry == float(expiry)

    assert captured_request.method == "POST"
    assert str(captured_request.url) == onemap.ONEMAP_AUTH_URL

    assert json.loads(captured_request.content) == {
        "email": "test@example.com",
        "password": "test-password",
    }

@pytest.mark.asyncio
async def test_request_new_token_rejects_missing_credentials(monkeypatch):
    monkeypatch.setattr(
        onemap.settings, "onemap_email", ""
    )
    monkeypatch.setattr(
        onemap.settings, "onemap_password", ""
    )

    async with httpx.AsyncClient() as client:
        with pytest.raises(onemap.OneMapAuthenticationError):
            await onemap._request_new_token(client)

@pytest.mark.asyncio
async def test_request_new_token_handles_http_failure(monkeypatch):
    monkeypatch.setattr(
        onemap.settings, "onemap_email", "test@example.com"
    )
    monkeypatch.setattr(
        onemap.settings, "onemap_password", "test-password"
    )

    async def handler(request):
        return httpx.Response(401)

    transport = httpx.MockTransport(handler)

    async with httpx.AsyncClient(transport=transport) as client:
        with pytest.raises(onemap.OneMapAuthenticationError):
            await onemap._request_new_token(client)

@pytest.mark.asyncio
async def test_request_new_token_rejects_invalid_response(monkeypatch):
    monkeypatch.setattr(
        onemap.settings, "onemap_email", "test@example.com"
    )
    monkeypatch.setattr(
        onemap.settings, "onemap_password", "test-password"
    )

    async def handler(request):
        return httpx.Response(
            200,
            json={"unexpected": "response"},
        )

    transport = httpx.MockTransport(handler)

    async with httpx.AsyncClient(transport=transport) as client:
        with pytest.raises(onemap.OneMapAuthenticationError):
            await onemap._request_new_token(client)


@pytest.mark.asyncio
async def test_get_onemap_access_token_reuses_valid_cache(monkeypatch):
    monkeypatch.setattr(onemap, "_cached_token", "cached-token")
    monkeypatch.setattr(
        onemap,
        "_cached_expiry",
        onemap.time.time() + 3600,
    )

    async def unexpected_refresh(client):
        pytest.fail("Token should not have been refreshed")

    monkeypatch.setattr(
        onemap, "_request_new_token", unexpected_refresh
    )

    token = await onemap.get_onemap_access_token(client=object())

    assert token == "cached-token"

@pytest.mark.asyncio
async def test_get_onemap_access_token_refreshes_expired_cache(monkeypatch):
    monkeypatch.setattr(onemap, "_cached_token", "expired-token")
    monkeypatch.setattr(
        onemap,
        "_cached_expiry",
        onemap.time.time() - 3600,
    )

    async def fake_refresh(client):
        return "refreshed-token"

    monkeypatch.setattr(
        onemap, "_request_new_token", fake_refresh
    )

    token = await onemap.get_onemap_access_token(client=object())

    assert token == "refreshed-token"

@pytest.mark.asyncio
async def test_get_onemap_access_token_supports_force_refresh(monkeypatch):
    monkeypatch.setattr(onemap, "_cached_token", "cached-token")
    monkeypatch.setattr(
        onemap,
        "_cached_expiry",
        onemap.time.time() + 3600,
    )

    async def fake_refresh(client):
        return "fresh-token"

    monkeypatch.setattr(
        onemap, "_request_new_token", fake_refresh
    )

    token = await onemap.get_onemap_access_token(
        client=object(),
        force_refresh=True,
    )

    assert token == "fresh-token"

@pytest.mark.asyncio
async def test_search_postal_code_refreshes_token_after_auth_failure(
    monkeypatch,
):
    token_calls = []
    search_calls = []

    async def fake_get_token(client, force_refresh=False):
        token_calls.append(force_refresh)

        if force_refresh:
            return "fresh-token"

        return "expired-token"

    async def fake_search(client, postal_code, token):
        search_calls.append(token)

        if token == "expired-token":
            raise onemap.OneMapAuthenticationError(
                "OneMap rejected the access token."
            )

        return {
            "found": 1,
            "results": [
                {
                    "POSTAL": "123456",
                    "ADDRESS": "123 Example Road",
                }
            ],
        }

    monkeypatch.setattr(
        onemap, "get_onemap_access_token", fake_get_token
    )
    monkeypatch.setattr(
        onemap, "_search_onemap", fake_search
    )

    result = await onemap.search_postal_code(
        "123456",
        client=object(),
    )

    assert result["POSTAL"] == "123456"
    assert token_calls == [False, True]
    assert search_calls == ["expired-token", "fresh-token"]

@pytest.mark.asyncio
async def test_search_postal_code_refreshes_token_on_api_auth_error(
    monkeypatch,
):
    token_calls = []
    search_calls = []

    async def fake_get_token(client, force_refresh=False):
        token_calls.append(force_refresh)

        return (
            "fresh-token" if force_refresh else "expired-token"
        )

    async def fake_search(client, postal_code, token):
        search_calls.append(token)

        if token == "expired-token":
            return {
                "error": "Authentication token expired",
                "found": 0,
                "results": [],
            }

        return {
            "found": 1,
            "results": [
                {
                    "POSTAL": "123456",
                    "ADDRESS": "123 Example Road",
                }
            ],
        }

    monkeypatch.setattr(
        onemap, "get_onemap_access_token", fake_get_token
    )
    monkeypatch.setattr(
        onemap, "_search_onemap", fake_search
    )

    result = await onemap.search_postal_code(
        "123456",
        client=object(),
    )

    assert result["POSTAL"] == "123456"
    assert token_calls == [False, True]
    assert search_calls == ["expired-token", "fresh-token"]

@pytest.mark.asyncio
async def test_search_postal_code_raises_error_if_refreshed_token_fails(
    monkeypatch,
):
    token_calls = []

    async def fake_get_token(client, force_refresh=False):
        token_calls.append(force_refresh)
        return "test-token"

    async def fake_search(client, postal_code, token):
        return {
            "error": "Authentication token expired",
            "found": 0,
            "results": [],
        }

    monkeypatch.setattr(
        onemap, "get_onemap_access_token", fake_get_token
    )
    monkeypatch.setattr(
        onemap, "_search_onemap", fake_search
    )

    with pytest.raises(onemap.OneMapAuthenticationError):
        await onemap.search_postal_code(
            "123456",
            client=object(),
        )

    assert token_calls == [False, True]

@pytest.mark.asyncio
async def test_search_postal_code_raises_api_error_from_response(
    monkeypatch,
):
    async def fake_get_token(client, force_refresh=False):
        return "test-token"

    async def fake_search(client, postal_code, token):
        return {
            "error": "Some API failure",
            "found": 0,
            "results": [],
        }

    monkeypatch.setattr(
        onemap, "get_onemap_access_token", fake_get_token
    )
    monkeypatch.setattr(
        onemap, "_search_onemap", fake_search
    )

    with pytest.raises(onemap.OneMapAPIError):
        await onemap.search_postal_code(
            "123456",
            client=object(),
        )

@pytest.mark.asyncio
async def test_search_postal_code_raises_api_error_if_results_is_not_a_list(
    monkeypatch,
):
    async def fake_get_token(client, force_refresh=False):
        return "test-token"

    async def fake_search(client, postal_code, token):
        return {
            "found": 1,
            "results": "invalid",
        }

    monkeypatch.setattr(
        onemap, "get_onemap_access_token", fake_get_token
    )
    monkeypatch.setattr(
        onemap, "_search_onemap", fake_search
    )

    with pytest.raises(onemap.OneMapAPIError):
        await onemap.search_postal_code(
            "123456",
            client=object(),
        )

@pytest.mark.asyncio
async def test_search_postal_code_raises_api_error_if_results_missing(
    monkeypatch,
):
    async def fake_get_token(client, force_refresh=False):
        return "test-token"

    async def fake_search(client, postal_code, token):
        return {
            "found": 0,
        }

    monkeypatch.setattr(
        onemap, "get_onemap_access_token", fake_get_token
    )
    monkeypatch.setattr(
        onemap, "_search_onemap", fake_search
    )

    with pytest.raises(onemap.OneMapAPIError):
        await onemap.search_postal_code(
            "123456",
            client=object(),
        )

@pytest.mark.asyncio
async def test_search_postal_code_does_not_retry_after_second_401(
    monkeypatch,
):
    token_calls = []
    search_calls = []

    async def fake_get_token(client, force_refresh=False):
        token_calls.append(force_refresh)
        return "test-token"

    async def fake_search(client, postal_code, token):
        search_calls.append(token)
        raise onemap.OneMapAuthenticationError(
            "OneMap rejected the access token."
        )

    monkeypatch.setattr(
        onemap, "get_onemap_access_token", fake_get_token
    )
    monkeypatch.setattr(
        onemap, "_search_onemap", fake_search
    )

    with pytest.raises(onemap.OneMapAuthenticationError):
        await onemap.search_postal_code(
            "123456",
            client=object(),
        )

    assert token_calls == [False, True]
    assert search_calls == ["test-token", "test-token"]

def test_get_jwt_expiry_returns_none_for_malformed_token():
    assert onemap._get_jwt_expiry("not-a-valid-jwt") is None

def test_get_jwt_expiry_extracts_expiry_from_valid_token():
    payload = base64.urlsafe_b64encode(
        json.dumps({"exp": 2000000000}).encode()
    ).decode().rstrip("=")

    token = f"header.{payload}.signature"

    assert onemap._get_jwt_expiry(token) == 2000000000.0

def test_get_jwt_expiry_returns_none_if_exp_missing():
    payload = base64.urlsafe_b64encode(
        json.dumps({"sub": "test-user"}).encode()
    ).decode().rstrip("=")

    token = f"header.{payload}.signature"

    assert onemap._get_jwt_expiry(token) is None

def test_get_jwt_expiry_returns_none_for_invalid_exp():
    payload = base64.urlsafe_b64encode(
        json.dumps({"exp": "not-a-timestamp"}).encode()
    ).decode().rstrip("=")

    token = f"header.{payload}.signature"

    assert onemap._get_jwt_expiry(token) is None

def test_get_jwt_expiry_returns_none_for_empty_payload():
    token = "header..signature"

    assert onemap._get_jwt_expiry(token) is None

def test_get_jwt_expiry_returns_none_for_invalid_base64():
    token = "header.%%%invalid%%%.signature"

    assert onemap._get_jwt_expiry(token) is None

def test_get_jwt_expiry_returns_none_for_null_exp():
    payload = base64.urlsafe_b64encode(
        json.dumps({"exp": None}).encode()
    ).decode().rstrip("=")

    token = f"header.{payload}.signature"

    assert onemap._get_jwt_expiry(token) is None

def test_get_jwt_expiry_returns_none_for_empty_exp():
    payload = base64.urlsafe_b64encode(
        json.dumps({"exp": ""}).encode()
    ).decode().rstrip("=")

    token = f"header.{payload}.signature"

    assert onemap._get_jwt_expiry(token) is None

def test_get_jwt_expiry_returns_none_for_invalid_json():
    payload = base64.urlsafe_b64encode(
        b"not-valid-json"
    ).decode().rstrip("=")

    token = f"header.{payload}.signature"

    assert onemap._get_jwt_expiry(token) is None

def test_get_jwt_expiry_returns_none_for_non_dict_payload():
    payload = base64.urlsafe_b64encode(
        json.dumps(["not", "a", "dictionary"]).encode()
    ).decode().rstrip("=")

    token = f"header.{payload}.signature"

    assert onemap._get_jwt_expiry(token) is None

def test_get_jwt_expiry_returns_none_for_boolean_exp():
    payload = base64.urlsafe_b64encode(
        json.dumps({"exp": True}).encode()
    ).decode().rstrip("=")

    token = f"header.{payload}.signature"

    assert onemap._get_jwt_expiry(token) is None