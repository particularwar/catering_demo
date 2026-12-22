# AndersonAI — Business Calendar
## Complete Technical Handover

**Module:** Business Calendar  
**Project:** AndersonAI / CFK Catering Demo  
**Status:** Completed  
**Latest full test result:** 41 passed

---

# 1. File-by-file breakdown

## 1.1 Application implementation files

### `app/services/business_calendar/business_calendar.py`

**Status:** Created during this development.

**Responsibility:** Central Business Calendar coordinator.

This is the main module that combines the three calendar sources into one unified business calendar.

**Classes and data models:**

- `CalendarSourceState`
  - A Literal type defining the supported source states: `success`, `error`, and `incomplete`.

- `CalendarSourceStatus`
  - A frozen dataclass representing the status of an individual calendar source.
  - Stores the source status, optional coverage boundaries and an error description.

- `BusinessCalendar`
  - A frozen dataclass representing the combined calendar.
  - Contains the client key, requested date range, combined non-working dates and individual source statuses.
  - Provides `is_complete` to determine whether all required sources succeeded.
  - Provides `is_open_on()` to determine the status of a requested date.

**Important function:**

`get_business_calendar(client_key, start_date, end_date)`

An asynchronous coordinator that:

1. Validates the requested date range.
2. Retrieves MOM public holidays.
3. Retrieves Google Calendar events.
4. Retrieves AndersonAI-managed SQLite closures.
5. Interprets applicable Google Calendar all-day events.
6. Records the outcome of each source independently.
7. Combines the closure records.
8. Merges duplicate dates and their associated information.
9. Sorts the final results.
10. Returns a `BusinessCalendar` object, including source status information.

**Google event interpretation:**

- Cancelled events are ignored.
- Non-cancelled all-day events are treated as closures.
- Timed events are excluded.
- Google Calendar's exclusive all-day end date is respected.
- Malformed all-day event data raises `CalendarDataError`.

**`BusinessCalendar.is_open_on()` result:**

| Return value | Meaning |
|---|---|
| `True` | Confirmed open |
| `False` | Confirmed closed |
| `None` | Unknown because the calendar is incomplete |

A matching closure takes precedence: if a date is present in the combined closure records, it is closed.

If no closure exists but a required source failed or is incomplete, the result is unknown rather than assumed open.

The method also rejects invalid date types and dates outside the requested calendar range.

---

### `app/services/business_calendar/sqlite_calendar.py`

**Status:** Created during this development.

**Responsibility:** AndersonAI-managed business closure storage and retrieval.

This file handles closure information maintained by AndersonAI rather than obtained from external calendar providers.

**Implemented functionality:**

- Store individual closure dates.
- Store recurring weekly closure rules.
- Retrieve applicable closures over a requested date range.
- Apply recurring rules to the relevant dates.
- Support configurable weekdays.
- Support effective start and end dates for recurring rules.
- Keep records isolated by client key.
- Handle duplicate closure information.

**Important interface:**

`get_sqlite_closures(client_key, start_date, end_date)`

Retrieves applicable closures for a particular client and date range.

Returns a tuple of `NonWorkingDate` records with the source identified as `sqlite`.

**Recurring weekly rules:**

The weekday is configurable. It is not hardcoded to Wednesday.

The implementation uses Python's weekday numbering:

| Number | Weekday |
|---:|---|
| 0 | Monday |
| 1 | Tuesday |
| 2 | Wednesday |
| 3 | Thursday |
| 4 | Friday |
| 5 | Saturday |
| 6 | Sunday |

For example, when a client informs AndersonAI that their business closes every Wednesday, a weekly rule can be stored for that weekday. The same mechanism supports any other weekday.

The rule can also have an effective date range, so it does not have to apply indefinitely.

**Interaction with other files:**

- Uses the existing SQLite infrastructure in `app/database.py`.
- Returns closure records using the shared `NonWorkingDate` model from `MOM_holidays.py`.
- Is called by `business_calendar.py` during calendar aggregation.

---

### `app/services/business_calendar/MOM_holidays.py`

**Status:** Existing implementation reused by this development. No modification to this file was established.

**Responsibility:** Singapore public holiday retrieval and validation.

**Classes and data models:**

