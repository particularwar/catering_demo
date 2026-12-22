The key architectural distinction is that the WhatsApp integration has **two separate files with different responsibilities**: the router handles HTTP and Meta webhooks; the service handles WhatsApp message processing and API communication. They are complementary layers, not duplicate implementations.

Below is the technical handover, limited to the WhatsApp development history and details established in this chat. It distinguishes actual implementation and manual verification from automated test coverage.

# WhatsApp Integration — Technical Handover

## 1. Module Overview

The WhatsApp integration connects the FastAPI application to the Meta WhatsApp Cloud API.

It supports:

- Meta webhook verification.
- Receiving incoming WhatsApp webhook events.
- Extracting and normalising incoming messages.
- Identifying the sender.
- Sending outgoing WhatsApp text messages.
- Uploading PDF documents to Meta.
- Sending uploaded PDF documents to WhatsApp recipients.

The implementation separates HTTP routing from WhatsApp service logic.

**Architecture:**

- `app/routers/whatsapp.py` — HTTP and webhook layer.
- `app/services/whatsapp.py` — WhatsApp processing and API communication layer.
- `app/config.py` — WhatsApp configuration and credentials.
- `app/main.py` — FastAPI application setup and router registration.

---

## 2. File-by-File Breakdown

### `app/routers/whatsapp.py`

**Responsibility:** HTTP and Meta webhook integration.

This file handles incoming HTTP requests from Meta and delegates WhatsApp-related processing to the service layer.

Responsibilities established during development:

- Handles Meta webhook verification through GET requests.
- Receives incoming webhook events through POST requests.
- Passes incoming webhook payloads to the WhatsApp service layer.
- Returns appropriate HTTP responses to Meta.
- Keeps HTTP-specific handling separate from WhatsApp API communication.

The webhook verification process checks the verification parameters supplied by Meta, including:

- Webhook mode.
- Verification token.
- Challenge value.

A successful verification returns the challenge supplied by Meta. An incorrect verification token returns HTTP 403, while an invalid verification request returns HTTP 400.

The POST endpoint receives Meta webhook payloads and delegates message processing rather than containing the WhatsApp service implementation itself.

**Interactions:**

- Receives HTTP requests from Meta.
- Uses configuration supplied through the application settings.
- Delegates incoming payload processing to `app/services/whatsapp.py`.
- Is registered with the FastAPI application through `app/main.py`.

### `app/services/whatsapp.py`

**Responsibility:** WhatsApp message processing and communication with the Meta Cloud API.

This file contains the reusable WhatsApp functionality.

It handles three principal operations.

**A. Incoming message normalisation**

Function: `normalize_incoming_messages(payload)`

Accepts the raw webhook payload received from Meta and extracts incoming message information.

It traverses the nested Meta webhook structure:

- Entry
- Changes
- Value
- Messages

For each incoming message, it extracts:

| Field          | Purpose                                               |
| -------------- | ----------------------------------------------------- |
| `sender`       | WhatsApp number of the message sender                 |
| `message_id`   | Meta's unique message identifier                      |
| `message_type` | Type of incoming WhatsApp message                     |
| `text`         | Text body when the incoming message is a text message |

The function returns a list of normalised message dictionaries.

For text messages, the text body is extracted. For other message types, the text field remains `None`.

This creates a simpler internal representation of incoming messages instead of requiring other application components to understand Meta's nested webhook structure.

**B. Outgoing text messages**

Function: `send_whatsapp_text(recipient, message)`

Sends a text message through the Meta WhatsApp Cloud API.

Responsibilities:

- Constructs the WhatsApp messages endpoint using the configured API version and phone number ID.
- Adds the access token to the HTTP authorization header.
- Constructs the outgoing text-message payload.
- Sends the request using HTTPX's asynchronous HTTP client.
- Checks the HTTP response for errors.
- Returns the JSON response from Meta.

The outgoing message is addressed to an individual recipient.

**C. Outgoing PDF documents**

Function: `send_whatsapp_document(recipient, file_path)`

