# Agile backlog

Two-week sprints. Each epic is one of the five build days from the project plan, and each user story has acceptance criteria.

## Epic 1: Data foundation (Sprint 1)

**US-01** As a valuation analyst, I want about 50,000 synthetic policies, so I can test the pipeline without real customer data.
- Acceptance: the generator runs with a fixed seed and gives the same file each time.
- Acceptance: the file has term and whole life policies with issue age, face, premium and status.

**US-02** As an actuary, I want a mortality table for the reserve calc, so I can calculate simple reserves.
- Acceptance: the table covers ages 0 to 120.
- Acceptance: the table is labeled as a proxy until the SOA 2017 CSO file is loaded.

## Epic 2: Valuation pipeline (Sprint 1)

**US-03** As a data engineer, I want raw extracts loaded unchanged, so I can see what the source sent.
- Acceptance: raw tables hold every source row, as text.

**US-04** As a data engineer, I want staging to type and trim the data, so the checks can run on clean types.
- Acceptance: staging drops no rows.
- Acceptance: approved aliases are applied.

**US-05** As Product Governance, I want master data for status, product and valuation date, so there is one list of codes.
- Acceptance: each table has a named owner in the documents.

## Epic 3: Controls (Sprint 2)

**US-06** As a controls owner, I want data quality checks with ids and root-cause tags, so failures can be assigned.
- Acceptance: each check has an id, a severity and a root-cause tag.
- Acceptance: critical failures are kept out of the valuation population.

**US-07** As a valuation analyst, I want admin and valuation system reconciled by product, so breaks are found before the reserve calc.
- Acceptance: count and face totals are shown for each product.
- Acceptance: each break has an exception row.

**US-08** As an auditor, I want a population bridge, so every admin row is accounted for.
- Acceptance: the bridge adds up to the admin row count.

## Epic 4: Business architecture (Sprint 2)

**US-09** As a business architect, I want an as-is and to-be process map, so the change is visible to the business.
- Acceptance: both maps are in the docs folder and agreed with Valuation Ops.

**US-10** As a project sponsor, I want a BRD, RACI and controls matrix, so ownership and requirements are clear.
- Acceptance: every requirement has an id and every control has an owner.

**US-11** As a tester, I want UAT cases tied to requirements, so acceptance can be shown.
- Acceptance: each case links to a requirement id and has a recorded result.

## Epic 5: Reporting and dashboard (Sprint 3)

**US-12** As a controller, I want a dashboard with reconciliation status, exceptions by type, reserves by product and cycle time.
- Acceptance: all four panels show data from the latest run.
- Acceptance: the same numbers are exported as flat files for Tableau Public.

**US-13** As a process owner, I want cycle time logged per stage, so I can see where the time goes.
- Acceptance: average and maximum hours shown per stage.

## Backlog not yet done

- Real SOA 2017 CSO table load (needs the file from the SOA site)
- Sign-off gate that blocks a run with open critical exceptions (control C-18)
- Alteryx workflow built in Alteryx Designer (spec is in `alteryx/`)
- Tableau Public workbook built in Tableau Public (extracts are in `dashboard/tableau_extracts/`)
