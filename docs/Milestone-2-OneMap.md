# AndersonAI — Milestone 2
# Module 5: OneMap Postal-Code Lookup
## Technical Handover

**Project:** AndersonAI / CFK WhatsApp Demo  
**Milestone:** Milestone 2  
**Module:** 5  
**Implementation status:** Completed — postal-code lookup scope  
**Handover status:** Prepared  
**Latest reported verification:** 40 module tests passed; 136 full-project tests passed.

---

## 1. Module Overview

The OneMap service integrates with the Singapore Land Authority's OneMap Search API.

The implemented purpose is to accept a Singapore six-digit postal code and retrieve the associated address information.

The service provides the general address information associated with the postal code, such as:

- Postal code.
- Block number.
- Road name.
- Building name.
- Full address.

The service does not collect or verify apartment unit numbers.

### Important scope clarification

The original development brief described a broader address-validation service supporting:

- Matching.
- Ambiguous results.
- Unmatched results.
- Free-form address searches.
- Building and road-name comparisons.

The implementation was subsequently narrowed to postal-code lookup.

These broader address-matching capabilities are **not implemented** and must not be documented as completed functionality.

The current module should be understood as **OneMap Postal-Code Lookup**, not a complete customer-address validation system.

---

## 2. File-by-File Breakdown

| File | Responsibility |
|---|---|
| `app/config.py` | OneMap credential and token configuration |
| `app/services/onemap.py` | OneMap authentication, token caching, postal-code search and result handling |
| `tests/test_onemap.py` | Automated tests for OneMap functionality |

The implementation reuses the existing HTTPX dependency.

No additional router, database table or external library was introduced for this module.

The service is independently callable by other application components.

---

## 3. Configuration

The existing Pydantic Settings configuration was extended to support OneMap.

The relevant settings are:

- `onemap_email`
- `onemap_password`
- `onemap_access_token`

Responsibilities:

- Email and password are used to obtain a OneMap access token.
- An optional configured access token can be used as the initial cached token.
- Credentials and tokens are configuration values, not hardcoded application secrets.

The actual values must be supplied through the existing environment configuration.

No real credentials or tokens should be included in source control or technical documentation.

---

## 4. OneMap API Integration

### Authentication endpoint

`POST https://www.onemap.gov.sg/api/auth/post/getToken`

The authentication request supplies:

- `email`
- `password`

A successful response provides an `access_token` and expiry information.

### Search endpoint

`GET https://www.onemap.gov.sg/api/common/elastic/search`

The search request uses:

| Parameter | Value |
|---|---|
| `searchVal` | Supplied six-digit postal code |
| `returnGeom` | `Y` |
| `getAddrDetails` | `Y` |
| `pageNum` | `1` |

The access token is supplied through the `Authorization` request header without a `Bearer` prefix.

The service requests address details and geometry from OneMap.

---

## 5. Authentication and Token Handling

The service maintains an in-memory token cache.

Relevant implementation elements:

- `_cached_token`
- `_cached_expiry`
- `_get_jwt_expiry(token)`
- `_request_new_token(client)`
- `get_onemap_access_token(client, force_refresh=False)`

### Token handling behaviour

1. An existing configured token may be loaded when the module initializes.
2. JWT expiry information is extracted from the token where available.
3. A cached token is reused while it remains sufficiently far from expiry.
4. Tokens approaching expiry are refreshed.
5. A forced refresh bypasses normal cache reuse.
6. Newly obtained tokens are cached.

The cache uses a five-minute expiry safety margin.

If the JWT expiry cannot be determined, the implementation permits the cached token to be used until an authentication failure indicates that refresh is necessary.

### JWT parsing

`_get_jwt_expiry()` decodes the JWT payload to read its `exp` claim.

It does not verify the JWT signature.

Malformed tokens, missing expiry claims, invalid payloads and non-numeric expiry values are handled without allowing parsing errors to crash the service.

### Authentication recovery

The search operation supports one authentication refresh and retry.

Authentication failure may be identified through:

- HTTP 401 responses.
- Authentication-related error messages in the OneMap response body.

The service refreshes the token and retries once.

A second authentication failure raises `OneMapAuthenticationError`.

No unlimited retry loop is implemented.

---

## 6. Postal-Code Search Behaviour

Main public service function:

`search_postal_code(postal_code, client=None)`

### Input validation

The service requires a string containing exactly six numeric digits.

Examples of rejected inputs include:

- Empty string.
- Five-digit postal code.
- Seven-digit postal code.
- Alphabetic characters.
- Embedded spaces.
- `None`.
- Integer input.

Invalid input raises `ValueError`.

### Search result handling

After receiving a successful OneMap response:

1. The service checks that `results` is a list.
2. It examines the returned results.
3. It identifies a result whose `POSTAL` value exactly matches the supplied postal code.
4. It returns the first exact matching result.
5. If no exact match exists, it returns `None`.

Postal-code comparison strips surrounding whitespace from the returned `POSTAL` value.

The service does not classify multiple candidates as ambiguous. It selects the first exact postal-code match.

It does not perform additional comparisons against customer-entered building, road, block or unit information.

### Return contract

| Outcome | Behaviour |
|---|---|
| Valid postal code with exact result | Returns the matching OneMap result dictionary |
| Valid postal code without exact result | Returns `None` |
| Invalid postal-code input | Raises `ValueError` |
| Authentication failure | Raises `OneMapAuthenticationError` |
| Other API failure | Raises `OneMapAPIError` |

The returned result contains the fields supplied by OneMap. The service does not currently convert the response into a separate application-specific address model.

---

## 7. Error Handling

Two dedicated exceptions are implemented:

