# AndersonAI — CFK WhatsApp Demo
# Master Technical Reference

**Revision:** 8 — Context-focused edition  
**Date:** 27 December 2026  
**Project:** Milestone 2 — WhatsApp Demo  
**Project status:** Milestone 2 development is ongoing  
**Repository:** https://github.com/particularwar/catering_demo  
**Document purpose:** Preserve project context that cannot reliably be inferred from source code.

---

# 1. Purpose and Source of Truth

This document records the project's architecture, responsibilities, business rules, important decisions, integration boundaries, known gaps and verification history.

Architectural and business decisions define intended system behaviour, responsibility boundaries and project constraints. They are distinct from implementation progress: recording a decision does not mean the corresponding functionality has been implemented, and implementing a feature does not by itself establish a new project-wide decision.

It is deliberately **not** a second copy of the source code or a file-by-file implementation manual.

## 1.1 Where information belongs

| Source | Authority and purpose |
|---|---|
| GitHub repository | Source of truth for committed implementation, current paths, tests, dependencies and repository structure. |
| Master Technical Reference | Source of truth for cross-module context, business rules, architectural intent, decisions, boundaries, known gaps and project-level status. |
| Module handovers under `docs/` | Historical development records and module-specific explanations. They may contain paths or implementation details superseded by later commits. |
| Active development chat | Working record for in-progress changes, uncommitted local work, decisions and test results not yet reflected in GitHub. |

This document contains no source code. Inspect the GitHub repository directly for implementation details. GitHub is the reference for committed implementation, while this document preserves the project context that code alone cannot communicate. When repository contents and an older handover disagree, use the repository for committed implementation facts. Preserve business rules and decisions here unless they have been explicitly changed.

**Repository sync caveat:** The GitHub repository may not be updated in real time. Recent local changes may not yet have been committed or pushed, so repository contents can lag behind the current working state. When that distinction matters, confirm whether the relevant work has been synced before treating the repository as fully up to date.

## 1.2 Repository reference

- Repository: https://github.com/particularwar/catering_demo
- Default branch: `main`
- The repository is public.
- The default branch is `main`.

## 1.3 Status conventions

- **Implemented:** The relevant implementation exists in the GitHub repository. Check repository sync status if recent local changes may not have been pushed.
- **Verified:** A test or manual integration result has been reported or observed; the evidence and date should be stated.
- **In progress:** Some implementation exists, but the agreed scope or final integration is not complete.
- **Planned:** Discussed or intended, but not established in code.
- **Unknown:** Available evidence does not establish the behaviour.

A module can be implemented within its own scope while the complete WhatsApp workflow remains unfinished.

---

# 2. Project Context

AndersonAI is being developed as a solo-operated AI automation service. The CFK WhatsApp Catering Demo is a functional demonstration of AI integrated with practical business systems.

The purpose of Milestone 2 is to establish reusable backend capabilities for WhatsApp communication, calendar availability, catering order calculations, address handling and persistence. These capabilities are being developed and tested as separate components before they are connected into a complete customer-facing workflow.

The demo is not intended to become a production catering-management platform, accounting system or payment-processing solution. It is a practical demonstration, not a production-scale platform. Keep the architecture understandable and appropriate for a solo developer. Build only what is necessary to demonstrate the intended functionality, while keeping modules sufficiently modular to extend later. A multi-agent architecture is not required.

## 2.1 Current module status

| Area | Status | Established scope |
|---|---|---|
| WhatsApp Integration | Implemented; manually verified | Meta webhook reception/verification, incoming-message normalisation, outgoing text and PDF delivery. |
| Google Calendar Integration | Implemented; manually and automatically verified | OAuth 2.0 with PKCE, refresh-token persistence and read-only event retrieval. |
| Business Calendar | Implemented; verified | Aggregates MOM, Google Calendar and AndersonAI-managed SQLite closures. |
| Order Processing | Implemented within its business-logic scope | Package lookup, headcount validation, subtotal, promotion eligibility and delivery-date validation. |
| OneMap | Implemented; automated tests reported | Authentication, token handling and exact six-digit postal-code search. Now located within Address Handling. |
| Address Handling | In progress | Converts OneMap results and customer-supplied details into the application's structured address model. |
| Order Persistence | Basic implementation present; tests reported | Saves/updates and retrieves a structured catering order in SQLite. Not a complete order lifecycle. |

## 2.2 Overall completion boundary

