"""
Inventory Optimization for a Furniture & Textile Business
---------------------------------------------------------
ABC-XYZ classification, Economic Order Quantity (EOQ), safety stock
and reorder points for a 40-SKU catalogue (sofas, beds, curtains,
bedsheets, cushions...).

The data is synthetic but built to look like a small Indian
furniture/textile retailer: 52 weeks of demand per SKU.

Run:  python inventory_analysis.py
Outputs: data/, results/ (CSV + charts)
"""
from pathlib import Path

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

ROOT = Path(__file__).parent
DATA = ROOT / "data"
RESULTS = ROOT / "results"
DATA.mkdir(exist_ok=True)
RESULTS.mkdir(exist_ok=True)

rng = np.random.default_rng(42)

# ------------------------------------------------------------------
# 1. Generate a realistic SKU catalogue + 52 weeks of demand
# ------------------------------------------------------------------
CODES = {"Sofa": "SOF", "Bed": "BED", "Dining Set": "DIN", "Curtain": "CUR",
         "Bedsheet": "BSH", "Cushion": "CUS", "Rug": "RUG", "Towel": "TWL"}

CATEGORIES = {
    # category: (unit cost INR range, mean weekly demand range, variability range)
    "Sofa":        ((18000, 45000), (1, 4),   (0.5, 1.0)),
    "Bed":         ((15000, 40000), (1, 3),   (0.5, 0.9)),
    "Dining Set":  ((20000, 55000), (0.5, 2), (0.6, 1.1)),
    "Curtain":     ((800, 2500),    (15, 40), (0.2, 0.5)),
    "Bedsheet":    ((600, 1800),    (25, 70), (0.15, 0.4)),
    "Cushion":     ((250, 900),     (30, 90), (0.2, 0.6)),
    "Rug":         ((2500, 9000),   (3, 10),  (0.3, 0.8)),
    "Towel":       ((300, 800),     (20, 60), (0.15, 0.35)),
}

rows, demand = [], {}
weeks = np.arange(1, 53)
for cat, (cost_r, dem_r, cv_r) in CATEGORIES.items():
    for i in range(5):
        sku = f"{CODES[cat]}-{i + 1:02d}"
        cost = round(rng.uniform(*cost_r), -1)
        # a few best-sellers, many slow movers (long-tail popularity)
        mean = rng.uniform(*dem_r) * rng.lognormal(0, 0.9)
        cv = rng.uniform(*cv_r)
        # mild festive-season peak (Diwali ~ weeks 42-46)
        season = 1 + 0.35 * np.exp(-((weeks - 44) ** 2) / 18)
        d = rng.normal(mean * season, mean * cv)
        d = np.clip(np.round(d), 0, None)
        demand[sku] = d
        rows.append({"sku": sku, "category": cat, "unit_cost_inr": cost,
                     "lead_time_weeks": int(rng.integers(1, 6))})

skus = pd.DataFrame(rows)
weekly = pd.DataFrame(demand, index=pd.Index(weeks, name="week"))
skus.to_csv(DATA / "sku_master.csv", index=False)
weekly.to_csv(DATA / "weekly_demand.csv")

# ------------------------------------------------------------------
# 2. ABC (value) and XYZ (variability) classification
# ------------------------------------------------------------------
stats = skus.set_index("sku")
stats["annual_demand"] = weekly.sum()
stats["mean_weekly"] = weekly.mean()
stats["std_weekly"] = weekly.std()
stats["cv"] = stats["std_weekly"] / stats["mean_weekly"]
stats["annual_value_inr"] = stats["annual_demand"] * stats["unit_cost_inr"]

stats = stats.sort_values("annual_value_inr", ascending=False)
stats["cum_share"] = stats["annual_value_inr"].cumsum() / stats["annual_value_inr"].sum()
stats["ABC"] = np.where(stats["cum_share"] <= 0.80, "A",
                np.where(stats["cum_share"] <= 0.95, "B", "C"))
stats["XYZ"] = np.where(stats["cv"] <= 0.25, "X",
                np.where(stats["cv"] <= 0.50, "Y", "Z"))
stats["class"] = stats["ABC"] + stats["XYZ"]

# ------------------------------------------------------------------
# 3. EOQ, safety stock, reorder point
# ------------------------------------------------------------------
ORDER_COST = 1500          # INR per purchase order (admin + transport booking)
HOLDING_RATE = 0.22        # 22 % of unit cost per year (capital, space, damage)
SERVICE_Z = {"A": 2.05, "B": 1.65, "C": 1.28}   # 98 %, 95 %, 90 % cycle service

H = stats["unit_cost_inr"] * HOLDING_RATE
stats["EOQ"] = np.ceil(np.sqrt(2 * stats["annual_demand"] * ORDER_COST / H))
z = stats["ABC"].map(SERVICE_Z)
stats["safety_stock"] = np.ceil(z * stats["std_weekly"] * np.sqrt(stats["lead_time_weeks"]))
stats["reorder_point"] = np.ceil(stats["mean_weekly"] * stats["lead_time_weeks"]
                                 + stats["safety_stock"])