- `CalendarDataError`
  - Exception used for calendar data errors.

- `NonWorkingDate`
  - Frozen dataclass containing:
    - `date`
    - `name`
    - `source`

- `MomHolidayCalendar`
  - Frozen dataclass containing the holiday records and the coverage boundaries.

**Important functions:**

- `fetch_mom_public_holidays(client)`
  - Asynchronously retrieves public holiday information from data.gov.sg.
  - Supports an optional HTTPX asynchronous client.
  - Handles pagination and validates the returned dataset.
  - Returns a `MomHolidayCalendar`.

- `require_coverage(start_date, end_date)`
  - Checks whether the requested date range is covered by the retrieved holiday dataset.
  - Raises `CalendarDataError` when coverage is insufficient.

**Established dataset information:**

- Dataset ID: `d_8ef23381f9417e4d4254ee8b4dcdb176`
- Previously verified coverage: 1 January 2020 through 31 December 2027.
- Previously verified retrieval: 104 records.

**Interaction with other files:**

- Uses the configured data.gov.sg API key.
- Supplies the shared `NonWorkingDate` data model.
- Is called by `business_calendar.py`.

---

### `app/services/business_calendar/google_calendar.py`

**Status:** Existing implementation reused by this development. No modification to this file was established.

**Responsibility:** Google Calendar event retrieval.

The Google Calendar OAuth integration and event retrieval were already implemented before this Business Calendar coordinator was developed.

**Important functions:**

- `get_google_calendar_credentials(client_key)`
  - Retrieves stored credentials for a client.
  - Reconstructs usable Google credentials.
  - Handles access-token refresh.

- `list_google_calendar_events(client_key, time_min, time_max, calendar_id="primary")`
  - Retrieves Google Calendar events.
  - Supports a configurable calendar ID.
  - Uses the supplied date boundaries.
  - Handles paginated results.
  - Returns event data to the calling application.

**Important interface details:**

- The function is synchronous.
- It uses HTTPX for Google Calendar API requests.
- The Business Calendar coordinator calls it directly.
- The coordinator supplies timezone-aware ISO-8601 date boundaries.
- The adapter forwards the supplied values as `timeMin` and `timeMax`.

The adapter does not itself decide which events represent business closures. That interpretation belongs to `business_calendar.py`.

---

### `app/database.py`

**Status:** Existing file modified during this development.

**Responsibility:** SQLite database initialization and connection management, including the Business Calendar tables.

**Business Calendar database additions:**

Two tables were introduced.

**`business_calendar_closures`**

Stores individual closure records.

Used for one-off business closure dates.

**`business_calendar_weekly_rules`**

Stores recurring weekly closure rules.

Used for configurable weekly closure days, including their applicable effective date ranges.

The existing database connection and initialization infrastructure is reused rather than introducing a separate database system for the calendar.

**Interaction with other files:**

- `sqlite_calendar.py` uses the database infrastructure and the two tables.
- `business_calendar.py` receives the closure records through the SQLite service.

---

## 1.2 Test files

### `tests/business_calendar/test_business_calendar.py`

**Status:** Developed and modified during this implementation.

**Responsibility:** Tests the central Business Calendar coordinator and its behaviour.

Coverage established during development includes:

- Calendar aggregation.
- Source status handling.
- Successful, failed and incomplete source outcomes.
- `BusinessCalendar.is_complete`.
- `BusinessCalendar.is_open_on()`.
- Closed-date precedence.
- Unknown status when calendar data is incomplete.
- Date type validation.
- Requested date-range validation.
- Google all-day event interpretation.
- Cancelled event handling.
- Timed event exclusion.
- Exclusive all-day end-date handling.
- Singapore timezone boundary construction.

The Singapore timezone test verifies that the coordinator constructs the expected ISO-8601 boundaries with the `+08:00` offset.

**Latest recorded result:** 15 passed.

---

### `tests/business_calendar/test_sqlite_calendar.py`

**Status:** Developed during this implementation.

**Responsibility:** Tests the AndersonAI-managed SQLite closure functionality.

Coverage established:

- One-off closure records.
- Weekly recurring closure rules.
- Configurable weekdays.
- Effective date ranges.
- Client-specific record isolation.
- Duplicate closure handling.
- Retrieval over requested date ranges.