The existence of these backend components does not establish a complete end-to-end conversational ordering system.

The following are not established as completed integrations in the reviewed repository:

- AI conversation orchestration or Gemini integration.
- A complete WhatsApp-driven order collection workflow.
- A complete customer conversation/session lifecycle.
- A complete business dashboard or client administration interface.
- Invoice generation and delivery as part of an order workflow.
- PayNow QR generation or payment verification.
- Customer payment confirmation.
- Production deployment and operational monitoring.
- End-to-end integration of WhatsApp, order processing, address handling, calendar validation and persistence.

---

# 3. Architecture and Responsibilities

The application is a Python backend built around FastAPI, Pydantic and SQLite. External services are accessed through separate service modules. Business logic is kept independently testable where practical.

## 3.1 Logical architecture

```text
Customer
   |
   v
Meta WhatsApp Cloud API
   |
   v
FastAPI application (app/main.py)
   |
   +--> WhatsApp message normalisation and sending
   |
   +--> Google OAuth endpoints
   |
   +--> Business Calendar
   |       +--> MOM public holidays (data.gov.sg)
   |       +--> Google Calendar API
   |       +--> AndersonAI SQLite closures
   |
   +--> Order Processing
   |       +--> Package lookup
   |       +--> Pricing
   |       +--> Promotion eligibility
   |       +--> Delivery validation --> Business Calendar
   |
   +--> Address Handling
   |       +--> OneMap authentication and postal-code search
   |       +--> AddressDetails mapping/resolution
   |
   +--> SQLite persistence
           +--> OAuth state and tokens
           +--> Calendar closures
           +--> Orders
           +--> Conversations table (storage schema only)
```

This is a logical view of the available components. It does not imply that all branches are connected to the WhatsApp conversation flow.

## 3.2 Application and HTTP entry points

The reviewed `app/main.py` currently:

- Creates the FastAPI application.
- Initialises the SQLite database through the application lifespan.
- Defines `/` and `/health` endpoints.
- Defines GET and POST `/webhooks/whatsapp` endpoints directly.
- Defines GET `/auth/google` and GET `/auth/google/callback` endpoints.

**Repository observation:** The repository also contains `routers/whatsapp.py` and `routers/health.py` at the repository root. These define overlapping routes, but the reviewed `app/main.py` does not import or register those routers. Do not assume those separate router modules are active in the current application entry point.

## 3.3 Responsibility boundaries

| Component | Responsibility |
|---|---|
| FastAPI application | Application setup, lifespan/database initialisation and currently defined HTTP endpoints. |
| WhatsApp service | Meta API communication and incoming-message normalisation. |
| Google Calendar service | OAuth flow, credentials and event retrieval. |
| Business Calendar | Combines calendar sources and determines confirmed open/closed/unknown status. |
| Order Processing | Package, pricing, promotion and requested delivery-date business logic. |
| OneMap service | OneMap authentication, token handling and postal-code search. |
| Address Handling | Maps general address information and customer-supplied details into `AddressDetails`. |
| Database module | SQLite connections, schema initialisation and persistence functions. |
| Pydantic models | Structured order and address data and validation. |

Keep HTTP routing, external API communication, business rules and persistence separate. Do not create a router for functionality that can remain an internal service operation.

### Intended WhatsApp boundary

WhatsApp integration has two distinct responsibilities:

- **Router:** Meta webhook verification, incoming HTTP requests and HTTP responses.
- **Service:** WhatsApp message operations and communication with Meta's API.

WhatsApp API operations belong in the WhatsApp service, not in the application entry point or duplicated across other modules. The current repository observations in section 3.2 describe the implementation as reviewed for this revision; they do not change this intended responsibility boundary.

### AI and backend responsibilities

The intended conversational AI uses one conversational model connected to Python functions/tools. AI handles natural-language understanding, customer intent, order-information extraction, conversational context, requests for missing information, explanations of business rules, package recommendations and natural customer-facing communication.

Python/backend functionality remains authoritative for package and price lookup, required-field validation, delivery-date validation, address validation, promotion eligibility, price calculations, invoice generation and other business operations. AI must not invent prices, totals, package details or business rules. The backend returns structured results for the AI to explain to the customer.

---

# 4. Core Module Context

This section records what each component is responsible for and the important facts that affect other modules. Current source paths and detailed implementation are maintained in GitHub.

## 4.1 WhatsApp Integration

