# 📦 Inventory Optimization – Furniture & Home Textiles

How much stock should a small furniture and textile retailer hold, and when should it reorder?
This project answers that for a 40-SKU catalogue (sofas, beds, dining sets, curtains, bedsheets, cushions, rugs, towels) using classic supply chain methods in Python.

> Motivation: my family runs a furniture and textile business in India. Many small retailers order "once a month, by feel". This project shows what a data-driven policy looks like.

## What it does

| Step | Method | Output |
|---|---|---|
| 1 | Simulates 52 weeks of demand per SKU, with a Diwali peak and long-tail popularity | `data/` |
| 2 | **ABC analysis** (share of annual value) + **XYZ analysis** (demand variability, CV) | ABC-XYZ class per SKU |
| 3 | **Economic Order Quantity (EOQ)** | Optimal order size |
| 4 | **Safety stock** with service levels by class (A 98%, B 95%, C 90%) | Buffer stock |
| 5 | **Reorder point** = demand during lead time + safety stock | When to reorder |
| 6 | Cost comparison against a "monthly ordering" habit | Savings |

## Key results

- **16 of 40 SKUs (A items) drive 80% of inventory value.** These deserve the tightest control.
- The EOQ + safety stock policy cuts annual ordering + holding cost by **~13% (≈ INR 5 lakh/year)** compared with ordering once a month, while setting explicit service levels.
- Most high-value furniture items fall in **AZ** (expensive *and* erratic demand). They are candidates for made-to-order or supplier-held stock rather than larger buffers.

![ABC Pareto](results/abc_pareto.png)

<p float="left">
  <img src="results/abc_xyz_matrix.png" width="40%">
  <img src="results/cost_comparison.png" width="58%">
</p>

Full per-SKU policy: [`results/inventory_policy.csv`](results/inventory_policy.csv)

## Formulas used

- EOQ = √(2 · D · S / H), where D = annual demand, S = cost per order (INR 1,500), H = holding cost per unit per year (22% of unit cost)
- Safety stock = z · σ<sub>weekly</sub> · √(lead time in weeks)
- Reorder point = average weekly demand · lead time + safety stock

## Run it

```bash
pip install -r requirements.txt
python inventory_analysis.py
```

## Limitations and next steps

- The data is simulated. The next step is to plug in real sales and supplier lead times.
- EOQ assumes steady demand. For seasonal items, a periodic-review policy, or using the [demand forecast](https://github.com/mdimran-scm/demand-forecasting) as input, would be better.
- Supplier MOQs and quantity discounts are not modelled yet.

**Tools:** Python · pandas · NumPy · Matplotlib
