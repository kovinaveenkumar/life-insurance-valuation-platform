"""Step 1: make the synthetic inputs.

Writes:
  data/raw/policy_admin_extract.csv          ~50,000 policies from a made-up policy admin system
  data/raw/valuation_system_extract.csv      what the valuation system received
  data/raw/process_run_log.csv               stage timings for 12 monthly valuation runs
  data/reference/mortality_proxy.csv         mortality table used for reserves (proxy, see README)
  data/raw/_answer_key_injected_defects.csv  every row we broke on purpose, used by the tests

None of the policies are real. The mortality table is a stand-in for the SOA 2017 CSO table.
"""
import numpy as np
import pandas as pd
from pathlib import Path

SEED = 20251231
N_POLICIES = 50_000
VALUATION_DATE = pd.Timestamp("2025-12-31")
ISSUE_START = pd.Timestamp("2006-01-01")

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
REF = ROOT / "data" / "reference"

PRODUCT_CODES = ["TERM10", "TERM20", "TERM30", "WL_PERM"]
PRODUCT_WEIGHTS = [0.30, 0.30, 0.20, 0.20]
TERM_YEARS = {"TERM10": 10, "TERM20": 20, "TERM30": 30, "WL_PERM": np.nan}

# Admin status codes. Valuation uses the same codes, master data says what each one means.
ADMIN_STATUS_CODES = ["A", "L", "D", "S", "M"]


def make_policies(rng):
    n = N_POLICIES
    span_days = (VALUATION_DATE - ISSUE_START).days

    product = rng.choice(PRODUCT_CODES, size=n, p=PRODUCT_WEIGHTS)
    is_wl = product == "WL_PERM"
    term = np.array([TERM_YEARS[p] for p in product], dtype=float)

    issue_date = ISSUE_START + pd.to_timedelta(rng.integers(0, span_days + 1, size=n), unit="D")
    issue_age = np.where(is_wl, rng.integers(30, 71, size=n), rng.integers(25, 61, size=n))

    face = np.where(
        is_wl,
        np.exp(rng.normal(np.log(100_000), 0.40, size=n)),
        np.exp(rng.normal(np.log(250_000), 0.50, size=n)),
    )
    face = np.clip(np.round(face / 1000) * 1000, 10_000, 5_000_000).astype(int)

    # Rough annual premium per 1,000 of face, then noise. Not used for reserves, just realistic.
    rate_term = (0.40 + 0.03 * (issue_age - 25)) * (1 + 0.15 * (np.nan_to_num(term, nan=10) - 10) / 10)
    rate_wl = 6.0 + 0.25 * (issue_age - 30)
    rate = np.where(is_wl, rate_wl, rate_term)
    premium = np.round(face / 1000 * rate * rng.uniform(0.9, 1.1, size=n), 2)

    premium_mode = rng.choice(
        ["ANNUAL", "SEMI-ANNUAL", "QUARTERLY", "MONTHLY"], size=n, p=[0.45, 0.10, 0.15, 0.30]
    )

    # Maturity date for term policies. Whole life has none.
    maturity = issue_date + pd.to_timedelta(np.nan_to_num(term, nan=0) * 365.25, unit="D")
    maturity = pd.Series(maturity).where(~is_wl, pd.NaT)
    expired = (~is_wl) & (maturity <= VALUATION_DATE).to_numpy()

    status = np.empty(n, dtype=object)
    # Term policies whose term already ended cannot still be active.
    idx = np.where(expired)[0]
    status[idx] = rng.choice(["M", "L", "D"], size=idx.size, p=[0.70, 0.20, 0.10])
    # Term policies still running.
    idx = np.where((~expired) & (~is_wl))[0]
    status[idx] = rng.choice(["A", "L", "D"], size=idx.size, p=[0.85, 0.12, 0.03])
    # Whole life still running. Surrender is only possible here.
    idx = np.where((~expired) & is_wl)[0]
    status[idx] = rng.choice(["A", "L", "D", "S"], size=idx.size, p=[0.80, 0.12, 0.03, 0.05])

    # Status date: issue date for active, maturity for matured, otherwise somewhere in between.
    days_to_val = (VALUATION_DATE - issue_date).days.to_numpy()
    status_date = issue_date + pd.to_timedelta((rng.random(n) * days_to_val).astype(int), unit="D")
    status_date = pd.Series(status_date)
    status_date[status == "A"] = issue_date[status == "A"]
    status_date[status == "M"] = maturity[status == "M"]

    df = pd.DataFrame(
        {
            "policy_id": [f"P{i:07d}" for i in range(1, n + 1)],
            "product_code": product,
            "issue_date": pd.to_datetime(issue_date).strftime("%Y-%m-%d"),
            "issue_age": issue_age,
            "face_amount": face,
            "annual_premium": premium,
            "premium_mode": premium_mode,
            "term_years": term,
            "policy_status_code": status,
            "status_date": status_date.dt.strftime("%Y-%m-%d"),
        }
    )
    df["term_years"] = df["term_years"].astype("Int64")
    return df