**Status:** Implemented; manual integration verification reported.

Uses the official Meta WhatsApp Cloud API and HTTPX. No third-party WhatsApp messaging provider is part of the agreed integration.

Established capabilities:

- GET webhook verification and POST webhook reception at `/webhooks/whatsapp`.
- Normalises Meta's nested webhook payload into message dictionaries containing sender, message ID, message type and text (text is `None` for non-text messages).
- Sends outgoing text messages.
- Uploads local PDF files to Meta and sends document messages using the returned media ID.
- Uses configured Meta API version `v27.0`.

The router/HTTP layer and reusable WhatsApp service have distinct responsibilities, even though the currently reviewed `app/main.py` defines the webhook handlers inline and a separate root-level router file also exists.

Manual verification recorded in the WhatsApp handover included webhook verification, public ngrok reachability, incoming test messages, outgoing text and actual PDF delivery. No dedicated WhatsApp automated test suite or automated pass count is established.

**Boundary:** The webhook currently normalises and prints incoming messages and returns a received response. This is not an AI conversation engine and does not itself invoke order processing, address handling, calendar validation, invoices or payment operations.

## 4.2 Google Calendar Integration

**Status:** Implemented; OAuth and live calendar retrieval were verified in earlier development records.

Uses OAuth 2.0 authorisation-code flow with PKCE and the read-only scope:

`https://www.googleapis.com/auth/calendar.readonly`

Established behaviour:

- OAuth state and PKCE verifier are stored temporarily in SQLite.
- The callback validates and consumes the state, exchanges the authorisation code, checks for a refresh token and persists it.
- The OAuth callback does not retrieve calendar events.
- Refresh tokens are associated with a client key; the current demonstration client key is `cfk`.
- `list_google_calendar_events()` is synchronous and retrieves paginated event data.
- The Business Calendar coordinator calls this synchronous function directly.

Google Calendar is read-only. Event creation, modification and deletion are outside the implemented scope.

## 4.3 Business Calendar

**Status:** Implemented; source aggregation and a live integration check were reported.

Uses three information sources:

1. MOM Singapore public holidays from data.gov.sg.
2. The client's Google Calendar.
3. AndersonAI-managed SQLite closure records.

**Agreed business decision:** MOM and Google Calendar dates are suggestions, not automatic business closures. They are intended to feed suggested dates into the Business Calendar, but the client decides which dates apply as actual business closures. AndersonAI does not decide that a public holiday or Google Calendar event automatically closes the client's business.

The existing implementation aggregates records from the sources through an asynchronous coordinator and returns a `BusinessCalendar` with independent status for each source (`success`, `error` or `incomplete`). This existing aggregation description must not be read as confirmation that client review and acceptance of suggested dates is implemented. The agreed client-decision rule is separate from the current implementation status. The Google Calendar and SQLite adapters remain synchronous.

`BusinessCalendar.is_open_on(date)` is tri-state:

- `False`: a matching confirmed business closure exists.
- `True`: no closure exists and all required sources succeeded.
- `None`: the calendar is incomplete, so open/closed status cannot be confirmed.

A matching recorded closure takes precedence even if another source is incomplete. A date outside the requested calendar range is rejected.

The tri-state behaviour above describes the current Business Calendar contract. The agreed client-decision rule means suggested MOM and Google Calendar dates must not be treated as confirmed client closures solely because they appear in those external sources.

### Calendar interpretation rules

- Cancelled Google events are ignored.
- Non-cancelled all-day Google events provide suggested closure dates for client consideration.
- Timed Google events are excluded.
- Google all-day event end dates are exclusive.
- Malformed all-day event data is treated as a calendar data error.
- Duplicate source dates are combined by date, retaining names and source identifiers; aggregation does not itself constitute the client's decision to close.
- MOM dataset coverage must include the requested range; insufficient coverage makes that source incomplete.
- SQLite supports one-off closures and recurring weekly rules, scoped by client key and effective date range.
- Business operating days are client-configurable. A client may define recurring weekly closure days, individual closure dates and recurring rules with applicable date ranges; no particular weekday is fixed.

### Timezone and range rules

- Business Calendar request ranges are inclusive.
- Google Calendar `timeMax` is exclusive.
- The coordinator constructs Singapore-timezone-aware boundaries using `Asia/Singapore` (`+08:00`), with the end boundary at midnight after the requested final date.
- The Google adapter forwards the supplied boundaries unchanged.

