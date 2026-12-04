"""Net level premium reserves, using commutation functions.

This is the standard textbook method for term and whole life:
  D_x = v^x * l_x
  C_x = v^(x+1) * d_x
  M_x = sum of C_k for k >= x
  N_x = sum of D_k for k >= x

Net premium per 1 of face (issued at age x, ends at index e):
  P = (M_x - M_e) / (N_x - N_e)

Reserve per 1 of face at duration t (attained age xp = x + t):
  V = (M_xp - M_e) / D_xp  -  P * (N_xp - N_e) / D_xp

Whole life runs to age 120 (index 121 is the end of the table).
The mortality table here is a proxy. See data/reference/README.md.
"""
import numpy as np
import pandas as pd

OMEGA = 120            # last age in the table
END = OMEGA + 1        # index used as "end of contract", where all commutation sums are zero


def build_commutation(qx, interest_rate):
    """Return D, M, N arrays of length END+1 (index 0 .. 121)."""
    qx = np.asarray(qx, dtype=float)
    if qx.size != OMEGA + 1:
        raise ValueError(f"mortality table must cover ages 0 to {OMEGA}, got {qx.size} rows")

    v = 1.0 / (1.0 + interest_rate)
    ages = np.arange(OMEGA + 1)

    l = np.zeros(END + 1)
    l[0] = 100_000.0
    for x in range(OMEGA + 1):
        l[x + 1] = l[x] * (1.0 - qx[x])

    d = l[: OMEGA + 1] * qx

    D = np.zeros(END + 1)
    D[: OMEGA + 1] = v ** ages * l[: OMEGA + 1]

    C = np.zeros(END + 1)
    C[: OMEGA + 1] = v ** (ages + 1) * d

    M = np.zeros(END + 1)
    N = np.zeros(END + 1)
    M[: END] = np.cumsum(C[:END][::-1])[::-1]
    N[: END] = np.cumsum(D[:END][::-1])[::-1]
    return D, M, N


def compute_reserves(policies, qx, interest_rate):
    """policies: DataFrame with policy_id, issue_age, term_years, face_amount, duration_years, product_family.
    Returns a DataFrame with one row per policy."""
    D, M, N = build_commutation(qx, interest_rate)

    x = policies["issue_age"].astype(int).to_numpy()
    t = policies["duration_years"].astype(int).to_numpy()
    face = policies["face_amount"].astype(float).to_numpy()

    is_wl = (policies["product_family"] == "Whole Life").to_numpy()
    term = policies["term_years"].astype("float").to_numpy()
    term = np.where(is_wl, np.nan, term)
    # Whole life: run to the end of the table. Term: issue age plus term, capped at END.
    end_age = np.where(is_wl, END, np.minimum(x + np.nan_to_num(term, nan=0), END)).astype(int)

    # Net premium rate, per 1 of face, set at issue.
    P = (M[x] - M[end_age]) / (N[x] - N[end_age])

    xp = np.minimum(x + t, END)
    in_term = xp < end_age
    Dxp = D[np.minimum(xp, END)]

    with np.errstate(divide="ignore", invalid="ignore"):
        A_rem = (M[xp] - M[end_age]) / Dxp
        a_rem = (N[xp] - N[end_age]) / Dxp
        V_unit = np.where(in_term, A_rem - P * a_rem, 0.0)

    reserve = np.maximum(V_unit, 0.0) * face

    return pd.DataFrame(
        {
            "policy_id": policies["policy_id"].to_numpy(),
            "duration_years": t,
            "remaining_term_years": np.where(in_term, end_age - xp, 0),
            "net_premium_per_1000": np.round(P * 1000, 4),
            "reserve_amount": np.round(reserve, 2),
        }
    )
