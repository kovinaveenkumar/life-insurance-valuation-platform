# Life Insurance Valuation Data Integrity Platform

I built this to learn how the data side of a life insurer's valuation cycle works end to end. I take a policy admin extract, clean it, check it, reconcile it to the valuation system, calculate net premium reserves, and show the results on a control dashboard. I also wrote the business architecture documents (process maps, requirements, RACI, controls matrix, UAT cases and backlog) and kept them next to the code.

All of the data is synthetic. I generated the policies and the cycle logs myself, and I used a proxy mortality table.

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
alteryx/                    Alteryx workflow spec
```

## How I run it

You need Python 3.10 or later, with pandas, numpy and matplotlib.

```bash
pip install pandas numpy matplotlib
python scripts/01_generate_synthetic_data.py   # about 50,000 policies, extracts, run log
python scripts/run_pipeline.py                 # loads, checks, reconciles, reserves
python scripts/tests/test_controls.py          # 11 control tests, should all pass
python scripts/build_dashboard.py              # dashboard PNG and Tableau extracts
```

## What I got from the run

| Measure | Value |
|---|---|
| Admin extract rows | 50,050 (includes 50 duplicate copies) |
| Valuation population | 35,155 |
| Held back for critical data failures | 650 (plus 100 duplicate rows) |
| Not in force | 14,145 |
| Recon breaks, admin vs valuation | 125 missing, 350 face, 249 status |
| Control tests | 11 of 11 pass |

I put the defects in on purpose so I could prove the checks work. `data/raw/_answer_key_injected_defects.csv` lists each one, and my tests confirm that every one is caught.

## What this project covers

| Area | Where I did it |
|---|---|
| End-to-end valuation operating model | `docs/01_as_is_process.md`, `docs/02_to_be_process.md`, `docs/04_raci.md` |
| Data integrity within valuation and with upstream systems | Reconciliation (`sql/05_reconciliation.sql`) and data checks (`sql/03_dq_checks.sql`) |
| Standards, master data, governance and controls | `sql/01_master_data.sql`, `docs/05_controls_matrix.md` |
| Business requirements and test cases | `docs/03_business_requirements_BRD.md`, `docs/06_uat_test_cases.csv` |
| Protecting actuarial reporting | I keep exceptions out of the valuation population, so bad data never reaches the report |
| SQL pipeline | All of `sql/` |
| Alteryx and Tableau | Workflow spec in `alteryx/`, extracts and dashboard image in `dashboard/` |
| Insurance and actuarial logic | SOA-style mortality, net level premium reserves via commutation functions |
| SDLC and Agile | `docs/08_agile_backlog.md` |

## Known limitations

- **I used a proxy mortality table,** not the official SOA 2017 CSO file, so my reserve values are illustrative. I explain how to swap in the real table in `data/reference/README.md`.
- **I documented Alteryx and Tableau rather than packaging them.** I wrote the Alteryx workflow as a step-by-step spec, and I export the Tableau data as CSV extracts in `dashboard/tableau_extracts/` along with a dashboard image.
- **I built it on SQLite.** I kept the SQL plain, so it ports to PostgreSQL or Snowflake with small changes, mainly the date functions in `sql/03_dq_checks.sql` and `sql/04_valuation_population.sql`.
- **I designed the sign-off gate but have not enforced it yet.** Control C-18 is written, and blocking sign-off in the pipeline is next on my backlog.
- **I fixed the valuation date at 2025-12-31** in `sql/03_dq_checks.sql` and `sql/04_valuation_population.sql`; moving it into master data is my next refactor.