A client-facing interface for creating or managing weekly closure rules is not established.

**Responsibility boundary:** Business Calendar determines whether the business is confirmed open, confirmed closed or unknown on a given date. Delivery availability, delivery slots, lead times and order-date rules belong to the consuming business logic (currently Order Processing), not to Business Calendar.

## 4.4 Order Processing

**Status:** Implemented within the current business-logic scope.

The component is independently testable and does not depend on Gemini or WhatsApp.

Responsibilities:

- Package definitions and lookup.
- Headcount validation.
- Subtotal calculation.
- Promotion eligibility.
- Requested delivery-date validation through Business Calendar.

### Current CFK demonstration values

| Item | Value |
|---|---:|
| Super Value Buffet | S$16.00 per person |
| Healthier Choice Menu | S$18.80 per person |
| Special Nasi Lemak Buffet | S$22.00 per person |
| Promotion | Complimentary dessert platter |
| Promotion threshold | 30 people or more |
| Delivery area | Islandwide Singapore |
| Delivery window | 5:00 PM–7:00 PM |
| Delivery fee | Free |
| Earliest delivery eligibility | Next available business working day |
| Client key | `cfk` |

Pricing uses `Decimal` for the subtotal. Promotion eligibility is separate from subtotal calculation; no discount stacking or monetary discount system is established.

### Delivery rules

- The order date must be a confirmed open business day.
- Orders placed on a business working day are eligible for delivery on the next available business working day, as determined by the Business Calendar.
- No daily order cutoff applies. Orders may be placed at any time during an open business day.
- This next-available-working-day rule supersedes the previous requirement for one full working day of advance notice and applies project-wide, not only to Milestone 2.
- Delivery must be after the order date and on a confirmed open business day.
- Calendar data must be complete; unknown status fails validation safely.
- A later open delivery date is valid even if an earlier open date is available.
- The validator checks the requested date; it does not automatically choose the earliest date.
- CFK is closed on weekends; orders cannot be placed on weekends.

The configured delivery window is fixed at 5:00 PM–7:00 PM. Customers cannot select arbitrary delivery times. The current validator is date-based; a separate time-of-day cutoff or delivery-slot selection workflow is not established. The previous `advance_working_days=0` description is superseded by the updated business rule above.

## 4.5 OneMap and Address Handling

**OneMap status:** Existing postal-code search service, relocated into Address Handling.  
**Address Handling status:** In progress.

OneMap remains the external lookup layer. Its current repository path is:

`app/services/address_handling/onemap.py`

It is responsible for:

- Authenticating with the OneMap token endpoint using configured email/password.
- Caching the access token in memory.
- Reusing a token while it is outside a five-minute expiry safety margin.
- Refreshing once and retrying a search after an authentication failure.
- Searching using a six-digit numeric Singapore postal code.
- Returning the first result whose `POSTAL` field exactly matches the supplied postal code after trimming returned whitespace.
- Returning `None` when a successful search has no exact match.
- Distinguishing authentication errors from other API errors.

Invalid postal-code input raises `ValueError`. Authentication failures use `OneMapAuthenticationError`; other API failures use `OneMapAPIError`. A failed API request must not be treated as proof that a postal code is invalid.

The JWT expiry parser reads the `exp` claim but does not verify the JWT signature. The token cache is in memory and is not shared across application processes. Automated OneMap tests mock external HTTP calls; live OneMap verification with real credentials has not been established in the recorded handover.

### Structured address model

`app/models/order.py` now defines `AddressDetails`, used by `DeliveryDetails` in `CateringOrder`.

The model separates general address fields from additional customer-supplied details:

- Required: `postal_code`.
- Optional general fields: `block_number`, `road_name`, `building_name`, `full_address`.
- Optional customer field: `unit_number`.
- Additional customer details: `additional_details`, a dictionary of strings.

### Address service responsibilities

The agreed responsibility split is:

- `lookup_address(postal_code)` calls OneMap and maps its raw response into `AddressDetails`. It does not process customer input or fallback values.
- `resolve_address(...)` orchestrates address resolution by calling `lookup_address()`, merging OneMap data with customer-supplied fields, preserving unit number and additional details, and checking whether the resulting address has usable general details.

OneMap takes precedence wherever it supplies a usable value. Customer-supplied general fields fill gaps. Unit number and additional details remain customer-supplied fields. This is the settled architecture; implementation details should be checked in the repository and may lag behind this decision.