The SQLite tests use an isolated temporary database fixture, keeping test records separate from the actual CFK database.

**Latest recorded result:** 5 passed.

---

### `tests/business_calendar/google_calendar/test_google_calendar_events.py`

**Status:** Existing Google Calendar event test file, with additional verification introduced during this development.

**Responsibility:** Tests the Google Calendar event retrieval adapter.

Existing coverage includes:

- Event retrieval.
- Credential retrieval through mocked credentials.
- Paginated responses.

Additional verification introduced during this development checks that the HTTP request preserves the supplied `timeMin` and `timeMax` values, including the `+08:00` timezone offset.

**Latest recorded result:** 2 passed.

The confirmed path is:

`tests/business_calendar/google_calendar/test_google_calendar_events.py`

---

### `tests/business_calendar/test_mom_holidays.py`

**Status:** Present in the Business Calendar test layout. Its creation or modification during this chat was not independently established.

It provides test coverage for the MOM holiday adapter.

No additional changes to this file are claimed here.

---

## 1.3 Other files and database records

### `cfk.db`

**Status:** Existing SQLite database used during development.

The Business Calendar schema additions are initialized through `app/database.py`.

Temporary test data used against the actual CFK database was manually cleaned up. No temporary test records remained after that cleanup.

### `app/config.py` and `.env`

The MOM API key was already configured through the existing settings and environment configuration.

No modification to either file specifically for this Business Calendar implementation was established.

---

# 2. Implementation details and interfaces

## 2.1 Shared closure data model

The calendar sources use a common `NonWorkingDate` representation.

It contains:

| Field | Purpose |
|---|---|
| `date` | Date of the closure |
| `name` | Closure description |
| `source` | Origin of the closure |

The source identifies whether the record originated from MOM, Google Calendar or SQLite.

This allows the coordinator to combine records without requiring downstream consumers to understand each provider's original data structure.

## 2.2 Source status model

Each required source has an individual `CalendarSourceStatus`.

Supported states:

| State | Meaning |
|---|---|
| `success` | Source retrieval and validation succeeded |
| `error` | Source encountered an error |
| `incomplete` | Source data did not provide sufficient coverage or completeness |

The status also supports optional coverage boundaries and an error description.

The required source identifiers are:

- `mom`
- `google`
- `sqlite`

The calendar is complete only when all three required sources are present and successful.

This distinction is important because an empty successful result is not equivalent to a failed source.

For example, SQLite returning no closures is valid. It does not mean the SQLite source failed.

## 2.3 Business Calendar result

The `BusinessCalendar` object contains:

- Client key.
- Requested start date.
- Requested end date.
- Combined closure records.
- Source status information.

It exposes two important interfaces:

**`is_complete`**

Determines whether all required sources succeeded.

**`is_open_on(target_date)`**

Returns the confirmed open/closed/unknown status for a date inside the requested range.

The tri-state result prevents an incomplete calendar from incorrectly treating a date as confirmed open.

## 2.4 Date-range behaviour

The coordinator validates that the requested start date is not later than the end date.

The requested calendar range is inclusive from the start date through the end date.

Google Calendar uses an exclusive `timeMax` boundary. To retrieve all events through the requested end date, the coordinator uses midnight immediately after that end date.

This avoids losing all-day events that occur on the final requested date.

## 2.5 Dependencies

The implementation uses the following established dependencies and standard-library facilities:

| Dependency | Purpose |
|---|---|
| HTTPX | MOM and Google Calendar HTTP requests |
| SQLite | AndersonAI-managed closure persistence |
| `dataclasses` | Immutable calendar data models |
| `datetime` | Date and time boundaries |
| `zoneinfo` | Singapore timezone |
| `typing.Literal` | Source status type definition |
| `asyncio` | Asynchronous coordinator execution |

The MOM adapter is asynchronous, while the Google event retrieval and SQLite retrieval interfaces are synchronous. The central coordinator is asynchronous.

---

# 3. Architecture and data flow

## 3.1 Overall architecture

The Business Calendar has three source adapters and one central coordinator.

The sources are:

1. MOM public holidays.
2. Google Calendar.
3. AndersonAI SQLite calendar.

