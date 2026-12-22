# Google Calendar Integration — Technical Handover

**Module:** Google Calendar API Integration  
**Purpose:** Connect the application to Google Calendar using OAuth 2.0, securely store credentials, and retrieve calendar events through read-only API access.

---

## 1. File-by-file breakdown

### Application files

#### `app/services/business_calendar/google_calendar.py`

**Responsibility: Google Calendar API service layer**

Handles communication with Google's Calendar API.

Responsibilities:
- Retrieve stored Google refresh-token credentials.
- Reconstruct Google OAuth credentials.
- Refresh expired access tokens.
- Retrieve events from a specified Google Calendar.
- Support configurable calendar IDs.
- Support date-range filtering through `time_min` and `time_max`.
- Handle paginated API responses.
- Return calendar event information to the calling application.

Important functions:

- `get_google_calendar_credentials(client_key)`
  - Retrieves the stored refresh token.
  - Reconstructs Google credentials.
  - Refreshes credentials when required.
  - Returns usable credentials.

- `list_google_calendar_events(client_key, time_min, time_max, calendar_id)`
  - Retrieves events from Google Calendar.
  - Uses the credentials associated with the supplied client key.
  - Supports event pagination.
  - Returns event data from the requested calendar and date range.

**Important:** `list_google_calendar_events()` is synchronous and uses HTTPX for API requests.

This file handles Google Calendar API communication. It does not initiate OAuth authentication or directly manage database persistence.

#### `app/config.py`

**Responsibility: Google OAuth configuration**

Contains the application settings required for Google authentication.

Google-specific settings:

- `google_client_id`
- `google_client_secret`
- `google_redirect_uri`
- `google_calendar_client_key`

The settings are loaded through the existing Pydantic Settings configuration system.

The client key identifies which stored Google credentials belong to a particular client. The current demo uses `cfk`.

Actual credentials are supplied through environment variables rather than hardcoded into application files.

#### `app/database.py`

**Responsibility: OAuth state and credential persistence**

Contains the SQLite functionality required by Google OAuth.

Database changes include two tables:

**`google_oauth_states`**

Stores temporary OAuth authentication state and PKCE information.

Used to:
- Associate an authentication request with its callback.
- Validate OAuth state.
- Retrieve the stored PKCE verifier during authorization-code exchange.

**`google_calendar_tokens`**

Stores Google Calendar authentication credentials.

Used to:
- Persist Google refresh tokens.
- Associate credentials with a client key.
- Retrieve stored credentials for subsequent API requests.
- Retain token metadata, including scopes and update information.

The database layer handles persistence only. It does not communicate directly with Google's Calendar API.

#### `app/main.py`

**Responsibility: Google OAuth HTTP endpoints**

Contains the HTTP endpoints that initiate and complete Google authentication.

Endpoints:

- `GET /auth/google`
  - Initiates the OAuth authorization process.
  - Generates OAuth state and PKCE information.
  - Stores the authentication state.
  - Redirects the user to Google's authorization page.

- `GET /auth/google/callback`
  - Receives Google's authorization callback.
  - Validates the authentication state.
  - Retrieves the PKCE verifier.
  - Exchanges the authorization code for Google credentials.
  - Checks that a refresh token was returned.
  - Saves the refresh token through the database layer.
  - Returns a success or failure response.

The callback does not retrieve calendar events. That functionality belongs to `google_calendar.py`.

### Environment and dependency files

#### `.env`

**Responsibility: Local OAuth credentials**

Contains the actual Google OAuth configuration values:

- Google client ID.
- Google client secret.
- Redirect URI.

Sensitive credentials are kept outside the application source code.

#### `requirements.txt`

**Responsibility: Authentication dependencies**

The following Google authentication packages were installed and added:

- `google-auth==2.63.7`
- `google-auth-oauthlib==1.6.0`

HTTPX is used for Google Calendar API communication.

---

## 2. Implementation details

### OAuth authentication

The integration uses Google's OAuth 2.0 authorization-code flow.

The authentication process includes:

- OAuth state generation and validation.
- PKCE code challenge and verifier.
- Authorization-code exchange.
- Refresh-token validation.
- Persistent refresh-token storage.

PKCE provides an additional security layer by ensuring that the authorization callback can only be completed using the verifier associated with the original authentication request.

### Credential management

Google credentials are not stored directly in application source files.

The refresh token is persisted in SQLite and associated with a client key.

When calendar events are requested:

1. The service retrieves the stored refresh token.
2. Google credentials are reconstructed.
3. The access token is refreshed when necessary.
4. The resulting credentials are used for API requests.

### Calendar event retrieval

The integration retrieves events through Google's Calendar API.

The event retrieval implementation supports:

- Configurable calendar ID.
- Date-range filtering.
- Paginated responses.
- Event identifiers.
- Event summaries.
- Start and end information.
- Event status.

The requested event fields include `id`, `summary`, `start`, `end` and `status`.

Both timed events and all-day events are supported.

---

## 3. Architecture and data flow

The integration separates HTTP authentication, database persistence and external API communication.

### OAuth authentication flow