- `OneMapAuthenticationError`
- `OneMapAPIError`

### Authentication errors

Used for authentication failures, including:

- Missing credentials.
- Authentication HTTP errors.
- Missing access token in the authentication response.
- HTTP 401 from the Search API.
- Repeated authentication failure after token refresh.
- Authentication-related error responses from OneMap.

### API errors

Used for non-authentication API failures, including:

- Search HTTP errors.
- Invalid JSON responses.
- Unexpected JSON response structures.
- General API error responses.
- Missing or invalid `results` structure.

A valid search with no exact postal-code match returns `None`.

This is deliberately different from an API failure.

A failed API request must not be interpreted as evidence that the postal code is invalid.

---

## 8. Architecture and Data Flow

The current implementation follows this flow:

```text
Calling application component
          |
          v
search_postal_code(postal_code)
          |
          v
Validate six-digit input
          |
          v
get_onemap_access_token()
          |
          v
OneMap authentication/token cache
          |
          v
OneMap Search API
          |
          v
Inspect returned results
          |
          v
Exact POSTAL match?
       /       \
     Yes        No
      |          |
      v          v
 Return result  Return None
```

Authentication failures may trigger one token refresh and search retry.

The service can receive an injected HTTPX client, allowing tests and other callers to control HTTP communication.

When no client is supplied, the service manages its own asynchronous HTTPX client.

No conversational logic is implemented here.

---

## 9. Testing and Verification

Test file:

`tests/test_onemap.py`

Test command:

```bash
pytest tests/test_onemap.py -v
```

**Latest reported result: 40 passed.**

### Test coverage

The test suite covers:

**Input validation**
- Empty postal code.
- Incorrect postal-code lengths.
- Alphabetic characters.
- Embedded spaces.
- Null input.
- Non-string input.

**Search behaviour**
- Correct request parameters.
- Correct authentication header.
- Exact postal-code match.
- No exact match.
- Unexpected search result structures.
- Generic API response errors.

**Authentication**
- Successful token retrieval.
- Token caching.
- Cached token reuse.
- Expired token refresh.
- Forced refresh.
- Missing credentials.
- Authentication HTTP failures.
- Missing access token.
- JWT expiry parsing.

**Authentication recovery**
- HTTP 401 triggers refresh and retry.
- Response-body authentication errors trigger refresh and retry.
- Repeated authentication failure raises the expected exception.
- The search is not retried indefinitely.

**API failures**
- HTTP 500.
- Invalid JSON.
- Non-dictionary JSON.
- Missing results.
- Results with an unexpected type.

External HTTP calls are mocked in automated tests.

The test suite does not establish live OneMap API verification using real credentials.

### Full-project regression

Command:

```bash
pytest -v
```

**Latest reported result: 136 passed.**

This was the reported full-project regression result after the OneMap implementation was completed.

---

## 10. Dependencies and Integration Boundaries

### Existing dependencies reused

- HTTPX.
- Pydantic Settings.
- Python standard library modules for JSON, Base64, regular expressions and time handling.
- Pytest and existing asynchronous testing conventions.

No additional runtime dependency was introduced.

### Integration boundary

OneMap is responsible for:

- Authentication.
- Token handling.
- Postal-code search.
- Extracting the exact matching result.
- Reporting API and authentication failures.

It does not own:

- WhatsApp communication.
- Customer conversation handling.
- Asking for missing postal codes.
- Unit-number collection.
- Order lifecycle management.
- Delivery-date validation.
- Customer residence verification.

Other modules may consume the returned address information.

---

## 11. Known Limitations

The following functionality is not established as implemented:

- General free-form address search.
- Building-name search.
- Road-name search.
- Matching classifications.
- Ambiguous candidate handling.
- Application-specific normalised address data model.
- Customer conversation integration.
- Automatic prompting for a missing postal code.
- Unit-number collection.
- Address persistence.
- Live OneMap API verification with real credentials.

The service returns the matching OneMap result dictionary rather than a dedicated address data structure.

Token caching is in memory and is not shared across separate application processes.

---

## 12. Relationship to Future Address Lookup

A separate Address Lookup module may consume the existing OneMap service.

Its expected responsibility would be to support the customer address workflow:

1. Obtain the customer's mandatory postal code.
2. Request the postal code if missing.
3. Call `search_postal_code()`.
4. Make the returned general address information available to the order workflow.
5. Handle additional details, such as unit number, separately.

The future module should reuse the existing OneMap service rather than duplicate its API communication or authentication logic.

This integration is a future capability, not part of the completed OneMap implementation.

---

## 13. Current Relevant Project Structure

The following paths are established for this module:

```text
app/
├── config.py
└── services/
    └── onemap.py

tests/
└── test_onemap.py
```

This is the module-specific structure, not a complete representation of the current project filesystem.

---

## 14. Completion Summary

| Area | Status |
|---|---|
| OneMap authentication | Completed |
| Token caching and refresh | Completed |
| Six-digit postal-code validation | Completed |
| Postal-code search | Completed |
| Exact postal-code result matching | Completed |
| API and authentication error handling | Completed |
| Automated OneMap tests | Completed — 40 passed |
| Full-project regression | Passed — 136 passed |
| Live API verification | Not established |
| General address matching | Not implemented |
| Customer conversation integration | Not implemented |
| Address Lookup module | Separate future work |

**Final implementation scope:** A standalone OneMap service that authenticates with the OneMap API, searches using a six-digit Singapore postal code, returns the first exact postal-code result and handles relevant authentication and API failures.

The original broader address-validation requirements must not be treated as completed functionality.

**End of Module 5 — OneMap Postal-Code Lookup Technical Handover.**