The coordinator retrieves their information, normalises it into a common closure representation, tracks source status, and returns a combined calendar.

## 3.2 Data flow

**MOM source**

1. `business_calendar.py` requests MOM holiday information.
2. `MOM_holidays.py` retrieves the dataset from data.gov.sg.
3. The retrieved data is validated.
4. Coverage is checked against the requested range.
5. Valid holiday records are returned to the coordinator.

**Google Calendar source**

1. `business_calendar.py` calculates the requested Singapore-local time boundaries.
2. It calls `list_google_calendar_events()`.
3. `google_calendar.py` retrieves the client's stored credentials.
4. It sends the event request to Google Calendar.
5. Paginated event results are returned.
6. `business_calendar.py` interprets non-cancelled all-day events as closures.

**SQLite source**

1. `business_calendar.py` requests closures for the client and date range.
2. `sqlite_calendar.py` queries the existing SQLite database.
3. One-off closures are retrieved.
4. Weekly rules are evaluated against the requested dates and effective date ranges.
5. Applicable closure records are returned to the coordinator.

**Aggregation**

1. The coordinator receives records from all three sources.
2. It records each source's status independently.
3. Closure records are combined.
4. Duplicate dates are merged, preserving associated closure information.
5. Results are sorted.
6. A `BusinessCalendar` object is returned.

## 3.3 Relationship with other application modules

The Business Calendar provides a reusable answer to whether a business is open or closed on a date.

It can potentially be consumed by downstream functionality such as order processing or delivery availability logic.

However, this development established the Business Calendar service itself. It did not implement delivery-date calculations, delivery slots, lead times, cutoffs or order-processing integration.

The coordinator is therefore the boundary between calendar information and any future consumer of that information.

---

# 4. Completed functionality

The following functionality was implemented and verified during this development.

| Capability | Status |
|---|---|
| MOM holiday retrieval and validation | Complete |
| MOM coverage checking | Complete |
| Google Calendar event retrieval integration | Complete |
| Google all-day event interpretation | Complete |
| Cancelled Google event exclusion | Complete |
| Timed Google event exclusion | Complete |
| Google exclusive end-date handling | Complete |
| AndersonAI one-off closure storage | Complete |
| AndersonAI recurring weekly closure rules | Complete |
| Configurable recurring weekdays | Complete |
| Effective dates for recurring rules | Complete |
| Client-specific SQLite closure isolation | Complete |
| Combined three-source calendar | Complete |
| Duplicate closure merging | Complete |
| Independent source status tracking | Complete |
| Partial-data handling | Complete |
| Tri-state open/closed/unknown result | Complete |
| Date-range validation | Complete |
| Singapore timezone handling | Complete |

## 4.1 Recurring closure requirement

The recurring closure implementation supports a client informing AndersonAI that their business is closed on a particular weekday every week.

The selected weekday is configurable. Wednesday was only an example, not a fixed rule.

The closure rule is stored in AndersonAI's SQLite calendar and evaluated whenever the coordinator requests a relevant date range.

This is an implemented storage and evaluation mechanism. The client-facing submission interface was not part of this development.

---

# 5. Current relevant project folder structure

The following reflects the confirmed Business Calendar-related structure established during this chat.

```text
catering_demo/
│
├── app/
│   ├── database.py
│   │
│   └── services/
│       └── business_calendar/
│           ├── business_calendar.py
│           ├── google_calendar.py
│           ├── MOM_holidays.py
│           └── sqlite_calendar.py
│
├── tests/
│   └── business_calendar/
│       ├── google_calendar/
│       │   └── test_google_calendar_events.py
│       │
│       ├── test_business_calendar.py
│       ├── test_mom_holidays.py
│       └── test_sqlite_calendar.py
│
└── cfk.db
```

**File status summary:**

| File | Development status in this chat |
|---|---|
| `app/services/business_calendar/business_calendar.py` | Created |
| `app/services/business_calendar/sqlite_calendar.py` | Created |
| `app/database.py` | Modified |
| `app/services/business_calendar/MOM_holidays.py` | Existing, reused |
| `app/services/business_calendar/google_calendar.py` | Existing, reused |
| `tests/business_calendar/test_business_calendar.py` | Developed and modified |
| `tests/business_calendar/test_sqlite_calendar.py` | Developed |
| `tests/business_calendar/google_calendar/test_google_calendar_events.py` | Existing, additional assertions added |
| `tests/business_calendar/test_mom_holidays.py` | Present; modification history not established |
| `cfk.db` | Existing database used by the module |

