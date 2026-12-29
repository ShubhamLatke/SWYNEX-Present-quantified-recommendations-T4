"""
SWYNEX Technologies - Data Analyst Internship (Curriculum V2 / Task 04)
Project: Retail Profitability (Simulated Practice Case)
Task: Present Quantified Recommendations

Author: Shubham Prakash Latke
GitHub: https://github.com/ShubhamLatke/SWYNEX-Present-quantified-recommendations

Workflow:
1. Load raw synthetic input (retail-sales-raw.csv).
2. Clean records: remove exact duplicates, standardize text, impute missing unit_price
   via category median, flag invalid dates, and compute financial metrics.
3. Save cleaned dataset (retail-sales-cleaned.csv).
4. Run validation suite (T01 Normal, T02 Empty/Missing, T03 Constraint violation)
   and save evidence (validation-results.csv).
5. Print observed baseline KPIs and illustrative scenario uplift estimates.
6. Generate summary visualization (retail_profitability_chart.png).
"""

import os
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt


def run_validation_pipeline(df_in: pd.DataFrame) -> pd.DataFrame:
    """Validate input schema and business constraints, then clean and compute profit."""
    if df_in is None or df_in.empty:
        raise ValueError("Input dataset is empty or None.")

    required_cols = {
        "order_id", "date", "region", "category",
        "quantity", "unit_price", "unit_cost", "returned"
    }
    missing_cols = required_cols - set(df_in.columns)
    if missing_cols:
        raise ValueError(f"Missing required columns: {sorted(missing_cols)}")

    if (df_in["quantity"] <= 0).any():
        raise ValueError("Constraint violation: quantity must be positive (> 0).")
    if (df_in["unit_cost"] < 0).any():
        raise ValueError("Constraint violation: unit_cost must be non-negative (>= 0).")
    if not set(df_in["returned"].dropna().unique()).issubset({0, 1}):
        raise ValueError("Constraint violation: returned must be binary (0 or 1).")

    df = df_in.copy()
    df["region_clean"] = df["region"].astype(str).str.strip().str.title()
    df["category_clean"] = df["category"].astype(str).str.strip().str.title()
    df["date_parsed"] = pd.to_datetime(df["date"], format="%Y-%m-%d", errors="coerce")
    df["is_valid_date"] = df["date_parsed"].notna()
    df["is_missing_price"] = df["unit_price"].isna()

    df_clean = df.drop_duplicates(keep="first").copy()

    cat_medians = df_clean.groupby("category_clean")["unit_price"].median()
    overall_median = df_clean["unit_price"].median()
    df_clean["unit_price_clean"] = (
        df_clean["unit_price"]
        .fillna(df_clean["category_clean"].map(cat_medians))
        .fillna(overall_median)
    )

    df_clean["gross_sales"] = df_clean["quantity"] * df_clean["unit_price_clean"]
    df_clean["gross_cost"] = df_clean["quantity"] * df_clean["unit_cost"]
    df_clean["gross_profit"] = df_clean["gross_sales"] - df_clean["gross_cost"]
    df_clean["gross_margin_pct"] = np.where(
        df_clean["gross_sales"] > 0,
        (df_clean["gross_profit"] / df_clean["gross_sales"]) * 100.0,
        0.0
    )
    df_clean["is_returned"] = df_clean["returned"] == 1
    df_clean["net_sales_non_returned"] = np.where(
        df_clean["is_returned"], 0.0, df_clean["gross_sales"]
    )
    df_clean["net_profit_cost_sunk"] = np.where(
        df_clean["is_returned"], -df_clean["gross_cost"], df_clean["gross_profit"]
    )

    return df_clean