Uploads a local PDF document to Meta and then sends that document to a WhatsApp recipient.

The operation consists of two API requests:

1. Upload the PDF to Meta's media endpoint.
2. Send a document message using the media ID returned by the upload operation.

Responsibilities:

- Accepts a recipient and local PDF file path.
- Uses `pathlib.Path` to handle and validate the file path.
- Checks that the PDF exists before attempting an upload.
- Uploads the file as `application/pdf`.
- Extracts the returned media ID.
- Raises an error if Meta does not return a media ID.
- Sends the document message using the media ID.
- Includes the original PDF filename in the outgoing document payload.
- Checks the HTTP response for errors.
- Returns the final message response from Meta.

The function accepts a string or `Path` object as its file path.

**Interactions:**

- Reads WhatsApp settings from `app/config.py`.
- Uses HTTPX for asynchronous requests.
- Communicates directly with the Meta Graph API.
- Is available to other application components through the service layer.

### `app/main.py`

**Responsibility:** FastAPI application entry point and integration.

During the initial webhook implementation, the webhook verification and receiving functionality was handled directly in the main application file.

As the integration developed, responsibilities were separated into the dedicated WhatsApp router and service files.

The main application remains responsible for the FastAPI application setup and registering the WhatsApp router.

This keeps WhatsApp-specific HTTP handling out of the main application entry point.

### `app/config.py`

**Responsibility:** Centralised application configuration.

The settings class uses `pydantic-settings` and loads environment variables from `.env`.

The WhatsApp-related settings established during development are:

| Setting                    | Purpose                                              |
| -------------------------- | ---------------------------------------------------- |
| `whatsapp_verify_token`    | Token used during Meta webhook verification          |
| `whatsapp_access_token`    | Authorization token for Meta Cloud API requests      |
| `whatsapp_phone_number_id` | Identifies the WhatsApp phone number used by the API |
| `whatsapp_api_version`     | Configures the Meta Graph API version                |

The configured default API version is `v27.0`.

The service layer imports the settings object rather than hardcoding credentials or configuration values into its functions.

### `.env`

**Responsibility:** Local environment configuration.

Contains the actual WhatsApp configuration values:

- Webhook verification token.
- WhatsApp access token.
- WhatsApp phone number ID.
- WhatsApp API version.

The file is excluded from Git through `.gitignore`.

Credentials and access tokens are not embedded in the WhatsApp service implementation.

### `.gitignore`

**Responsibility:** Excludes local and sensitive files from version control.

The `.env` file is ignored so that local credentials are not committed.

An important correction during development was made concerning `config.py`: it is application source code and must remain trackable. It must not be treated as a sensitive environment file.

### `requirements.txt`

**Responsibility:** Python dependency declarations.

HTTPX was included as a dependency for asynchronous communication with the Meta Graph API.

The WhatsApp service uses HTTPX for both outgoing text messages and PDF upload/document delivery.

---

## 3. Architecture and Data Flow

### A. Incoming webhook flow

The incoming message flow is:

1. A customer sends a WhatsApp message.
2. Meta receives the message.
3. Meta delivers a webhook event to the configured callback URL.
4. The request reaches the FastAPI application through the public ngrok HTTPS tunnel during local development.
5. `app/routers/whatsapp.py` receives the POST request.
6. The router delegates the incoming payload to `app/services/whatsapp.py`.
7. `normalize_incoming_messages()` extracts and normalises the message information.
8. The resulting message data is available in a consistent internal format.

**Data flow:**

`Customer WhatsApp → Meta Cloud API → ngrok → FastAPI → WhatsApp Router → WhatsApp Service → Normalised Message`

### B. Outgoing text flow

1. An application component calls `send_whatsapp_text()`.
2. The service retrieves the relevant WhatsApp settings.
3. It constructs the Meta API request.
4. HTTPX sends the request to the Meta messages endpoint.
5. The service checks the response and returns Meta's JSON response.

**Data flow:**

`Application Component → WhatsApp Service → HTTPX → Meta Cloud API → Recipient`

