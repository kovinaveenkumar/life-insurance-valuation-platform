"""Step 2: run the whole valuation pipeline end to end.

Order of work:
  1. Load raw extracts into SQLite as text (nothing is changed on the way in)
  2. Master data
  3. Staging (typing, trimming, approved aliases)
  4. Data quality checks and exceptions
  5. Valuation population
  6. Reserves (Python, reserve_engine.py)
  7. Reconciliation and reporting tables

Run after 01_generate_synthetic_data.py:
  python scripts/run_pipeline.py
"""
import sqlite3
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from reserve_engine import compute_reserves  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
REF = ROOT / "data" / "reference"
SQL = ROOT / "sql"
DB_PATH = ROOT / "warehouse" / "valuation.db"

SQL_FILES = [
    "01_master_data.sql",
    "02_staging.sql",
    "03_dq_checks.sql",
    "04_valuation_population.sql",
]
SQL_FILES_AFTER_RESERVES = [
    "05_reconciliation.sql",
    "06_reports.sql",
]


def load_raw(con):
    # dtype=str keeps the source exactly as it arrived. Typing happens in staging.
    pd.read_csv(RAW / "policy_admin_extract.csv", dtype=str).to_sql(
        "raw_policy_admin", con, index=False, if_exists="replace"
    )
    pd.read_csv(RAW / "valuation_system_extract.csv", dtype=str).to_sql(
        "raw_valuation_system", con, index=False, if_exists="replace"
    )
    pd.read_csv(RAW / "process_run_log.csv", dtype=str).to_sql(
        "raw_process_run_log", con, index=False, if_exists="replace"
    )
    pd.read_csv(REF / "mortality_proxy.csv").to_sql(
        "ref_mortality_proxy", con, index=False, if_exists="replace"
    )


def run_sql(con, name):
    con.executescript((SQL / name).read_text())


def calc_reserves(con):
    interest, = con.execute(
        "SELECT interest_rate FROM mdm_valuation_date WHERE valuation_date = '2025-12-31'"
    ).fetchone()
    qx = pd.read_sql("SELECT age, qx FROM ref_mortality_proxy ORDER BY age", con)["qx"]

    policies = pd.read_sql(
        """SELECT v.policy_id, v.issue_age, v.term_years, v.face_amount,
                  v.duration_years, p.product_family
           FROM val_policy_ready AS v
           JOIN mdm_product AS p ON p.product_code = v.product_code""",
        con,
    )
    reserves = compute_reserves(policies, qx, interest)
    reserves.to_sql("val_policy_reserve", con, index=False, if_exists="replace")
    return reserves


def main():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    if DB_PATH.exists():
        DB_PATH.unlink()

    con = sqlite3.connect(DB_PATH)
    load_raw(con)
    for f in SQL_FILES:
        run_sql(con, f)
        print(f"ran {f}")

    reserves = calc_reserves(con)
    print(f"reserves calculated for {len(reserves):,} policies")

    for f in SQL_FILES_AFTER_RESERVES:
        run_sql(con, f)
        print(f"ran {f}")

    con.commit()
    print(f"\nwarehouse written to {DB_PATH.relative_to(ROOT)}")
    con.close()


if __name__ == "__main__":
    main()
