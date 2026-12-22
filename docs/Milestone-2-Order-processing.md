# AndersonAI — CFK Order Processing
## Technical Handover

**Module:** Order Processing  
**Project:** AndersonAI / CFK Catering Demo  
**Development status:** Completed  
**Verification status:** 96 full-project tests passed

---

## 1. Module Overview

The Order Processing module implements the Python backend responsible for catering package information, headcount validation, pricing, promotion eligibility and delivery-date validation.

The module is independently testable through direct Python function calls. Its business logic does not depend on Gemini, WhatsApp or a conversational ordering workflow.

The implementation separates package data, pricing, promotion rules and delivery validation into distinct responsibilities.

## 2. File-by-File Breakdown

### 2.1 Application files

#### `app/models/order.py`

**Responsibility:** Order data model and package-type definitions.

Contains:

- `PackageType` enum representing the three available CFK catering packages:
  - Super Value Buffet
  - Healthier Choice Menu
  - Special Nasi Lemak Buffet
- `CateringOrder` Pydantic model.
- Headcount validation and default handling.

The headcount field defaults to 1 and requires a value greater than zero when supplied.

This model provides structured order-related data for the application. It is separate from the conversational collection of customer information.

#### `app/services/order_processing/packages.py`

**Responsibility:** Catering package data and package lookup.

Contains:

- `CateringPackage` dataclass.
- Package definitions for the three CFK demonstration packages.
- `get_package` lookup functionality.

The package information is represented separately from pricing calculations. This allows package details and prices to be changed without rewriting the pricing logic.

Current demonstration prices:

| Package | Price per person |
|---|---:|
| Super Value Buffet | S$16.00 |
| Healthier Choice Menu | S$18.80 |
| Special Nasi Lemak Buffet | S$22.00 |

#### `app/services/order_processing/pricing.py`

**Responsibility:** Order subtotal calculation.

Contains:

- `calculate_subtotal` functionality.
- Decimal-based monetary calculations.
- Headcount validation within the pricing operation.

The calculation uses the selected package's price and the order headcount.

Pricing is kept separate from package lookup and promotion eligibility.

#### `app/services/order_processing/promotions.py`

**Responsibility:** Promotion eligibility.

Contains:

- `PromotionConfig` configuration.
- `get_eligible_promotion` functionality.
- CFK's complimentary dessert platter promotion.

The promotion is configurable rather than embedded as an unchangeable pricing rule.

The current demonstration promotion is a complimentary dessert platter for orders of 30 or more people.

No discount stacking or additional discount calculation system was implemented.

#### `app/services/order_processing/delivery.py`

**Responsibility:** Delivery configuration and delivery-date validation.

Contains:

- `DeliveryConfig` dataclass.
- `CFK_DELIVERY_CONFIG`.
- `DeliveryValidationResult` dataclass.
- `validate_delivery_date` asynchronous validation function.

The CFK configuration represents:

| Setting | Value |
|---|---|
| Client key | `cfk` |
| Delivery area | Islandwide Singapore |
| Delivery start | 5:00 PM |
| Delivery end | 7:00 PM |
| Advance working days | 0 |
| Free delivery | True |

The validation function obtains business-calendar information through the existing Business Calendar service. It does not implement a separate calendar or duplicate calendar retrieval.

It checks:

- Whether the supplied dates are valid date objects.
- Whether delivery is after the order date.
- Whether calendar data is complete.
- Whether the order date is open.
- Whether the delivery date is open.
- Whether the configured advance working-day requirement is satisfied.

The function returns a structured `DeliveryValidationResult`, containing validity, a reason and the number of working days before delivery.

### 2.2 Test files

#### `tests/order_processing/test_delivery.py`

Tests delivery configuration and delivery-date validation.

Coverage established during development includes:

- Default CFK delivery configuration.
- Custom delivery configuration.
- Valid delivery dates.
- Next-business-day eligibility.
- Closed delivery dates.
- Closed dates between order and delivery.
- Orders placed on closed dates.
- Incomplete or unknown calendar information.
- Invalid date inputs, including `datetime` values where a plain `date` is required.
- Configurable advance working-day requirements.
- Working-day counting.

The test that incorrectly required a later open delivery date to be rejected was removed. It did not represent the agreed delivery policy.

#### Other Order Processing tests

The Order Processing test suite also includes coverage for package data and lookup, headcount and order-model validation, pricing calculations, and promotion eligibility.

The exact individual filenames for these other test modules are not preserved in the development record available for this handover. Their coverage and aggregate test results are recorded below.

---

## 3. Implementation Details

### 3.1 Package definitions

Package information is represented using structured package data.

The three demonstration packages have individual per-person prices. Package lookup is separated from the calculation of order totals.

This means pricing logic can operate on package information without needing to know how or where each package was defined.

### 3.2 Headcount handling

The order model defaults headcount to one person.

Supplied headcount values must be positive. Zero and negative values are not accepted.

The pricing functionality also validates headcount rather than relying exclusively on the model to protect every possible direct function call.

### 3.3 Pricing

Subtotal calculation uses the selected package's per-person price multiplied by headcount.

Decimal-based monetary arithmetic is used for price calculations.

Promotion eligibility remains a separate operation rather than being mixed into the subtotal calculation.

### 3.4 Promotions

The promotion configuration separates the eligibility threshold and promotion details from the eligibility function.

The CFK demonstration threshold is 30 people.

The promotion applies at the threshold and above.

### 3.5 Delivery validation

Delivery validation is asynchronous because it obtains calendar information through the existing asynchronous Business Calendar interface.

The calendar is requested for the date range spanning the order date and delivery date.

The delivery validator checks the calendar's completeness before relying on its open/closed status.