stats["orders_per_year"] = (stats["annual_demand"] / stats["EOQ"]).round(1)
stats["annual_cost_inr"] = (stats["annual_demand"] / stats["EOQ"] * ORDER_COST
                            + (stats["EOQ"] / 2 + stats["safety_stock"]) * H).round(0)

# Baseline: "order once a month" policy many small shops use
monthly_q = stats["annual_demand"] / 12
baseline = 12 * ORDER_COST + (monthly_q / 2 + stats["safety_stock"]) * H
stats["baseline_cost_inr"] = baseline.round(0)
saving = baseline.sum() - stats["annual_cost_inr"].sum()

out_cols = ["category", "unit_cost_inr", "annual_demand", "cv", "ABC", "XYZ", "class",
            "lead_time_weeks", "EOQ", "safety_stock", "reorder_point",
            "orders_per_year", "annual_cost_inr", "baseline_cost_inr"]
stats[out_cols].round(2).to_csv(RESULTS / "inventory_policy.csv")

# ------------------------------------------------------------------
# 4. Charts
# ------------------------------------------------------------------
plt.rcParams.update({"figure.dpi": 130, "axes.spines.top": False,
                     "axes.spines.right": False, "font.size": 10})

# Pareto
fig, ax = plt.subplots(figsize=(10, 4.5))
colors = stats["ABC"].map({"A": "#1f5f8b", "B": "#4aa3c7", "C": "#b9dbe8"})
ax.bar(range(len(stats)), stats["annual_value_inr"] / 1e5, color=colors)
ax2 = ax.twinx()
ax2.plot(range(len(stats)), stats["cum_share"] * 100, color="#e07a1f", marker="o", ms=3)
ax2.axhline(80, ls="--", lw=0.8, color="grey"); ax2.axhline(95, ls="--", lw=0.8, color="grey")
ax2.set_ylim(0, 105); ax2.set_ylabel("Cumulative share of value (%)")
ax.set_xticks(range(len(stats))); ax.set_xticklabels(stats.index, rotation=90, fontsize=7)
ax.set_ylabel("Annual consumption value (INR lakh)")
ax.set_title("ABC analysis – Pareto of annual inventory value")
fig.tight_layout(); fig.savefig(RESULTS / "abc_pareto.png"); plt.close(fig)

# ABC-XYZ matrix
matrix = pd.crosstab(stats["ABC"], stats["XYZ"]).reindex(index=list("ABC"),
                                                         columns=list("XYZ"), fill_value=0)
fig, ax = plt.subplots(figsize=(5, 4))
im = ax.imshow(matrix.values, cmap="Blues")
for i in range(3):
    for j in range(3):
        ax.text(j, i, matrix.values[i, j], ha="center", va="center",
                color="white" if matrix.values[i, j] > matrix.values.max() / 2 else "black",
                fontsize=14, fontweight="bold")
ax.set_xticks(range(3)); ax.set_xticklabels(["X (stable)", "Y (variable)", "Z (erratic)"])
ax.set_yticks(range(3)); ax.set_yticklabels(["A (high value)", "B", "C (low value)"])
ax.set_title("ABC-XYZ matrix (number of SKUs)")
fig.tight_layout(); fig.savefig(RESULTS / "abc_xyz_matrix.png"); plt.close(fig)

# Cost comparison by category
by_cat = stats.groupby("category")[["baseline_cost_inr", "annual_cost_inr"]].sum() / 1e3
by_cat = by_cat.sort_values("baseline_cost_inr")
fig, ax = plt.subplots(figsize=(8, 4.5))
y = np.arange(len(by_cat))
ax.barh(y + 0.2, by_cat["baseline_cost_inr"], 0.4, label="Monthly ordering (baseline)", color="#c9c9c9")
ax.barh(y - 0.2, by_cat["annual_cost_inr"], 0.4, label="EOQ + safety stock policy", color="#1f5f8b")
ax.set_yticks(y); ax.set_yticklabels(by_cat.index)
ax.set_xlabel("Annual ordering + holding cost (INR thousand)")
ax.set_title("Inventory cost: current habit vs optimised policy")
ax.legend(frameon=False, loc="lower right")
fig.tight_layout(); fig.savefig(RESULTS / "cost_comparison.png"); plt.close(fig)

# ------------------------------------------------------------------
# 5. Summary
# ------------------------------------------------------------------
summary = (
    f"SKUs analysed: {len(stats)}\n"
    f"A items: {(stats.ABC == 'A').sum()} SKUs = "
    f"{stats.loc[stats.ABC == 'A', 'annual_value_inr'].sum() / stats.annual_value_inr.sum():.0%} of value\n"
    f"Baseline annual cost: INR {baseline.sum():,.0f}\n"
    f"Optimised annual cost: INR {stats.annual_cost_inr.sum():,.0f}\n"
    f"Saving: INR {saving:,.0f} ({saving / baseline.sum():.0%})\n"
)
(RESULTS / "summary.txt").write_text(summary)
print(summary)
