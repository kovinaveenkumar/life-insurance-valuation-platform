# Controls matrix

Each control has an id, a risk it addresses, how it is performed, how often, who owns it, and where the evidence is. The check ids match the SQL in `sql/03_dq_checks.sql` and `sql/05_reconciliation.sql`.

| Control id | Risk addressed | Control description | Type | Frequency | Owner | Evidence | Check id |
|---|---|---|---|---|---|---|---|
| C-01 | Admin extract is incomplete | Row count and face total in the extract file match the control total from Policy Admin IT | Preventive | Each run | Policy Admin IT | Control total file | n/a |
| C-02 | Required fields are blank | Issue age and issue date must be present | Detective | Each run | Data Engineering | dq_exceptions, DQ01 and DQ02 | DQ01, DQ02 |
| C-03 | Face amount is impossible | Face amount must be above zero and at or below the 10 million cap | Detective | Each run | Data Engineering | dq_exceptions, DQ03 | DQ03 |
| C-04 | Invalid status code | Status code must exist in master data | Preventive | Each run | Data Engineering | dq_exceptions, DQ04 | DQ04 |
| C-05 | Unmapped product code | Product code must exist in master data, after approved aliases | Preventive | Each run | Data Engineering | dq_exceptions, DQ05 | DQ05 |
| C-06 | Duplicate policies | Each policy id appears once | Detective | Each run | Data Engineering | dq_exceptions, DQ06 | DQ06 |
| C-07 | Status and dates conflict | An active term policy must not be past its term end | Detective | Each run | Data Engineering | dq_exceptions, DQ10 | DQ10 |
| C-08 | Warnings missed | Age outside 18 to 100, missing term years, zero premium are logged | Detective | Each run | Data Engineering | dq_exceptions, DQ07 to DQ09 | DQ07, DQ08, DQ09 |
| C-09 | Population differs from the rules | Valuation population is clean and in force, and the bridge adds to the admin row count | Preventive | Each run | Data Engineering | rpt_population_bridge | n/a |
| C-10 | Policies missing from valuation | Every in-force admin policy is in the valuation system | Detective | Each run | Valuation Ops | dq_exceptions, REC01 | REC01 |
| C-11 | Face amount differs | Face amounts match between admin and valuation | Detective | Each run | Valuation Ops | dq_exceptions, REC02 | REC02 |
| C-12 | Status differs | Status codes match between admin and valuation | Detective | Each run | Valuation Ops | dq_exceptions, REC03 | REC03 |
| C-13 | Orphans in valuation | Every valuation policy is in admin | Detective | Each run | Valuation Ops | dq_exceptions, REC04 | REC04 |
| C-14 | Reconciliation not signed off | Count and face totals by product reconciled; any break has exceptions logged | Detective | Each run | Valuation Ops | rpt_recon_by_product | n/a |
| C-15 | Reserve formula error | Reserve at issue is zero; reserves are never negative; term reserve is zero after term end | Detective | Each run | Valuation Ops | tests/test_controls.py output | n/a |
| C-16 | Unapproved alias | Alias codes need approval by the Product Governance Committee before use | Preventive | Each change | Product Governance | Alias table, approved_by column | n/a |
| C-17 | Assumptions changed without review | Valuation date and interest rate come from master data; changes need Actuarial approval | Preventive | Each change | Actuarial | mdm_valuation_date change log | n/a |
| C-18 | Exceptions not closed | Open exceptions are reviewed before sign-off; critical exceptions block the run from sign-off | Detective | Each run | Data Engineering | rpt_exceptions_by_check, open_count | all |
| C-19 | Results not reviewed | Actuarial reviews reserve totals against the prior run | Detective | Each run | Actuarial | Review checklist, signed | n/a |

## Notes

- Preventive controls stop bad data from going forward. Detective controls find it and log it.
- A control with "n/a" in the check id is performed outside the SQL, and its evidence is kept by the owner.
- Control C-15 runs in Python (`tests/test_controls.py`), not in SQL.
- Results from the latest run are in `warehouse/valuation.db`. A control test that fails stops the run from sign-off.