### C. Outgoing PDF flow

1. An application component calls `send_whatsapp_document()`.
2. The service validates the local PDF file.
3. The PDF is uploaded to Meta's media endpoint.
4. Meta returns a media ID.
5. The service constructs a document message referencing that media ID.
6. The message is sent through Meta's messages endpoint.
7. The service returns the resulting API response.

**Data flow:**

`Application Component → WhatsApp Service → PDF Upload → Meta Media ID → Document Message → Recipient`

### D. Relationship with other application modules

The WhatsApp service provides a communication interface that other application components can use without directly implementing Meta API requests.

Potential integration points include:

- A conversation or AI component calling the text-message function to send responses.
- An order-processing component supplying order information to a conversation component.
- An invoice component generating a PDF and passing its file path to the document-message function.
- A persistence component storing sender identifiers, message information, or order-related records when integrated.

These are architectural integration points. They do not imply that the corresponding workflows were implemented as part of this WhatsApp development.

---

## 4. Data Models and Interfaces

No dedicated WhatsApp database model or persistent WhatsApp data model was established during this development.

The incoming normalisation function produces ordinary Python dictionaries.

The established internal message representation contains:

| Field          | Data represented                                  |
| -------------- | ------------------------------------------------- |
| `sender`       | Sender's WhatsApp number                          |
| `message_id`   | Meta message identifier                           |
| `message_type` | Incoming message type                             |
| `text`         | Text body, or `None` when the message is not text |

The normalisation function returns a list, allowing a single webhook payload to contain multiple incoming messages.

The outgoing functions accept:

| Function                   | Inputs                             |
| -------------------------- | ---------------------------------- |
| `send_whatsapp_text()`     | Recipient number and message text  |
| `send_whatsapp_document()` | Recipient number and PDF file path |

Both outgoing functions are asynchronous.

No WhatsApp-specific database tables, migrations, or changes to the existing database models were established in this module's development.

---

## 5. Dependencies and External Interfaces

### Python dependencies

| Dependency        | Purpose                               |
| ----------------- | ------------------------------------- |
| FastAPI           | HTTP application and webhook routing  |
| Pydantic Settings | Environment-based configuration       |
| HTTPX             | Asynchronous HTTP requests to Meta    |
| pathlib           | PDF path handling and file validation |

### External services

**Meta WhatsApp Cloud API**

Used for:

- Webhook verification and event delivery.
- Sending text messages.
- Uploading PDF media.
- Sending PDF document messages.

The configured API version is `v27.0`.

**ngrok**

Provides a public HTTPS tunnel to the locally running FastAPI application during development.

**Meta webhook subscription**

The application-level webhook configuration alone did not result in successful account event delivery. The Messaging account also needed to be subscribed to the application.

The account-level subscription was successfully established through Meta's `subscribed_apps` endpoint, using the Messaging account ID.

---

## 6. Completed Functionality

The following functionality was implemented and verified during development.

| Functionality                               | Status    |
| ------------------------------------------- | --------- |
| Meta WhatsApp test environment configured   | Completed |
| Webhook verification                        | Completed |
| Public webhook callback through ngrok       | Completed |
| Meta account-level application subscription | Completed |
| Incoming WhatsApp webhook reception         | Completed |
| Incoming message extraction                 | Completed |
| Normalised incoming message representation  | Completed |
| Sender identification                       | Completed |
| Outgoing WhatsApp text messages             | Completed |
| PDF upload to Meta                          | Completed |
| Outgoing WhatsApp PDF document delivery     | Completed |

The integration successfully handled the complete communication cycle required for these operations: receiving webhook events, extracting message data, sending text messages, and delivering PDF documents.

---

## 7. Testing and Verification

### A. Webhook verification

The local webhook verification endpoint was tested.

A successful verification returned the challenge value supplied in the request.

The incorrect-token and invalid-request response handling was established in the webhook implementation.

### B. Public endpoint verification

The FastAPI application was exposed through ngrok.

The public health endpoint returned:

