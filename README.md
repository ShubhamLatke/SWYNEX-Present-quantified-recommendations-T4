# SWYNEX-Present-quantified-recommendations-T4
This submission completes **Task 04: Present quantified recommendations** for the simulated **Retail profitability** project using `retail-sales-raw.csv` (525 raw rows, 8 columns) and `data-dictionary.csv`.

### Original-to-Output Workflow
1. **Raw Input Preservation:** `retail-sales-raw.csv` (525 records) is kept untouched as the baseline input.
2. **Data Cleaning & Transformation (`retail-sales-cleaned.csv`):**
   - Removed **25 exact duplicate rows**, yielding **500 unique order records**.
   - Standardized text whitespace and title-casing for `region` and `category`.
   - Imputed **10 missing `unit_price` values** using the category median price (**$250.00**) and added an `is_missing_price` indicator.
   - Flagged **12 rows** containing `date = "invalid-date"` via `is_valid_date` while retaining all 500 deduplicated rows in portfolio totals.
   - Computed `gross_sales`, `gross_cost`, `gross_profit`, `gross_margin_pct`, `is_returned`, `net_sales_non_returned`, and `net_profit_cost_sunk`.
3. **Validation (`validation-results.csv`):** Executed three automated validation checks (`T01` Normal input, `T02` Missing or empty input, `T03` Constraint violation).
4. **Deliverables:** `decision-memo.pdf` and `presentation.pdf`.

## 2. Observed Baseline Summary (500 Unique Orders)
- **Total Gross Sales:** $783,830.00
- **Total Gross Cost:** $505,250.64
- **Total Gross Profit:** $278,579.36
- **Overall Gross Margin:** 35.54%
- **Returned Orders:** 40 / 500 (8.00%), representing $57,790.00 in returned gross sales and $21,356.31 in foregone gross profit.

## 3. Ranked Recommendations (Illustrative Scenario Estimates)
1. **Rank 1 — Return Rate Reduction in Electronics & Accessories (+$7,024.51 illustrative uplift):** Assumes return rates in Electronics (10.53%) and Accessories (9.40%) decrease to **6.00%**, recovering ~$5,553.74 in gross profit plus ~$1,470.77 in avoided 15.0% reverse-logistics cost on saved orders.
2. **Rank 2 — Office Supplier Cost Reduction (+$6,063.91 illustrative uplift):** Assumes a **5.0%** unit-cost reduction across Office orders ($121,278.21 gross cost) via vendor consolidation/negotiation with unchanged pricing and volume.
3. **Rank 3 — Selective 3.0% Price/Bundle Uplift on Non-Returned Electronics & Home (+$11,682.30 illustrative uplift):** Assumes a **3.0%** realized price/bundle increase across $389,410.00 of non-returned Electronics and Home sales with zero volume loss. Ranked third due to higher demand-elasticity risk.

## 4. Setup, Limitations & Hygiene
- **Tools:** Python 3 (`pandas`, `numpy`, `matplotlib`), WeasyPrint.
- **Limitations:** Simulated practice data without SKU IDs, return reasons, or explicit shipping/discount costs; all scenario impacts are illustrative estimates.
- **Data Hygiene:** Synthetic data only; no real customer records, credentials, or production systems used.
<img width="2310" height="880" alt="retail_profitability_chart" src="https://github.com/user-attachments/assets/f28d60c9-2ca6-4aca-b596-430cb9b432ad" />
