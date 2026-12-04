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

## How the pieces map to the job description

| Requirement | Where it is in the project |
|---|---|
| End-to-end operating model for Valuation | `docs/01_as_is_process.md`, `docs/02_to_be_process.md`, `docs/04_raci.md` |
| Data integrity within Valuation and with other areas | Reconciliation (`sql/05_reconciliation.sql`) and data checks (`sql/03_dq_checks.sql`) |
| Standards, master data, governance and controls | `sql/01_master_data.sql`, `docs/05_controls_matrix.md` |
| Translate business needs into specifications | `docs/03_business_requirements_BRD.md`, `docs/06_uat_test_cases.csv` |
| Minimize disruption to actuarial reporting | Exceptions are kept out of the population, so bad data does not reach the report |
| Advanced SQL | All of `sql/` |
| Alteryx and Tableau | Spec in `alteryx/`, extracts and dashboard in `dashboard/` |
| Insurance or actuarial knowledge | SOA-style mortality, net level premium reserves via commutation functions |
| SDLC and Agile | `docs/08_agile_backlog.md` |

## Limits, and what you still need to do

- **The mortality table is a proxy.** Load the real SOA 2017 CSO file first (see `data/reference/README.md`). The reserve numbers mean nothing until you do.
- **Alteryx and Tableau Public were not built here.** I could not run those tools in this environment. The Alteryx file is a step-by-step spec. For Tableau, import the CSVs in `dashboard/tableau_extracts/` as a text file and build the sheets yourself.
- **The database is SQLite.** The SQL is plain enough to run in PostgreSQL or Snowflake with small changes (mainly the date functions in `sql/03_dq_checks.sql` and `sql/04_valuation_population.sql`).
- **Sign-off gate is not built.** Control C-18 is written, but the pipeline does not block sign-off yet. It is on the backlog.
- **The valuation date is fixed in a few places.** `sql/03_dq_checks.sql` and `sql/04_valuation_population.sql` use 2025-12-31. Move it to master data before you reuse this for another date.
