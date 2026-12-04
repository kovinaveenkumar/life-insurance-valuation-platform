"""Control tests for the valuation platform.

Run after the pipeline:
  python scripts/run_pipeline.py
  python scripts/tests/test_controls.py

Each test prints PASS or FAIL. The script exits with 1 if anything fails.
"""
import sqlite3
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))
from reserve_engine import compute_reserves  # noqa: E402

DB = ROOT / "warehouse" / "valuation.db"
KEY = ROOT / "data" / "raw" / "_answer_key_injected_defects.csv"
MORT = ROOT / "data" / "reference" / "mortality_proxy.csv"

results = []


def check(name, ok, detail=""):
    results.append((name, bool(ok)))
    status = "PASS" if ok else "FAIL"
    print(f"{status}  {name}" + (f"  ({detail})" if detail else ""))


def main():
    con = sqlite3.connect(DB)
    key = pd.read_csv(KEY, dtype=str)

    # 1. Every injected defect that should be caught, is caught.
    dq = pd.read_sql("SELECT policy_id, check_id FROM dq_exceptions", con)
    hits = set(zip(dq["policy_id"], dq["check_id"]))
    expected = key[key["expected_check"].str.match(r"^(DQ|REC)\d+$")]
    missed = [(p, c) for p, c in zip(expected["policy_id"], expected["expected_check"]) if (p, c) not in hits]
    check("every injected defect raises its check", not missed,
          f"{len(expected)} expected, {len(missed)} missed")

    # 2. Approved alias codes are not treated as errors.
    alias = key[key["expected_check"] == "ALIAS_OK"]["policy_id"]
    alias_flagged = dq[(dq["policy_id"].isin(alias)) & (dq["check_id"] == "DQ05")]
    check("approved alias codes are not flagged", alias_flagged.empty,
          f"{alias_flagged['policy_id'].nunique()} flagged")

    # 3. Critical failures never reach the valuation population.
    bad = pd.read_sql(
        """SELECT DISTINCT v.policy_id
           FROM val_policy_ready AS v
           JOIN dq_exceptions AS e ON e.policy_id = v.policy_id
           WHERE e.source_system = 'ADMIN' AND e.severity = 'CRITICAL'
             AND e.check_id IN ('DQ01','DQ02','DQ03','DQ04','DQ05','DQ06','DQ10')""",
        con,
    )
    check("no critical data failure in valuation population", bad.empty, f"{len(bad)} leaked")

    # 4. Population bridge adds up to the admin row count.
    bridge = pd.read_sql("SELECT * FROM rpt_population_bridge", con)
    total = bridge.loc[bridge["step_name"] == "Total admin extract rows", "row_count"].iloc[0]
    parts = bridge.loc[~bridge["step_name"].str.startswith("Total"), "row_count"].sum()
    raw_rows = con.execute("SELECT COUNT(*) FROM raw_policy_admin").fetchone()[0]
    check("population bridge adds up to admin rows", total == parts == raw_rows,
          f"parts {parts}, total {total}, raw {raw_rows}")

    # 5. Valuation population equals the bridge line D.
    pop = con.execute("SELECT COUNT(*) FROM val_policy_ready").fetchone()[0]
    d_line = bridge.loc[bridge["step_name"].str.startswith("D."), "row_count"].iloc[0]
    check("valuation population matches bridge line D", pop == d_line, f"{pop} vs {d_line}")

    # 6. Reconciliation breaks match what was injected into the valuation extract.
    rec01 = con.execute("SELECT COUNT(*) FROM dq_exceptions WHERE check_id = 'REC01'").fetchone()[0]
    injected_drops = (key["defect_type"] == "missing_in_valuation").sum()
    check("REC01 count matches injected valuation drops", rec01 == injected_drops,
          f"{rec01} vs {injected_drops}")

    # 7. Reserve at issue is zero (net premium reserve identity).
    mort = pd.read_csv(MORT)["qx"]
    sample = pd.read_sql(
        """SELECT v.policy_id, v.issue_age, v.term_years, v.face_amount,
                  0 AS duration_years, p.product_family
           FROM val_policy_ready AS v JOIN mdm_product AS p ON p.product_code = v.product_code
           LIMIT 2000""",
        con,
    )
    rate = 0.04
    at_issue = compute_reserves(sample, mort, rate)
    check("reserve at issue is zero", at_issue["reserve_amount"].abs().max() < 0.01,
          f"max {at_issue['reserve_amount'].abs().max():.6f}")

    # 8. Reserves are never negative.
    res = pd.read_sql("SELECT reserve_amount FROM val_policy_reserve", con)
    check("no negative reserves", (res["reserve_amount"] >= 0).all(),
          f"min {res['reserve_amount'].min()}")

    # 9. Reserves are positive for whole life after some years, and zero once a term has ended.
    wl = pd.DataFrame(
        {"policy_id": ["W1", "T1"], "issue_age": [40, 40], "term_years": [np.nan, 10.0],
         "face_amount": [100_000.0, 100_000.0], "duration_years": [10, 10],
         "product_family": ["Whole Life", "Term"]}
    )
    out = compute_reserves(wl, mort, rate).set_index("policy_id")
    check("whole life reserve positive after 10 years", out.loc["W1", "reserve_amount"] > 0,
          f"{out.loc['W1', 'reserve_amount']:.2f}")
    check("term reserve zero at end of term", out.loc["T1", "reserve_amount"] == 0,
          f"{out.loc['T1', 'reserve_amount']:.2f}")

    # 10. Mortality table covers ages 0 to 120 and probabilities are between 0 and 1.
    check("mortality table covers 0-120 with valid qx",
          len(mort) == 121 and mort.between(0, 1).all())

    failed = [n for n, ok in results if not ok]
    print(f"\n{len(results) - len(failed)} of {len(results)} checks passed")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