Unknown calendar status is treated as incomplete information and fails safely.

The validator counts open business days strictly between the order date and delivery date. The order date itself is excluded.

The CFK configuration currently uses `advance_working_days=0`.

The agreed CFK delivery behaviour permits an order placed on an open business day to be delivered on the next available open business day or any later open business day. A later open date is not rejected merely because an earlier open date exists.

---

## 4. Architecture and Data Flow

The module is divided into four principal business-logic areas:

1. Package data and lookup.
2. Headcount and order data validation.
3. Pricing and promotion eligibility.
4. Delivery configuration and calendar-based validation.

The general data flow is:

**Package selection → Order/headcount data → Subtotal calculation → Promotion eligibility**

Delivery validation operates alongside the pricing operations using the order date, requested delivery date and configured delivery rules.

The delivery validation flow is:

1. Receive the order date and requested delivery date.
2. Validate the date inputs.
3. Retrieve the relevant business-calendar range using the existing Business Calendar service.
4. Reject incomplete calendar information.
5. Confirm that the order date is open.
6. Count open business days between the order date and delivery date.
7. Check the configured advance-notice requirement.
8. Confirm that the requested delivery date is open.
9. Return a structured validation result.

The module provides business logic and validation results. It does not manage a conversational order lifecycle or persist customer orders.

---

## 5. Business Calendar Integration

The delivery module reuses the existing Business Calendar interface:

- `get_business_calendar`
- `BusinessCalendar.is_complete`
- `BusinessCalendar.is_open_on`

The calendar service is responsible for determining whether a date is an actual business working day.

The delivery module consumes that result rather than maintaining its own holiday, closure or exception database.

The returned open/closed/unknown status is handled explicitly:

- Open: eligible for working-day counting.
- Closed: excluded from working-day counting or rejected when it is the requested delivery date.
- Unknown: validation fails safely.

No database schema changes or new database tables were established as part of the Order Processing implementation in this development record.

---

## 6. Important Technical Decisions and Corrections

### Separation of business logic

Package data, pricing, promotions and delivery validation were kept in separate modules. This avoids coupling package definitions to calculations or delivery rules.

### Configurable demonstration values

Package and delivery information, along with promotion details, are represented through structured data and configuration rather than being spread throughout business-logic functions.

### Decimal-based pricing

Decimal arithmetic is used for monetary calculations to avoid relying on binary floating-point arithmetic for currency values.

### Headcount default

Headcount defaults to one person and supplied values must be positive.

### Shared calendar ownership

The delivery module uses the completed Business Calendar service. Calendar retrieval and calendar rules are not duplicated.

### Delivery-rule correction

During development, an incorrect restriction was introduced into the discussion: rejecting a later open delivery date whenever an earlier open date was available.

That restriction was not part of the agreed CFK delivery behaviour.

The implementation was restored to validate whether the requested date is eligible, rather than forcing customers to choose the earliest possible date.

The test named `test_later_delivery_date_rejected_when_earlier_working_day_available` was removed because it asserted the incorrect restriction.

### Redundant calendar lookup

A duplicate lookup of the requested delivery date was identified in `delivery.py`. The first redundant lookup was removed, leaving the delivery-date status check in the validation flow.

---

## 7. Current Relevant Project Structure

The following is the relevant structure established in the development record. It lists confirmed paths and does not imply that unverified files or directories were created during this module's development.

```text
app/
├── models/
│   └── order.py
│
└── services/
    └── order_processing/
        ├── packages.py
        ├── pricing.py
        ├── promotions.py
        └── delivery.py

tests/
└── order_processing/
    └── test_delivery.py
```

The Order Processing test suite also contains tests for package, order-model, pricing and promotion functionality. Their exact individual filenames are not included in this handover because they are not confirmed by the available development record.

---

## 8. Completed Functionality

The following functionality was implemented and included in the completed Order Processing test suite:

- Structured catering package definitions.
- Lookup of the three CFK demonstration packages.
- Configurable package information and prices.
- Structured order model and package-type definitions.
- Headcount defaulting to one person.
- Positive headcount validation.
- Subtotal calculation using package price and headcount.
- Decimal-based monetary calculations.
- Configurable promotion eligibility.
- Complimentary dessert platter eligibility at 30 people or more.
- Structured delivery configuration.
- Free-delivery configuration.
- Islandwide Singapore delivery-area configuration.
- Fixed 5:00 PM–7:00 PM delivery window.
- Business-calendar-based delivery-date validation.
- Closed-date handling.
- Incomplete and unknown calendar-status handling.
- Working-day counting.
- Configurable advance working-day requirement.
- Structured delivery validation results.
- Independent Python testing without Gemini or WhatsApp integration.

---

## 9. Testing and Verification

Testing was performed incrementally during implementation.

### Delivery tests

**Command:** `python -m pytest tests/order_processing/test_delivery.py -v`

**Latest result:** 19 passed.

### Complete Order Processing test suite

**Command:** `python -m pytest tests/order_processing -v`

**Latest result:** 55 passed.

### Full project regression suite

**Command:** `python -m pytest -v`

**Latest result:** 96 passed.

### Verification summary

| Test scope | Latest result |
|---|---:|
| Delivery tests | 19 passed |
| Order Processing suite | 55 passed |
| Full project suite | 96 passed |

All three results were explicitly reported during development.

No test failures remained in the final reported runs.

---

## 10. Final Module Status

**Order Processing: Completed**

The module provides independently testable Python business logic for package lookup, order headcount handling, subtotal calculations, promotion eligibility and delivery-date validation.

The implementation reuses the existing Business Calendar service and returns structured delivery validation results.

The final reported full-project regression run completed successfully with **96 tests passed**.