def inject_admin_defects(admin, rng):
    """Break some admin rows on purpose so the data quality checks have work to do."""
    admin = admin.copy()
    key = []
    used = set()

    def pick(k):
        pool = [i for i in range(len(admin)) if i not in used]
        chosen = rng.choice(pool, size=k, replace=False)
        used.update(chosen.tolist())
        return chosen

    for i in pick(200):
        admin.loc[i, "issue_age"] = np.nan
        key.append((admin.loc[i, "policy_id"], "admin", "missing_issue_age", "DQ01"))

    for i in pick(100):
        admin.loc[i, "issue_date"] = np.nan
        key.append((admin.loc[i, "policy_id"], "admin", "missing_issue_date", "DQ02"))

    for i in pick(150):
        admin.loc[i, "face_amount"] = rng.choice([0, -5000, 99_999_999])
        key.append((admin.loc[i, "policy_id"], "admin", "face_out_of_range", "DQ03"))

    for i in pick(100):
        admin.loc[i, "policy_status_code"] = rng.choice(["AC", "X", "ACT"])
        key.append((admin.loc[i, "policy_id"], "admin", "invalid_status_code", "DQ04"))

    for i in pick(100):
        admin.loc[i, "product_code"] = rng.choice(["TERM1O", "WLPERM", "TERM15"])
        key.append((admin.loc[i, "policy_id"], "admin", "unknown_product_code", "DQ05"))

    # Alias codes are fine once master data approves them. These are the approved typos.
    for i in pick(80):
        admin.loc[i, "product_code"] = rng.choice(["TRM20", "TRM10"])
        key.append((admin.loc[i, "policy_id"], "admin", "approved_alias_code_used", "ALIAS_OK"))

    # Duplicates: copy 50 rows that have no other problem.
    dup_src = rng.choice([i for i in range(len(admin)) if i not in used], size=50, replace=False)
    dups = admin.iloc[dup_src].copy()
    for pid in dups["policy_id"]:
        key.append((pid, "admin", "duplicate_policy_id", "DQ06"))
    admin = pd.concat([admin, dups], ignore_index=True)

    return admin, key


def make_valuation_extract(clean_admin, rng):
    """What the valuation system ended up with. It is built from the clean admin rows,
    then we add the breaks that happen in real interfaces: rows dropped, faces changed, status flipped."""
    val = clean_admin.copy()
    val["valuation_date"] = VALUATION_DATE.strftime("%Y-%m-%d")
    key = []
    used = set()

    def pick(k, mask=None):
        pool = np.arange(len(val)) if mask is None else np.where(mask)[0]
        pool = [i for i in pool if i not in used]
        chosen = rng.choice(pool, size=k, replace=False)
        used.update(chosen.tolist())
        return chosen

    drop = pick(125)
    key.extend((val.loc[i, "policy_id"], "valuation", "missing_in_valuation", "REC01") for i in drop)
    val = val.drop(index=drop).reset_index(drop=True)
    used.clear()

    for i in pick(200):
        old = val.loc[i, "face_amount"]
        val.loc[i, "face_amount"] = int(round(old * 0.95 / 1000) * 1000)
        key.append((val.loc[i, "policy_id"], "valuation", "face_mismatch", "REC02"))

    status_pool = (val["policy_status_code"].isin(["A", "L"])).to_numpy()
    for i in pick(150, mask=status_pool):
        cur = val.loc[i, "policy_status_code"]
        val.loc[i, "policy_status_code"] = "L" if cur == "A" else "A"
        key.append((val.loc[i, "policy_id"], "valuation", "status_mismatch", "REC03"))

    return val, key


