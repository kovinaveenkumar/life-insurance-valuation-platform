# Life Insurance Valuation Data Integrity Platform

A small, working version of the data side of a life insurer's valuation cycle. It takes a policy admin extract, cleans it, checks it, reconciles it to the valuation system, calculates net premium reserves, and shows the results on a control dashboard. The business architecture documents (process maps, requirements, RACI, controls matrix, UAT cases and backlog) sit alongside the code.

Everything is synthetic. The policies are made up, the mortality table is a proxy, and the cycle logs are generated.

## What is in here

```
data/raw/                   synthetic extracts (created by step 1)
data/reference/             mortality proxy and its README
sql/                        the pipeline: master data, staging, checks, population, recon, reports
scripts/                    generator, reserve engine, pipeline runner, dashboard builder
scripts/tests/              control tests
warehouse/                  SQLite database built by the pipeline
dashboard/                  dashboard image and Tableau Public extract files
docs/                       as-is, to-be, BRD, RACI, controls matrix, UAT cases, data dictionary, backlog
alteryx/                    Alteryx workflow spec (see note below)
```

## How to run it

Needs Python 3.10 or later, with pandas, numpy and matplotlib.

```bash
pip install pandas numpy matplotlib
python scripts/01_generate_synthetic_data.py   # about 50,000 policies, extracts, run log
python scripts/run_pipeline.py                 # loads, checks, reconciles, reserves
python scripts/tests/test_controls.py          # 11 control tests, should all pass
python scripts/build_dashboard.py              # dashboard PNG and Tableau extracts
```

## Results from the run

| Measure | Value |
|---|---|
| Admin extract rows | 50,050 (includes 50 duplicate copies) |
| Valuation population | 35,155 |
| Held back for critical data failures | 650 (plus 100 duplicate rows) |
| Not in force | 14,145 |
| Recon breaks, admin vs valuation | 125 missing, 350 face, 249 status |
| Control tests | 11 of 11 pass |

The defects were put in on purpose. `data/raw/_answer_key_injected_defects.csv` lists each one, and the tests check that every one is caught.

## What this project covers

| Area | Where it is in the project |
|---|---|
| End-to-end valuation operating model | `docs/01_as_is_process.md`, `docs/02_to_be_process.md`, `docs/04_raci.md` |
| Data integrity within valuation and with upstream systems | Reconciliation (`sql/05_reconciliation.sql`) and data checks (`sql/03_dq_checks.sql`) |
| Standards, master data, governance and controls | `sql/01_master_data.sql`, `docs/05_controls_matrix.md` |
| Business requirements and test cases | `docs/03_business_requirements_BRD.md`, `docs/06_uat_test_cases.csv` |
| Protecting actuarial reporting | Exceptions are kept out of the valuation population, so bad data does not reach the report |
| SQL pipeline | All of `sql/` |
| Alteryx and Tableau | Workflow spec in `alteryx/`, extracts and dashboard image in `dashboard/` |
| Insurance and actuarial logic | SOA-style mortality, net level premium reserves via commutation functions |
| SDLC and Agile | `docs/08_agile_backlog.md` |

## Known limitations

- **The mortality table is a proxy,** not the official SOA 2017 CSO file, so the reserve values are illustrative. `data/reference/README.md` explains how to swap in the real table.
- **Alteryx and Tableau are documented, not packaged.** The Alteryx workflow is a step-by-step spec, and the Tableau view is provided as CSV extracts in `dashboard/tableau_extracts/` plus a dashboard image.
- **The database is SQLite.** The SQL ports to PostgreSQL or Snowflake with small changes, mainly the date functions in `sql/03_dq_checks.sql` and `sql/04_valuation_population.sql`.
- **The sign-off gate is designed but not enforced yet.** Control C-18 is written, and blocking sign-off in the pipeline is on the backlog.
- **The valuation date (2025-12-31) is fixed** in `sql/03_dq_checks.sql` and `sql/04_valuation_population.sql`; moving it into master data is the next refactor.