`resolve_address()` returns `None` when the resulting address has no usable general address details. The address service is not yet established as part of a complete WhatsApp conversation workflow.

The address service is not yet established as part of a complete WhatsApp conversation workflow. Unit-number collection is represented in the model and accepted by `resolve_address()`, but customer prompting and unit-number validation are not established.

## 4.6 Order Persistence

**Status:** Basic save/retrieve implementation present; automated tests are included in the repository.

The current `app/database.py` provides:

- `save_order(order_id, order)`: serialises a `CateringOrder` to JSON and inserts or updates the record by `order_id`.
- `get_order(order_id)`: retrieves and validates the stored JSON as a `CateringOrder`, or returns `None` when no record exists.

The `orders` table stores the order ID, customer phone, serialised order data, creation timestamp and update timestamp. Re-saving an existing ID updates its phone, order data and update timestamp.

The structured address is persisted as part of the `CateringOrder` JSON. Tests cover complete and partially populated addresses, retrieval of a missing order and updating an existing order.

This is basic order persistence, not a complete order lifecycle. Order ID generation, order status transitions, listing/searching orders, deletion, customer conversation persistence functions and dashboard access are not established by these functions.

---

# 5. Shared Contracts and Execution Model

The most important cross-module interfaces are:

| Interface | Responsibility | Execution |
|---|---|---|
| `normalize_incoming_messages(payload)` | Normalise Meta webhook messages | Sync |
| `send_whatsapp_text(recipient, message)` | Send WhatsApp text | Async |
| `send_whatsapp_document(recipient, file_path)` | Upload and send a PDF | Async |
| `generate_google_authorization_url()` | Start Google OAuth/PKCE flow | Sync |
| `exchange_google_authorization_code(code, code_verifier)` | Exchange OAuth code | Sync |
| `list_google_calendar_events(client_key, time_min, time_max, calendar_id)` | Retrieve Google events | Sync |
| `fetch_mom_public_holidays(client=None)` | Retrieve and validate MOM holidays | Async |
| `get_sqlite_closures(client_key, start_date, end_date)` | Retrieve SQLite closures | Sync |
| `get_business_calendar(client_key, start_date, end_date)` | Aggregate calendar sources | Async |
| `get_package(package_type, packages=...)` | Retrieve package definition | Sync |
| `calculate_subtotal(package_type, headcount=1)` | Calculate subtotal | Sync |
| `get_eligible_promotion(headcount, promotion=...)` | Determine promotion eligibility | Sync |
| `validate_delivery_date(order_date, delivery_date, config=...)` | Validate requested delivery date | Async |
| `get_onemap_access_token(client=None, force_refresh=False)` | Obtain/reuse OneMap token | Async |
| `search_postal_code(postal_code, client=None)` | Exact postal-code lookup | Async |
| `lookup_address(postal_code)` | Map OneMap result into `AddressDetails` | Async |
| `resolve_address(postal_code, ...)` | Resolve address with OneMap precedence and customer fallback | Async |
| `save_order(order_id, order)` | Insert/update a persisted order | Sync |
| `get_order(order_id)` | Retrieve a persisted order | Sync |

The application mixes synchronous and asynchronous operations. In particular, Google Calendar event retrieval and SQLite calendar access are synchronous; the Business Calendar coordinator and delivery validator are asynchronous. Do not wrap the synchronous Google Calendar function in `asyncio.run()` from the Business Calendar coordinator.

---

# 6. Persistence and Data Ownership

The application uses SQLite through `app/database.py`. The database path is resolved as `cfk.db` in the repository root. Database files are excluded from Git.

## 6.1 Current persistence areas

| Table | Purpose | Notes |
|---|---|---|
| `google_oauth_states` | Temporary OAuth state and PKCE verifier | State records are consumed and age-checked. |
| `google_calendar_tokens` | Client-associated Google refresh tokens and scopes | Keyed by client key. |
| `business_calendar_closures` | One-off client closures | Unique by client, date and name. |
| `business_calendar_weekly_rules` | Recurring weekly closure rules | Weekday plus effective date range. |
| `orders` | Persisted catering orders | JSON model payload plus order ID, phone and timestamps. |
| `conversations` | Conversation data storage schema | Table is created, but a corresponding conversation persistence workflow is not established. |

OneMap tokens are cached in process memory rather than persisted in SQLite.

