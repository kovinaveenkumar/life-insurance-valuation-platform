# Business requirements: valuation data integrity

| Field | Value |
|---|---|
| Document | Business requirements (BRD) |
| Scope | Year-end and quarter-end life reserve valuation |
| Owner | Valuation Ops, with Actuarial and Data Engineering |
| Status | Draft for review |

## 1. Purpose

Valuation numbers feed the financial close and the statutory reporting. Today the data has to be fixed by hand each cycle, and bad records sometimes reach the reserve calc. This change makes the data checks part of the process, so the reserve calc only runs on data that has passed.

## 2. Background

The process is described in `01_as_is_process.md`. The main problems are unagreed codes, reconciliation in spreadsheets, and exceptions tracked in email.

## 3. Scope

**In scope**
- Policy admin extract for term and whole life products
- Staging, master data and valuation population
- Data quality checks and reconciliation to the valuation system
- Exceptions log with root-cause tags
- Net level premium reserve calc (the calc itself is unchanged in this release)
- Control dashboard

**Out of scope**
- Changes to the policy admin system
- New products
- Changes to the reserve method or assumptions
- Tax reserves and non-life

## 4. Business requirements

| ID | Requirement | Priority | Reason |
|---|---|---|---|
| BR-01 | The valuation population is defined in one place: in force, issued on or before the valuation date, and passed the critical checks. | Must | Stops different teams counting differently |
| BR-02 | Product codes, status codes and valuation dates are kept as master data with a named owner. | Must | Ends manual mapping |
| BR-03 | Approved spelling variants of product codes are kept in an alias list. Anything else is an exception. | Must | Keeps approved variants working without hiding typos |
| BR-04 | Each data quality check has an id, a severity and a root-cause tag. | Must | Lets owners fix causes, not symptoms |
| BR-05 | Critical failures stop a policy from reaching the reserve calc. | Must | Protects the reported numbers |
| BR-06 | Admin and valuation system are reconciled by product on count and face amount, every run. | Must | Required control over completeness |
| BR-07 | Every break from reconciliation is logged as an exception with a root cause. | Must | Breaks cannot disappear in email |
| BR-08 | The population bridge shows every admin row and why it is in or out. | Must | Auditability |
| BR-09 | Stage times are logged for each run, so cycle time can be reported. | Should | Measures the improvement |
| BR-10 | A dashboard shows reconciliation status, exceptions by type, reserves by product and cycle time. | Should | Gives the controllers one view |
| BR-11 | Reserves for a policy at issue are zero. Reserves are never negative. | Must | Basic actuarial sanity checks |
| BR-12 | The valuation date and interest rate are read from master data, not typed into the calc. | Should | Changes are visible and controlled |

## 5. Assumptions

- The admin extract comes once a month, with the same layout each time.
- The valuation system can accept a re-load of corrected policies.
- The mortality table used in the proxy build is replaced by the official SOA 2017 CSO file before any real use.

## 6. Dependencies

- Product Governance Committee approves alias codes.
- Policy Admin IT agrees the extract layout and the control total file.
- Actuarial approves the reserve method.

## 7. Open questions

1. Which in-force definition do lapsed policies in a grace period follow? (Assumed: not in force.)
2. Who signs off on an alias after the first approval?
3. Should a policy with a warning-only finding go to the valuation population? (Assumed: yes, warnings are logged, not excluded.)

## 8. Acceptance

The release is accepted when every test in `UAT_test_cases.csv` passes, the controls in `05_controls_matrix.md` have an owner, and Actuarial signs the reserve results against the prior run.