1. The application loads OAuth settings from `app/config.py`.
2. `app/main.py` initiates the OAuth flow.
3. OAuth state and PKCE information are stored using `app/database.py`.
4. The user is redirected to Google.
5. Google redirects the user to the callback endpoint.
6. `app/main.py` exchanges the authorization code for credentials.
7. The refresh token is saved through `app/database.py`.

### Calendar event retrieval flow

1. An application component requests calendar events.
2. `google_calendar.py` retrieves the client's stored credentials.
3. `database.py` supplies the refresh token.
4. Google credentials are reconstructed and refreshed.
5. `google_calendar.py` sends requests to Google's Calendar API.
6. Event data is returned to the calling application.

### Responsibility boundaries

| Component | Responsibility |
|---|---|
| `config.py` | OAuth configuration |
| `main.py` | HTTP endpoints and OAuth flow |
| `database.py` | OAuth state and token persistence |
| `google_calendar.py` | Google Calendar API communication |
| Google Calendar API | External calendar event data |

---

## 4. Completed functionality

The following implementation work was completed and verified during development:

### Google Cloud configuration
- Google Cloud project configured.
- Google Calendar API enabled.
- OAuth consent configuration completed.
- Web OAuth client created.
- Redirect URI configured.
- Test user configured.

### Application authentication
- OAuth authorization endpoint implemented.
- OAuth callback endpoint implemented.
- State validation implemented.
- PKCE handling implemented.
- Authorization-code exchange implemented.
- Refresh-token validation implemented.
- Refresh-token persistence implemented.

### Database integration
- OAuth state storage implemented.
- Google refresh-token storage implemented.
- Token retrieval by client key implemented.

### Google Calendar API
- Credential reconstruction implemented.
- Access-token refresh implemented.
- Calendar event retrieval implemented.
- Configurable calendar ID supported.
- Date-range filtering supported.
- Pagination implemented.

### Live verification

The live Google Calendar connection was successfully tested.

The application:
- Completed Google OAuth authentication.
- Successfully saved a refresh token.
- Retrieved stored credentials.
- Successfully accessed Google Calendar.
- Retrieved 16 events during the recorded live test.

The retrieved events included both timed and all-day events.

---

## 5. Relevant project folder structure

The following reflects the relevant Google Calendar files and their locations established during development.

```text
app/
├── config.py
├── database.py
├── main.py
└── services/
    └── business_calendar/
        └── google_calendar.py

tests/
└── google_calendar/
    ├── test_google_config.py
    ├── test_google_calendar.py
    ├── test_google_oauth_state.py
    ├── test_google_calendar_tokens.py
    ├── test_google_calendar_credentials.py
    └── test_google_calendar_events.py

.env
requirements.txt
```

---

## 6. Important technical decisions and corrections

### Read-only access

The Google OAuth scope used is:

`https://www.googleapis.com/auth/calendar.readonly`

The integration retrieves calendar information but does not create, modify or delete Google Calendar events.

### Client-key-based credentials

Credentials are associated with a client key rather than being treated as one universal application credential.

The current demo uses `cfk`.

This allows the credential storage mechanism to distinguish between different clients.

### SQLite persistence

Refresh tokens and temporary OAuth state are stored in SQLite.

This avoids requiring the user to authenticate with Google every time the application needs to retrieve calendar events.

### PKCE implementation

PKCE code challenge and verifier handling were implemented as part of the OAuth flow.

The verifier is stored alongside the authentication state and used during authorization-code exchange.

### Synchronous event retrieval

An important implementation detail was clarified during development:

`list_google_calendar_events()` is a synchronous function, not an asynchronous function.

It must be called directly rather than wrapped in `asyncio.run()`.

### OAuth callback correction

An implementation error occurred where credentials were checked and saved before they had been assigned.

The callback was corrected to follow the proper sequence:

1. Exchange the authorization code.
2. Assign the returned credentials.
3. Check for the refresh token.
4. Save the refresh token.
5. Return the successful response.

The corrected callback was successfully tested.

---

## 7. Testing and verification

All Google Calendar tests were consolidated under `tests/google_calendar/`.

| Test file | Coverage |
|---|---|
| `test_google_config.py` | Google OAuth configuration |
| `test_google_calendar.py` | Google Calendar service |
| `test_google_oauth_state.py` | OAuth state and PKCE handling |
| `test_google_calendar_tokens.py` | Refresh-token persistence and retrieval |
| `test_google_calendar_credentials.py` | Credential reconstruction and refresh |
| `test_google_calendar_events.py` | Calendar event retrieval and pagination |

### Live API verification

The live connection test confirmed:

- OAuth authentication succeeded.
- Refresh-token persistence succeeded.
- Stored credentials could be retrieved.
- Google credentials could be refreshed.
- Calendar events could be retrieved successfully.

Recorded event retrieval result: **16 events**.

### Latest recorded automated test result

The full project test suite was run using:

`python -m pytest -v`

<badge color="success">21 passed</badge>

**Recorded result: 21 tests passed.**

---

**End of Google Calendar Integration Technical Handover.**