## 6.2 Persistence boundaries

- `app/database.py` owns SQLite connection creation and database initialisation.
- Google Calendar functions use the shared database layer for OAuth state and refresh tokens.
- The SQLite calendar service uses the shared connection for one-off and recurring closures.
- Order persistence serialises and validates the Pydantic `CateringOrder` model.
- Address details are part of the order model and are persisted with the order JSON.
- The existence of the `conversations` table alone does not establish conversation storage behaviour.

Tests should use isolated temporary databases where database state is under test. Do not use or clean the real CFK database as part of automated tests.

---

# 7. Configuration, Secrets and External Services

`app/config.py` uses Pydantic Settings and reads `.env`.

The current settings cover:

- Application name, version and environment.
- Meta WhatsApp verification/access tokens, phone number ID and API version.
- Google OAuth client ID/secret, redirect URI and calendar client key.
- data.gov.sg API key, MOM dataset ID and endpoint.
- OneMap email, password and optional initial access token.

`.env` is excluded from Git. `.gitignore` also excludes virtual environments, Python cache/bytecode and SQLite database files. `app/config.py` is application source and must remain tracked.

**Repository observation:** The reviewed `.env.example` currently contains only `APP_NAME`, `APP_VERSION` and `ENVIRONMENT`. It does not yet document the integration settings available in `app/config.py`.

Never commit real credentials, tokens or passwords. The complete dependency list is maintained in `requirements.txt`; avoid duplicating a version-by-version dependency inventory here.

## 7.1 External services

| Service | Purpose |
|---|---|
| Meta WhatsApp Cloud API | Webhook delivery, text messages and PDF media delivery |
| ngrok | Public HTTPS tunnel for local development webhook testing |
| Google OAuth | Client authorisation |
| Google Calendar API | Read-only calendar event retrieval |
| data.gov.sg | MOM Singapore public-holiday dataset |
| OneMap Search API | Singapore postal-code search and general address data |

## 7.2 Agreed technology stack

| Component | Technology |
|---|---|
| Language | Python 3.15 |
| Application framework | FastAPI |
| Data validation | Pydantic |
| HTTP requests | HTTPX |
| AI provider | Google Gemini |
| Data storage | SQLite |
| PDF generation | ReportLab |
| QR generation | Segno or equivalent, if brought back into scope |
| Address lookup | OneMap API |
| Messaging | Meta WhatsApp Cloud API |
| Development environment | VS Code |

These are project technology decisions. The actual installed versions and dependencies remain defined by the repository.

## 7.3 Invoice and PayNow scope

### Invoice

- PDF invoices are intended to be generated from validated order information.
- The invoice must reflect the actual order total.
- Generating or sending an invoice does not mean an order has been paid.
- Payment must not be represented as verified without actual verification.
- Invoice generation and delivery are not established as implemented in the current end-to-end workflow.

### PayNow QR — postponed

The original demo requirement was a genuine, scannable PayNow QR addressed to the developer's personal DBS PayNow account, with a fixed demo amount of S$1.00, included in the PDF invoice. The invoice would display the actual order total independently of the S$1.00 QR amount.

**Current decision:** PayNow QR generation is postponed. Payment verification, transaction tracking, bank notifications, payment-status management and reconciliation are outside the demo scope. Whether PayNow QR returns to scope and when remains undecided.

---

# 8. Consolidated Business Rules

These are project-level rules that should remain visible even when implementation details are read directly from GitHub.

## 8.1 Project-wide design principles

- Keep the implementation appropriate for a solo-operated service and a functional demonstration.
- Separate HTTP routing, service operations/business logic, persistence and configuration responsibilities.
- Keep the application entry point focused; it should not become a dumping ground for unrelated functionality.
- Do not create routers for every module. Internal backend functionality may use reusable service functions where HTTP endpoints are unnecessary.
- Prefer straightforward, reusable functionality over unnecessary abstraction.
- Preserve established responsibility boundaries when extending the project.
- Avoid duplicated functionality, and check for existing implementations before developing new ones.
- Avoid adding files, folders, dependencies or abstractions without a practical reason.
- Avoid expanding a module's scope solely because a future module may need additional functionality.
- Completed modules should remain reusable components; reuse existing capabilities rather than rebuilding them.
- Modules communicate through defined inputs and outputs, and the customer-facing interaction must not be forced to follow the backend's internal operation order.
- The development roadmap is modular rather than a rigid waterfall plan. Modules may be developed independently when their dependencies allow.

