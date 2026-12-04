"""Step 3: export the report tables and build the valuation control dashboard.

Outputs:
  dashboard/tableau_extracts/*.csv        flat files for Tableau Public (Data > Connect > Text file)
  dashboard/valuation_control_dashboard.png  static picture of the same numbers

Run after run_pipeline.py:
  python scripts/build_dashboard.py
"""
import sqlite3
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
DB = ROOT / "warehouse" / "valuation.db"
OUT = ROOT / "dashboard"
EXTRACTS = OUT / "tableau_extracts"

EXPORT_TABLES = [
    "rpt_population_bridge",
    "rpt_recon_by_product",
    "rpt_recon_breaks",
    "rpt_exceptions_by_check",
    "rpt_exceptions_by_root_cause",
    "rpt_reserve_by_product",
    "rpt_cycle_time_by_stage",
    "rpt_cycle_time_by_run",
]

NAVY = "#1F3B57"
TEAL = "#2A7F7A"
RED = "#B33A3A"
GREY = "#8C929A"


def export(con):
    EXTRACTS.mkdir(parents=True, exist_ok=True)
    for t in EXPORT_TABLES:
        pd.read_sql(f"SELECT * FROM {t}", con).to_csv(EXTRACTS / f"{t}.csv", index=False)


def panel_recon(ax, recon):
    x = range(len(recon))
    w = 0.38
    ax.bar([i - w / 2 for i in x], recon["admin_count"], w, label="Admin", color=NAVY)
    ax.bar([i + w / 2 for i in x], recon["val_count"], w, label="Valuation", color=TEAL)
    ax.set_xticks(list(x))
    ax.set_xticklabels(recon["product_code"])
    ax.set_title("In-force policies: admin vs valuation")
    for i, d in enumerate(recon["count_diff"]):
        ax.annotate(f"diff {d:+d}", (i, max(recon.iloc[i][["admin_count", "val_count"]])),
                    ha="center", va="bottom", fontsize=8, color=RED)
    ax.set_ylim(0, recon[["admin_count", "val_count"]].max().max() * 1.15)
    ax.legend(frameon=False, fontsize=8, loc="upper center", ncol=2)
    ax.spines[["top", "right"]].set_visible(False)


def panel_exceptions(ax, ex):
    ex = ex.sort_values("exception_count")
    colors = [RED if s == "CRITICAL" else GREY for s in ex["severity"]]
    labels = [f"{c}  {n}" for c, n in zip(ex["check_id"], ex["check_name"])]
    ax.barh(labels, ex["exception_count"], color=colors)
    ax.set_xlim(0, ex["exception_count"].max() * 1.12)
    for i, n in enumerate(ex["exception_count"]):
        ax.annotate(str(n), (n, i), va="center", fontsize=7, xytext=(3, 0), textcoords="offset points")
    ax.set_title("Exceptions by check (red = critical)")
    ax.tick_params(axis="y", labelsize=7)
    ax.spines[["top", "right"]].set_visible(False)


def panel_reserves(ax, res):
    ax.bar(res["product_code"], res["total_reserve"] / 1e6, color=NAVY)
    for i, (r, pct) in enumerate(zip(res["total_reserve"], res["reserve_pct_of_face"])):
        ax.annotate(f"{pct:.1f}% of face", (i, r / 1e6), ha="center", va="bottom", fontsize=8)
    ax.set_title("Net reserves by product ($ millions)")
    ax.spines[["top", "right"]].set_visible(False)


def panel_cycle(ax, stages):
    ax.barh(stages["stage_name"], stages["avg_hours"], color=TEAL)
    for i, h in enumerate(stages["avg_hours"]):
        ax.annotate(f"{h:.1f} h", (h, i), va="center", fontsize=8, xytext=(3, 0), textcoords="offset points")
    ax.invert_yaxis()
    ax.set_title("Average hours per stage (12 monthly runs)")
    ax.tick_params(axis="y", labelsize=8)
    ax.spines[["top", "right"]].set_visible(False)


def main():
    con = sqlite3.connect(DB)
    export(con)

    recon = pd.read_csv(EXTRACTS / "rpt_recon_by_product.csv")
    ex = pd.read_csv(EXTRACTS / "rpt_exceptions_by_check.csv")
    res = pd.read_csv(EXTRACTS / "rpt_reserve_by_product.csv")
    stages = pd.read_csv(EXTRACTS / "rpt_cycle_time_by_stage.csv")
    bridge = pd.read_csv(EXTRACTS / "rpt_population_bridge.csv")
    runs = pd.read_csv(EXTRACTS / "rpt_cycle_time_by_run.csv")

    population = int(bridge.loc[bridge["step_name"].str.startswith("D."), "row_count"].iloc[0])
    critical_checks = int(ex.loc[ex["severity"] == "CRITICAL", "exception_count"].sum())
    breaks = int((recon["recon_status"] == "BREAK").sum())
    avg_run = runs["total_hours"].mean()

    fig = plt.figure(figsize=(14, 9.5))
    fig.suptitle("Valuation control dashboard (synthetic data, year-end 2025)", fontsize=15,
                 fontweight="bold", color=NAVY, y=0.985)
    kpi = [
        ("Valuation population", f"{population:,}"),
        ("Critical exceptions", f"{critical_checks:,}"),
        ("Products with recon break", f"{breaks} of {len(recon)}"),
        ("Avg end-to-end hours", f"{avg_run:.1f}"),
    ]
    for i, (label, value) in enumerate(kpi):
        fig.text(0.07 + i * 0.235, 0.915, value, fontsize=18, fontweight="bold", color=NAVY)
        fig.text(0.07 + i * 0.235, 0.89, label, fontsize=9, color=GREY)

    gs = fig.add_gridspec(2, 2, left=0.07, right=0.97, top=0.85, bottom=0.07, hspace=0.42, wspace=0.42)
    panel_recon(fig.add_subplot(gs[0, 0]), recon)
    panel_exceptions(fig.add_subplot(gs[0, 1]), ex)
    panel_reserves(fig.add_subplot(gs[1, 0]), res)
    panel_cycle(fig.add_subplot(gs[1, 1]), stages)

    OUT.mkdir(exist_ok=True)
    fig.savefig(OUT / "valuation_control_dashboard.png", dpi=150)
    print(f"wrote {OUT / 'valuation_control_dashboard.png'}")
    print(f"wrote {len(EXPORT_TABLES)} extract files to {EXTRACTS.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