def make_process_log(rng):
    stages = [
        ("EXTRACT", "Policy Admin IT", (1.0, 3.0)),
        ("STAGING", "Data Engineering", (0.5, 1.5)),
        ("DQ_CHECKS", "Data Engineering", (0.2, 0.6)),
        ("RECONCILIATION", "Valuation Ops", (0.3, 1.0)),
        ("RESERVE_CALC", "Valuation Ops", (0.5, 1.2)),
        ("ACTUARIAL_REVIEW", "Actuarial", (2.0, 8.0)),
        ("SIGNOFF", "Finance Controller", (0.2, 1.0)),
    ]
    rows = []
    months = pd.date_range("2025-01-31", periods=12, freq="ME")
    for run_no, month_end in enumerate(months, start=1):
        clock = pd.Timestamp(month_end) + pd.Timedelta(days=1, hours=8)
        rerun = int(rng.choice([0, 0, 0, 1, 2]))
        for name, team, (lo, hi) in stages:
            hours = rng.uniform(lo, hi) * (1.6 if name == "ACTUARIAL_REVIEW" and rerun else 1.0)
            start = clock
            end = clock + pd.Timedelta(hours=float(hours))
            rows.append(
                {
                    "run_id": f"RUN-{month_end:%Y%m}",
                    "valuation_month": f"{month_end:%Y-%m-%d}",
                    "stage_name": name,
                    "owner_team": team,
                    "stage_start": start.strftime("%Y-%m-%d %H:%M"),
                    "stage_end": end.strftime("%Y-%m-%d %H:%M"),
                    "rerun_count": rerun,
                }
            )
            clock = end
    return pd.DataFrame(rows)


def make_mortality_proxy():
    """Gompertz-Makeham style curve tuned to look roughly like CSO-type rates.
    This is NOT the SOA 2017 CSO table. Swap in the real file (see data/reference/README.md)."""
    ages = np.arange(0, 121)
    A, B, c = 0.0002, 0.00003, 1.095
    mu = A + B * c ** ages
    q = 1 - np.exp(-mu)
    q = np.where(ages < 18, 0.0005, q)
    q[-1] = 1.0
    return pd.DataFrame({"age": ages, "qx": np.round(q, 8), "source": "PROXY_NOT_SOA_CSO_2017"})


def main():
    RAW.mkdir(parents=True, exist_ok=True)
    REF.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(SEED)

    clean_admin = make_policies(rng)
    admin, admin_key = inject_admin_defects(clean_admin, rng)
    valuation, val_key = make_valuation_extract(clean_admin, rng)
    log = make_process_log(rng)
    mort = make_mortality_proxy()

    admin.to_csv(RAW / "policy_admin_extract.csv", index=False)
    valuation.to_csv(RAW / "valuation_system_extract.csv", index=False)
    log.to_csv(RAW / "process_run_log.csv", index=False)
    mort.to_csv(REF / "mortality_proxy.csv", index=False)

    key = pd.DataFrame(admin_key + val_key, columns=["policy_id", "system", "defect_type", "expected_check"])
    key.to_csv(RAW / "_answer_key_injected_defects.csv", index=False)

    print(f"admin rows:       {len(admin):,}")
    print(f"valuation rows:   {len(valuation):,}")
    print(f"process log rows: {len(log):,}")
    print(f"injected defects: {len(key):,}")


if __name__ == "__main__":
    main()