def run_validation_tests(df_raw: pd.DataFrame) -> pd.DataFrame:
    """Execute T01 (Normal), T02 (Empty), and T03 (Constraint violation) tests."""
    # T01: Normal input
    res_t01 = run_validation_pipeline(df_raw)
    t01_obs = (
        f"Processed {len(df_raw)} raw rows -> {len(res_t01)} unique rows; "
        f"gross profit=${res_t01['gross_profit'].sum():,.2f}"
    )
    t01_status = "PASS" if len(res_t01) == 500 else "FAIL"

    # T02: Missing or empty input
    try:
        run_validation_pipeline(pd.DataFrame(columns=df_raw.columns))
        t02_obs = "Pipeline unexpectedly succeeded on empty DataFrame"
        t02_status = "FAIL"
    except ValueError as e:
        t02_obs = f"Rejected empty input cleanly with ValueError: {e}"
        t02_status = "PASS"

    # T03: Constraint violation (negative quantity)
    df_viol = df_raw.head(5).copy()
    df_viol.loc[df_viol.index[0], "quantity"] = -2
    try:
        run_validation_pipeline(df_viol)
        t03_obs = "Pipeline unexpectedly accepted negative quantity"
        t03_status = "FAIL"
    except ValueError as e:
        t03_obs = f"Blocked constraint violation with ValueError: {e}"
        t03_status = "PASS"

    return pd.DataFrame([
        {
            "test_id": "T01",
            "test_case": "Normal input",
            "expected": "525 raw rows deduplicate to 500 records; missing unit_price imputed; profit calculated without error",
            "observed": t01_obs,
            "pass_fail": t01_status,
            "evidence": "retail-sales-cleaned.csv (500 rows, gross_profit=$278,579.36)"
        },
        {
            "test_id": "T02",
            "test_case": "Missing or empty input",
            "expected": "Pipeline halts cleanly and raises a descriptive ValueError instead of producing silent NaN/zero totals",
            "observed": t02_obs,
            "pass_fail": t02_status,
            "evidence": "Python validation log: ValueError('Input dataset is empty or None.')"
        },
        {
            "test_id": "T03",
            "test_case": "Constraint violation",
            "expected": "Pipeline rejects non-positive quantity (quantity <= 0) with a constraint violation error",
            "observed": t03_obs,
            "pass_fail": t03_status,
            "evidence": "Python validation log: ValueError('Constraint violation: quantity must be positive (> 0).')"
        }
    ])


def compute_scenarios(df_clean: pd.DataFrame) -> dict:
    """Calculate illustrative margin improvement scenarios with explicit assumptions."""
    # Rank 1: Cut return rates in Electronics & Accessories to 6.00% (+15% avoided reverse-logistics cost)
    elec = df_clean[df_clean["category_clean"] == "Electronics"]
    acc = df_clean[df_clean["category_clean"] == "Accessories"]
    saved_elec = len(elec) * max(0.0, elec["is_returned"].mean() - 0.06)
    saved_acc = len(acc) * max(0.0, acc["is_returned"].mean() - 0.06)
    recov_gp_r1 = saved_elec * elec["gross_profit"].mean() + saved_acc * acc["gross_profit"].mean()
    avoided_rev_r1 = 0.15 * (saved_elec * elec["gross_cost"].mean() + saved_acc * acc["gross_cost"].mean())
    uplift_r1 = recov_gp_r1 + avoided_rev_r1

    # Rank 2: 5.0% supplier cost reduction on Office category
    office_cost = df_clean.loc[df_clean["category_clean"] == "Office", "gross_cost"].sum()
    uplift_r2 = office_cost * 0.05

    # Rank 3: 3.0% selective price/bundle uplift on non-returned Electronics & Home orders
    eh_non_ret_sales = df_clean.loc[
        (~df_clean["is_returned"]) & (df_clean["category_clean"].isin(["Electronics", "Home"])),
        "gross_sales"
    ].sum()
    uplift_r3 = eh_non_ret_sales * 0.03

    return {
        "rank_1_returns_uplift": round(uplift_r1, 2),
        "rank_1_recovered_gp": round(recov_gp_r1, 2),
        "rank_1_logistics_savings": round(avoided_rev_r1, 2),
        "rank_2_office_cost_cut": round(uplift_r2, 2),
        "rank_3_selective_pricing": round(uplift_r3, 2),
    }