## 8.2 CFK business assumptions

- CFK is a fictional Singapore catering business.
- Delivery coverage is islandwide Singapore.
- Delivery is free for the demo.
- The delivery window is fixed at 5:00 PM–7:00 PM; customers cannot choose arbitrary delivery times.
- CFK is closed on weekends. Orders placed on an open business working day are eligible for delivery on the next available business working day. There is no daily order cutoff.

### Catering packages and promotion

- Customers select a catering package and provide a headcount.
- Packages are priced per person.
- Individual dishes cannot be customised in the demo.
- The promotion is a complimentary dessert platter for orders of 30 or more people.
- Promotion eligibility is determined by the backend.

### Customer interaction and required information

- The chatbot is intended to behave like a helpful catering representative, not a rigid ordering form.
- Customers may provide order information in any order and may correct or change information already supplied.
- The customer name is optional.
- The phone number comes from the incoming WhatsApp sender identity.
- Delivery address, package, headcount and delivery date are required.
- Unit number is required where applicable.
- Email address and customer registration are not required.
- Special instructions and dish-level customisation are outside the demo scope.

## 8.3 Calendar rules

- MOM and Google Calendar provide suggested closure dates; clients decide which suggestions become actual business closures.
- AndersonAI does not automatically impose closures based on MOM public holidays or Google Calendar events.
- SQLite holds AndersonAI-managed client closure records, including one-off closures and recurring weekly rules.
- A successful empty source result is valid.
- A failed or incomplete required source means the calendar cannot confirm that an otherwise unmarked date is open.
- A confirmed client closure means the date is closed.
- A date with no confirmed closure is confirmed open only when the required calendar checks have completed successfully.
- Cancelled Google events are ignored; non-cancelled all-day events provide suggested closure dates; timed events are excluded.
- Google all-day event end dates are exclusive.
- SQLite weekly closure rules are configurable by weekday and effective dates; they are not hardcoded to a particular weekday.
- Business Calendar date ranges are inclusive; Google API `timeMax` is exclusive.
- Singapore timezone is `Asia/Singapore`.

## 8.4 Order and pricing rules

- Default headcount is 1.
- Supplied headcount must be a positive whole number; booleans are not valid headcounts.
- Subtotal is package price per person multiplied by headcount.
- Monetary subtotal calculations use `Decimal`.
- The complimentary dessert platter promotion is eligible at 30 people or more.
- Promotion eligibility is separate from subtotal calculation; no discount stacking system is established.

## 8.5 Delivery rules

- Delivery is configured as islandwide Singapore, 5:00 PM–7:00 PM, free delivery.
- The order date must be a confirmed open business day.
- Orders placed on an open business working day are eligible for delivery on the next available business working day.
- There is no daily order cutoff; orders may be placed at any time during an open business day.
- This rule supersedes the previous requirement for one full working day of advance notice.
- The requested delivery date must be after the order date and confirmed open; calendar completeness is required, and unknown status fails validation safely.
- A later open delivery date is permitted even if an earlier open date is available.
- CFK is closed on weekends; orders cannot be placed on weekends.
- No automatic earliest-date selection or delivery-slot workflow is established.

## 8.6 Address rules

- OneMap lookup input is a string of exactly six numeric digits.
- Only the first exact `POSTAL` match is returned; multiple exact matches are not classified as ambiguous.
- No exact match returns `None`; API failure raises an error and must not be treated as an invalid postal code.
- OneMap general address fields take precedence over customer-supplied values where present in `resolve_address()`.
- Customer-supplied general fields may fill gaps where OneMap returns no value.
- Unit number and additional details are customer-supplied fields, separate from general OneMap address data.
- No customer residence verification, free-form address matching or unit-number validation is established.

---

# 9. Known Gaps and Unresolved Repository Observations

This section prevents the document from overstating current capabilities and highlights facts that need to be reconciled during normal development.

## 9.1 End-to-end workflow gaps

- Incoming WhatsApp messages are normalised and printed; an AI conversation workflow is not established.
- WhatsApp is not yet shown calling Order Processing, Address Handling, Business Calendar or order persistence.
- No complete customer order lifecycle is established.
- No invoice/payment workflow or completed business dashboard is established.
- No production deployment configuration is established.

## 9.2 Module-specific limitations