- Status: `healthy`
- Environment: `development`

This confirmed that the public tunnel could reach the running application.

### C. Incoming WhatsApp messages

Actual WhatsApp messages were sent to the configured test number.

The Meta webhook successfully delivered incoming events to the FastAPI application after the Messaging account subscription was established.

The incoming message data was successfully extracted, including:

- Sender number.
- Message ID.
- Message type.
- Text body.

The normalisation process was also tested with actual incoming message content.

### D. Outgoing text messages

The outgoing text-message function was implemented and tested against the Meta WhatsApp Cloud API.

The function successfully sent messages through the configured test environment.

### E. PDF document delivery

The PDF upload and delivery process was tested against the actual WhatsApp test environment.

The PDF was successfully uploaded to Meta, referenced using the returned media ID, and delivered to the recipient.

The recipient confirmed receiving the actual PDF in WhatsApp.

This was a real delivery test, not a mocked or simulated result.

### F. Automated test coverage

No dedicated WhatsApp automated test file or comprehensive automated WhatsApp test-suite result was established in the development history covered here.

The verification recorded above consists of manual integration testing against the running FastAPI application and Meta WhatsApp Cloud API.

No automated test pass count is claimed for this module.

---

## 8. Important Technical Decisions and Corrections

### Separation of router and service responsibilities

The WhatsApp integration uses two files because HTTP handling and WhatsApp communication are separate concerns.

- The router handles HTTP requests and webhook interactions.
- The service handles message normalisation and Meta API communication.

This separation avoids duplicating WhatsApp logic inside the router or the main application file.

### Centralised configuration

WhatsApp credentials and API configuration are loaded through `app/config.py` from environment variables.

This avoids embedding credentials in service functions.

### Environment-file handling

The `.env` file is ignored by Git.

A correction was made during development to ensure that `config.py` remains part of the application source code and is not ignored.

### Asynchronous API communication

HTTPX's asynchronous client is used for outgoing Meta API requests.

Both text and document delivery functions are asynchronous.

### PDF delivery uses Meta media upload

PDF documents are not sent by passing a local file path directly to the messages endpoint.

The implemented process uploads the PDF first, obtains a Meta media ID, and then sends a document message referencing that ID.

### PDF file validation

The document function validates that the local file exists before uploading it.

It also checks that Meta returns a media ID before attempting document delivery.

### Messaging account subscription

Webhook delivery required an account-level application subscription in addition to the webhook configuration.

The successful subscription was confirmed by Meta returning:

`{"success": true}`

---

## 9. Current Relevant Project Structure

The following shows the WhatsApp-related files and their surrounding application context established during this development.

```
catering_demo/
│
├── app/
│   ├── __init__.py
│   ├── main.py
│   ├── config.py
│   ├── database.py
│   │
│   ├── models/
│   │   └── order.py
│   │
│   ├── routers/
│   │   └── whatsapp.py
│   │
│   └── services/
│       └── whatsapp.py
│
├── .venv/
├── .env
├── .env.example
├── .gitignore
├── requirements.txt
└── cfk.db
```

**WhatsApp-specific files:**

- `app/routers/whatsapp.py`
- `app/services/whatsapp.py`
- `app/config.py` — shared application configuration, including WhatsApp settings.
- `app/main.py` — application setup and router registration.
- `.env` — local WhatsApp configuration values.
- `.gitignore` — excludes `.env`.
- `requirements.txt` — includes HTTPX.

The remaining files shown provide project context; their inclusion does not imply that they were modified as part of the WhatsApp module.

---

## 10. Final Module Record

The WhatsApp integration established in this development consists of a working FastAPI-to-Meta Cloud API connection with separated routing and service layers.

The implemented functionality was manually verified against the actual Meta WhatsApp test environment.

The module supports incoming webhook events, normalised message extraction, outgoing text communication, and actual PDF document delivery.

The router and service files have distinct responsibilities and form the WhatsApp integration boundary within the application.

No WhatsApp-specific database schema or persistence layer was introduced as part of this development.