---

# 6. Important technical decisions and corrections

## 6.1 Module location

The implementation was developed under:

`app/services/business_calendar/`

The Business Calendar coordinator was not placed under a separate `app/business_calendar/` directory.

The implemented location is the established module location.

## 6.2 Three-source design

The calendar combines exactly three sources:

- MOM public holidays.
- Client-owned Google Calendar.
- AndersonAI-managed SQLite calendar.

Each source has its own adapter and status.

A successful empty result is treated differently from an unsuccessful or incomplete source.

## 6.3 Calendar information versus delivery logic

The Business Calendar answers whether a business is open or closed on a particular date.

It does not calculate whether a delivery can be accepted on that date.

This separation was maintained throughout implementation.

## 6.4 Google all-day event boundaries

Google Calendar's all-day event end date is exclusive.

The coordinator accounts for this when interpreting closure dates.

The Google query's `timeMax` is also exclusive. The coordinator therefore requests midnight after the requested end date.

## 6.5 Singapore timezone

The coordinator uses `ZoneInfo("Asia/Singapore")`.

The start boundary is midnight on the requested start date.

The end boundary is midnight on the day after the requested end date.

Both boundaries are converted to ISO-8601 strings with the Singapore `+08:00` offset.

The Google adapter forwards these strings unchanged.

Both parts were verified through automated tests.

## 6.6 Synchronous and asynchronous interfaces

The central coordinator is asynchronous because the MOM retrieval interface is asynchronous.

The Google event retrieval function and SQLite retrieval function are synchronous.

The coordinator calls these existing interfaces directly; the Google adapter was not rewritten as part of this work.

## 6.7 Test database isolation

SQLite tests use a temporary database fixture.

This separates test records from the actual CFK database.

Test records that had been manually added to the actual CFK database were cleaned up.

---

# 7. Testing and verification

## 7.1 Test files and recorded results

| Test file | Coverage | Latest recorded result |
|---|---|---:|
| `tests/business_calendar/test_business_calendar.py` | Coordinator, source states, date handling, event interpretation and timezone | 15 passed |
| `tests/business_calendar/test_sqlite_calendar.py` | SQLite closures and recurring rules | 5 passed |
| `tests/business_calendar/google_calendar/test_google_calendar_events.py` | Google event retrieval, pagination and timezone forwarding | 2 passed |
| `tests/business_calendar/test_mom_holidays.py` | MOM holiday adapter coverage | No separate latest count recorded |

The test counts above are individual recorded results, not a sum of unique project tests.

## 7.2 Live integration verification

A live integration test was performed for:

- Client key: `cfk`
- Start date: 1 January 2027
- End date: 31 January 2027

All three sources returned:

| Source | Result |
|---|---|
| MOM | `success` |
| Google | `success` |
| SQLite | `success` |

Overall calendar status:

`Complete: True`

The combined closures returned were:

| Date | Description | Source |
|---|---|---|
| 2027-01-01 | New Year's Day | MOM |
| 2027-01-12 | pay HDB | Google |
| 2027-01-13 | the split | Google |

SQLite returned an empty closure result for that particular range, which was correctly treated as a successful source response.

This verified that the coordinator could retrieve and combine actual data from all three sources.

## 7.3 Full regression test

The latest full project test run recorded in this development was:

**41 passed**

No failures were reported in that run.

---

# 8. Final implementation record

The Business Calendar module was developed as a three-source calendar aggregation service.

The central coordinator combines Singapore public holidays, client-owned Google Calendar events and AndersonAI-managed SQLite closure rules.

The implementation includes configurable weekly recurring closures, client-specific records, source completeness tracking, partial-data handling, date-range validation and Singapore timezone boundary handling.

The module was verified through individual automated tests, a live three-source integration test and the full project regression suite.

**Final recorded status: COMPLETE — 41 tests passed.**