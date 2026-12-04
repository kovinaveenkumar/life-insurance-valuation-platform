# Data dictionary

## Source extracts (raw, loaded as text)

### raw_policy_admin (from policy_admin_extract.csv)
| Field | Type in source | Meaning |
|---|---|---|
| policy_id | text | Policy number from admin. Should be unique. |
| product_code | text | Product as recorded in admin. Could be an approved alias. |
| issue_date | text, ISO date | Policy issue date |
| issue_age | number | Age at issue |
| face_amount | number | Death benefit in dollars |
| annual_premium | number | Annualized premium |
| premium_mode | text | Billing mode: ANNUAL, SEMI-ANNUAL, QUARTERLY, MONTHLY |
| term_years | number | Term length. Blank for whole life. |
| policy_status_code | text | Status code: A, L, D, S, M |
| status_date | text, ISO date | Date of the current status |

### raw_valuation_system (from valuation_system_extract.csv)
Same fields as above, plus `valuation_date`.

### raw_process_run_log (from process_run_log.csv)
One row per stage per monthly run: run_id, valuation_month, stage_name, owner_team, stage_start, stage_end, rerun_count.

## Master data

### mdm_policy_status
| Field | Meaning |
|---|---|
| status_code | A, L, D, S or M |
| status_name | ACTIVE, LAPSED, DEATH_CLAIM, SURRENDERED, MATURED |
| in_force_flag | 1 if the policy has a liability in valuation |
| valuation_treatment | Plain-language treatment |

### mdm_product
| Field | Meaning |
|---|---|
| product_code | TERM10, TERM20, TERM30, WL_PERM |
| product_family | Term or Whole Life |
| term_years | Term length. Null for whole life. |
| valuation_basis | Basis for the net premium reserve |

### mdm_product_alias
Approved spelling variants. Each alias has the standard code and the approver. Currently TRM10 and TRM20.

### mdm_valuation_date
| Field | Meaning |
|---|---|
| valuation_date | ISO date. Currently 2025-12-31. |
| valuation_type | YEAR_END or QUARTER_END |
| interest_rate | Valuation interest rate. Currently 4%. |
| mortality_table | Table name. Currently CSO2017_PROXY. |

## Staging

### stg_policy_admin and stg_policy_valuation
Trimmed, typed and aliased versions of the raw extracts. Rows are never dropped here. `source_row_id` links back to the raw row.

### stg_process_run_log
Adds `stage_hours`, calculated from start and end time.

## Quality and control output

### dq_exceptions
One row per failed check per record.
| Field | Meaning |
|---|---|
| source_system | ADMIN or VALUATION |
| policy_id | Policy the exception is about |
| check_id | DQ01 to DQ10, REC01 to REC04 |
| severity | CRITICAL (blocks the policy) or WARNING (logged only) |
| root_cause_tag | Short cause code, for example FACE_OUT_OF_RANGE |
| root_cause_category | Source data entry, Mapping (master data), or Interface load |
| exception_detail | What was found |
| status | OPEN until closed |

### val_policy_ready
The valuation population. Clean, in force, issued on or before the valuation date.

### val_policy_reserve
Reserve per policy: duration, remaining term, net premium per 1,000 of face, and reserve amount.

### rpt_* tables
Reporting tables for the dashboard. Listed in `scripts/build_dashboard.py`.