- Google Calendar is read-only.
- Business Calendar has no established client-facing closure-rule management interface.
- Order Processing does not select a delivery date automatically or manage delivery slots.
- Order persistence currently provides save/update and get by ID only; it is not a full order-management system.
- The `conversations` table exists, but conversation persistence functions/workflow are not established.
- OneMap token caching is process-local; JWT expiry parsing does not verify token signatures.
- Live OneMap API verification with real credentials is not established in the recorded test evidence.

## 9.3 Address Handling responsibilities

The responsibility split is established:

- `lookup_address()` handles external address data retrieval and mapping. It calls OneMap, converts the raw response into `AddressDetails`, and does not process customer input or fallback values.
- `resolve_address()` orchestrates application-level address resolution. It calls `lookup_address()`, merges OneMap data with customer-provided fields, preserves unit number and additional details, and checks whether the resulting address has usable general details.

OneMap takes precedence wherever it supplies a usable value. Customer input fills gaps. This is the agreed architecture and should not be treated as an unresolved design decision.

## 9.4 Router duplication

The root-level `routers/whatsapp.py` and `routers/health.py` exist, while `app/main.py` defines the corresponding endpoints directly and does not register those router modules. This is a current repository observation, not an instruction to refactor immediately.

## 9.5 Environment example gap

The committed `.env.example` contains only the three general application settings. Integration configuration keys in `app/config.py` are not represented there yet.

---

## 9.6 Unresolved matters

- **Client-specific calendar configuration:** Client-specific weekly closure days, individual closure dates and effective date ranges are established requirements. Clients decide which MOM and Google Calendar suggestions become actual closures. The client-facing process for reviewing suggestions and managing confirmed closure rules is not established.
- **PayNow QR:** Postponed. Whether it returns to scope and when remains undecided.

---

# 10. Testing and Verification Record

Do not infer that a test passed merely because its test file exists. Preserve the distinction between automated tests, manual integration checks and unverified live services.

## 10.1 Latest reported full-suite result

**167 passed** was reported in the Address Handling development chat on 27 December 2026.

This is the latest user-reported full-project result available for this revision. It was not independently rerun as part of the documentation update. The previous Master Technical Reference recorded 136 passed before Address Handling and Order Persistence changes.

## 10.2 Current test areas visible in GitHub

- Google Calendar OAuth, credentials, tokens and event retrieval.
- MOM holidays, Business Calendar aggregation and SQLite calendar rules.
- Order Processing package lookup, headcount, pricing, promotions and delivery validation.
- OneMap postal-code search and authentication behaviour.
- Address mapping/resolution and OneMap error propagation.
- Structured order model and order persistence.

The current Address Handling test directory contains tests for `address_handling`, `address_lookup`, OneMap and order persistence. Detailed test code and exact test cases remain in GitHub.

## 10.3 Previously recorded integration verification

- WhatsApp: webhook verification, ngrok reachability, incoming messages, outgoing text and actual PDF delivery were manually verified against the Meta test environment.
- Google Calendar: OAuth flow, refresh-token persistence and live event retrieval were previously verified; a live test recorded 16 events.
- Business Calendar: a live January 2027 check previously reported all three required sources (`mom`, `google`, `sqlite`) as successful.
- OneMap: automated tests mock external HTTP calls. Live verification using real OneMap credentials has not been established.

---

# 11. Maintenance Rules

1. Use GitHub to inspect implementation, tests, dependencies and file paths before making implementation claims. Check whether recent local work has been committed and pushed, because the repository may not reflect the latest working state.
2. Do not add commit-specific review metadata to this document.
3. Keep this document focused on project context: architecture, responsibilities, business rules, important decisions, interfaces, dependencies, status and known gaps.
4. Do not copy source code, exhaustive file-by-file breakdowns, complete directory trees or detailed test-case inventories into this document. Those belong in GitHub.
5. When a new module or major change is completed, update the relevant context here and remove or revise any superseded statements elsewhere in the document.
6. Preserve historical decisions only when they still explain a current constraint or important correction. Do not retain stale implementation details merely for completeness.
7. Distinguish committed implementation from uncommitted local work and user-reported test results from independently rerun tests.
8. Do not mark a capability complete merely because a model, table, service or test file exists. Confirm its actual implemented scope and integration boundary.
9. Do not make architectural changes as part of a documentation update.
10. Return the complete updated Master Technical Reference when revising it.

**End of Master Technical Reference.**