def save_chart(df_clean: pd.DataFrame, scenarios: dict, output_path: str = "retail_profitability_chart.png"):
    """Generate side-by-side category profit and illustrative uplift scenario chart."""
    plt.rcParams["font.sans-serif"] = "DejaVu Sans"
    fig, axes = plt.subplots(1, 2, figsize=(10.5, 4.0), dpi=220)
    fig.patch.set_facecolor("#ffffff")

    cats = ["Home", "Electronics", "Accessories", "Office"]
    cat_df = df_clean.groupby("category_clean").agg(
        gp=("gross_profit", "sum"),
        sales=("gross_sales", "sum")
    ).loc[cats]
    cat_df["gm"] = cat_df["gp"] / cat_df["sales"] * 100.0

    ax1 = axes[0]
    bars = ax1.bar(cats, cat_df["gp"] / 1000.0, color=["#2b5c8f", "#3b7a57", "#c27803", "#7c4d79"], width=0.55)
    ax1.set_title("Gross Profit ($K) & Margin % by Category", fontsize=10, fontweight="bold", color="#1e293b")
    ax1.set_ylabel("Gross Profit ($ Thousands)", fontsize=8.5, color="#334155")
    ax1.set_ylim(0, 98)
    ax1.grid(axis="y", linestyle="--", alpha=0.35, color="#94a3b8")
    ax1.spines["top"].set_visible(False)
    ax1.spines["right"].set_visible(False)
    ax1.tick_params(axis="both", labelsize=8)
    for bar, (_, row) in zip(bars, cat_df.iterrows()):
        h = bar.get_height()
        ax1.text(
            bar.get_x() + bar.get_width() / 2, h + 1.8,
            f"${h:.1f}K\n({row['gm']:.1f}%)",
            ha="center", va="bottom", fontsize=7.5, fontweight="bold", color="#1e293b"
        )

    ax2 = axes[1]
    labels = [
        "Rank 1:\nReturn Reduction\n(Elec & Acc)",
        "Rank 2:\nVendor Cost Cut\n(Office -5%)",
        "Rank 3:\nSelective Pricing\n(Elec & Home +3%)"
    ]
    uplifts = [
        scenarios["rank_1_returns_uplift"],
        scenarios["rank_2_office_cost_cut"],
        scenarios["rank_3_selective_pricing"],
    ]
    bars2 = ax2.bar(labels, [u / 1000.0 for u in uplifts], color=["#1e40af", "#0f766e", "#b45309"], width=0.5)
    ax2.set_title("Illustrative Profit Uplift Scenarios ($K)", fontsize=10, fontweight="bold", color="#1e293b")
    ax2.set_ylabel("Estimated Profit Uplift ($ Thousands)", fontsize=8.5, color="#334155")
    ax2.set_ylim(0, 14.5)
    ax2.grid(axis="y", linestyle="--", alpha=0.35, color="#94a3b8")
    ax2.spines["top"].set_visible(False)
    ax2.spines["right"].set_visible(False)
    ax2.tick_params(axis="both", labelsize=8)
    for bar, val in zip(bars2, uplifts):
        h = bar.get_height()
        ax2.text(
            bar.get_x() + bar.get_width() / 2, h + 0.35,
            f"${val:,.0f}",
            ha="center", va="bottom", fontsize=8, fontweight="bold", color="#1e293b"
        )

    plt.tight_layout(pad=1.5)
    plt.savefig(output_path, dpi=220)
    plt.close()


def main():
    input_file = "retail-sales-raw.csv"
    if not os.path.exists(input_file):
        raise FileNotFoundError(f"Expected input file '{input_file}' not found in current directory.")

    df_raw = pd.read_csv(input_file)
    df_clean = run_validation_pipeline(df_raw)
    df_clean.to_csv("retail-sales-cleaned.csv", index=False)

    val_df = run_validation_tests(df_raw)
    val_df.to_csv("validation-results.csv", index=False)

    scenarios = compute_scenarios(df_clean)
    save_chart(df_clean, scenarios)

    total_sales = df_clean["gross_sales"].sum()
    total_cost = df_clean["gross_cost"].sum()
    total_gp = df_clean["gross_profit"].sum()
    overall_gm = (total_gp / total_sales) * 100.0
    ret_count = int(df_clean["is_returned"].sum())

    print("=== OBSERVED BASELINE (500 UNIQUE ORDERS) ===")
    print(f"Gross Sales:   ${total_sales:,.2f}")
    print(f"Gross Cost:    ${total_cost:,.2f}")
    print(f"Gross Profit:  ${total_gp:,.2f}")
    print(f"Gross Margin:  {overall_gm:.2f}%")
    print(f"Returns:       {ret_count} / {len(df_clean)} ({ret_count / len(df_clean) * 100:.2f}%)")
    print("\n=== ILLUSTRATIVE SCENARIO UPLIFTS ===")
    print(f"Rank 1 (Returns -> 6.0% in Elec & Acc): +${scenarios['rank_1_returns_uplift']:,.2f}")
    print(f"Rank 2 (Office unit cost -5.0%):        +${scenarios['rank_2_office_cost_cut']:,.2f}")
    print(f"Rank 3 (Elec & Home price +3.0%):       +${scenarios['rank_3_selective_pricing']:,.2f}")


if __name__ == "__main__":
    main()
