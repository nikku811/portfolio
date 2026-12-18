"""
Sales Data Analysis
Steps: load -> clean -> create new columns -> KPIs -> summaries -> charts
       -> insights -> Excel export
Run:  python src/analysis.py
"""

from pathlib import Path

import matplotlib
matplotlib.use("Agg")  # lets us save charts without opening windows
import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter
import pandas as pd

# ---------- Paths ----------
BASE_DIR = Path(__file__).resolve().parent.parent
RAW_FILE = BASE_DIR / "data" / "raw" / "sales_data.csv"
CLEAN_FILE = BASE_DIR / "data" / "processed" / "sales_clean.csv"
CHART_DIR = BASE_DIR / "outputs" / "charts"
REPORT_DIR = BASE_DIR / "outputs" / "reports"

for folder in (CLEAN_FILE.parent, CHART_DIR, REPORT_DIR):
    folder.mkdir(parents=True, exist_ok=True)

# ---------- Chart style ----------
PRIMARY, ACCENT, WARN = "#4C6EF5", "#22B8CF", "#F03E3E"
plt.rcParams.update({
    "figure.dpi": 100,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "axes.titlesize": 14,
    "axes.titleweight": "bold",
    "axes.grid": True,
    "grid.alpha": 0.25,
})
LAKH = FuncFormatter(lambda value, _: f"{value / 1e5:.1f}")  # INR -> lakhs


# =========================================================
# 1. LOAD
# =========================================================
def load_data():
    if not RAW_FILE.exists():
        raise FileNotFoundError("Raw data not found. Run: python src/generate_data.py")
    df = pd.read_csv(RAW_FILE)
    print("--- DATA LOADED ---")
    print(f"Shape (rows, columns): {df.shape}")
    print(df.head())
    print("\nData types:")
    print(df.dtypes)
    return df


# =========================================================
# 2. CLEAN
# =========================================================
def clean_data(df):
    print("\n--- DATA CLEANING ---")

    missing = df.isna().sum()
    print("Missing values before cleaning:")
    print(missing[missing > 0])

    # a) Remove exact duplicate rows
    rows_before = len(df)
    df = df.drop_duplicates().copy()
    print(f"Duplicate rows removed: {rows_before - len(df)}")

    # b) Fix inconsistent text: "  north " / "NORTH" -> "North"
    df["region"] = df["region"].str.strip().str.title()

    # c) Convert text to real dates
    df["order_date"] = pd.to_datetime(df["order_date"])

    # d) Fill missing values.
    #    Assumption: a blank discount means no discount was given.
    df["discount"] = df["discount"].fillna(0)
    df["city"] = df["city"].fillna("Unknown")

    # e) Sanity checks: stop the script if the data looks wrong
    assert (df["quantity"] > 0).all(), "Found zero or negative quantity"
    assert (df["unit_price"] > 0).all(), "Found zero or negative price"
    assert df["order_id"].is_unique, "Order IDs are not unique"

    print(f"Rows after cleaning: {len(df)}")
    print(f"Region values now: {sorted(df['region'].unique())}")
    return df


# =========================================================
# 3. NEW COLUMNS (feature engineering)
# =========================================================
def add_features(df):
    df["sales"] = df["quantity"] * df["unit_price"] * (1 - df["discount"])
    df["cost"] = df["quantity"] * df["unit_cost"]
    df["profit"] = df["sales"] - df["cost"]
    df["profit_margin_pct"] = df["profit"] / df["sales"] * 100

    df["year"] = df["order_date"].dt.year
    df["quarter"] = df["order_date"].dt.quarter
    df["month"] = df["order_date"].dt.month
    df["month_name"] = df["order_date"].dt.month_name()
    df["year_month"] = df["order_date"].dt.to_period("M").astype(str)
    return df


# =========================================================
# 4. KPIs + EDA SUMMARIES
# =========================================================
def calculate_kpis(df):
    total_sales = df["sales"].sum()
    total_profit = df["profit"].sum()
    orders = df["order_id"].nunique()
    return {
        "Total Sales (INR)": round(total_sales, 2),
        "Total Profit (INR)": round(total_profit, 2),
        "Profit Margin (%)": round(total_profit / total_sales * 100, 2),
        "Total Orders": orders,
        "Average Order Value (INR)": round(total_sales / orders, 2),
        "Unique Customers": df["customer_id"].nunique(),
    }


def summarise(df, column):
    """Sales, profit, orders and margin for each value of `column`."""
    table = df.groupby(column).agg(
        sales=("sales", "sum"),
        profit=("profit", "sum"),
        orders=("order_id", "count"),
    )
    table["margin_pct"] = table["profit"] / table["sales"] * 100
    return table.round(2)


def build_summaries(df):
    return {
        "category": summarise(df, "category"),
        "region": summarise(df, "region"),
        "segment": summarise(df, "customer_segment"),
        "payment_mode": summarise(df, "payment_mode"),
        "product": summarise(df, "product"),
        "discount": summarise(df, "discount"),
        "monthly": summarise(df, "year_month").sort_index(),
    }


# =========================================================
# 5. CHARTS
# =========================================================
def save_chart(fig, name):
    fig.tight_layout()
    fig.savefig(CHART_DIR / name, dpi=150)
    plt.close(fig)
    print(f"  saved {name}")


def make_charts(s):
    print("\n--- CHARTS ---")

    # 1. Monthly sales and profit trend
    monthly = s["monthly"]
    fig, ax = plt.subplots(figsize=(11, 5))
    ax.plot(monthly.index, monthly["sales"], marker="o", color=PRIMARY, label="Sales")
    ax.plot(monthly.index, monthly["profit"], marker="o", color=ACCENT, label="Profit")
    ax.set_title("Monthly Sales and Profit Trend")
    ax.set_ylabel("INR (in lakhs)")
    ax.yaxis.set_major_formatter(LAKH)
    ax.tick_params(axis="x", rotation=60)
    ax.legend()
    save_chart(fig, "01_monthly_trend.png")

    # 2. Sales vs profit by category
    ax = s["category"][["sales", "profit"]].plot(
        kind="bar", color=[PRIMARY, ACCENT], figsize=(8, 5)
    )
    ax.set_title("Sales and Profit by Category")
    ax.set_xlabel("")
    ax.set_ylabel("INR (in lakhs)")
    ax.yaxis.set_major_formatter(LAKH)
    ax.tick_params(axis="x", rotation=0)
    save_chart(ax.get_figure(), "02_category_sales_profit.png")

    # 3. Sales by region
    region = s["region"].sort_values("sales", ascending=False)
    fig, ax = plt.subplots(figsize=(7, 5))
    ax.bar(region.index, region["sales"], color=PRIMARY)
    ax.set_title("Sales by Region")
    ax.set_ylabel("INR (in lakhs)")
    ax.yaxis.set_major_formatter(LAKH)
    save_chart(fig, "03_region_sales.png")

    # 4. Top 10 products by sales
    top = s["product"].nlargest(10, "sales").sort_values("sales")
    fig, ax = plt.subplots(figsize=(8, 5))
    ax.barh(top.index, top["sales"], color=ACCENT)
    ax.set_title("Top 10 Products by Sales")
    ax.set_xlabel("INR (in lakhs)")
    ax.xaxis.set_major_formatter(LAKH)
    save_chart(fig, "04_top_products.png")

    # 5. Discount vs profit margin (red bars = losing money)
    disc = s["discount"]
    labels = [f"{int(round(d * 100))}%" for d in disc.index]
    colors = [WARN if m < 0 else PRIMARY for m in disc["margin_pct"]]
    fig, ax = plt.subplots(figsize=(7, 5))
    ax.bar(labels, disc["margin_pct"], color=colors)
    ax.axhline(0, color="gray", linewidth=1)
    ax.set_title("Profit Margin by Discount Level")
    ax.set_xlabel("Discount given")
    ax.set_ylabel("Profit margin (%)")
    save_chart(fig, "05_discount_vs_margin.png")

    # 6. Sales share by customer segment
    seg = s["segment"]
    fig, ax = plt.subplots(figsize=(6, 6))
    ax.pie(
        seg["sales"], labels=seg.index, autopct="%1.1f%%", startangle=90,
        colors=[PRIMARY, ACCENT, "#845EF7"], wedgeprops={"width": 0.45},
    )
    ax.set_title("Sales Share by Customer Segment")
    save_chart(fig, "06_segment_share.png")


# =========================================================
# 6. INSIGHTS (calculated from the data, not typed by hand)
# =========================================================
def margin(frame):
    return frame["profit"].sum() / frame["sales"].sum() * 100


def build_insights(df, s):
    total_sales = df["sales"].sum()
    lines = ["KEY INSIGHTS", "=" * 60]

    # Category
    cat = s["category"]
    top_cat = cat["sales"].idxmax()
    top_share = cat.loc[top_cat, "sales"] / total_sales * 100
    best_cat = cat["margin_pct"].idxmax()
    worst_cat = cat["margin_pct"].idxmin()
    lines.append(f"1. '{top_cat}' is the biggest category, with {top_share:.1f}% of total sales.")
    lines.append(
        f"2. Profit margin is highest in '{best_cat}' ({cat.loc[best_cat, 'margin_pct']:.1f}%) "
        f"and lowest in '{worst_cat}' ({cat.loc[worst_cat, 'margin_pct']:.1f}%)."
    )

    # Region
    reg = s["region"]
    best_reg, worst_reg = reg["sales"].idxmax(), reg["sales"].idxmin()
    lines.append(
        f"3. '{best_reg}' is the top region by sales; '{worst_reg}' is the weakest "
        f"({reg.loc[best_reg, 'sales'] / reg.loc[worst_reg, 'sales']:.2f}x gap)."
    )

    # Seasonality
    by_month = df.groupby("month_name")["sales"].sum()
    peak_month, low_month = by_month.idxmax(), by_month.idxmin()
    lines.append(f"4. Sales peak in {peak_month} and are lowest in {low_month}.")

    # Growth
    yearly = df.groupby("year")["sales"].sum()
    if len(yearly) >= 2:
        growth = (yearly.iloc[-1] / yearly.iloc[-2] - 1) * 100
        lines.append(f"5. Sales in {yearly.index[-1]} changed by {growth:+.1f}% compared with {yearly.index[-2]}.")

    # Discounts
    no_disc = df[df["discount"] == 0]
    high_disc = df[df["discount"] >= 0.15]
    loss_pct = (df["profit"] < 0).mean() * 100
    lines.append(
        f"6. Orders with 15%+ discount earn a {margin(high_disc):.1f}% margin, versus "
        f"{margin(no_disc):.1f}% for orders with no discount. "
        f"{loss_pct:.1f}% of all orders lose money."
    )

    # Products
    top3 = s["product"].nlargest(3, "sales")
    top3_share = top3["sales"].sum() / total_sales * 100
    lines.append(f"7. The top 3 products ({', '.join(top3.index)}) make up {top3_share:.1f}% of sales.")

    # Payment
    pay = s["payment_mode"]["orders"].idxmax()
    lines.append(f"8. '{pay}' is the most used payment mode.")

    lines += ["", "RECOMMENDATIONS", "=" * 60]
    lines.append(f"- Review discount limits, especially for '{worst_cat}', the lowest-margin category.")
    lines.append(f"- Plan stock and marketing ahead of {peak_month}, the strongest month.")
    lines.append(f"- Study what works in '{best_reg}' and test it in '{worst_reg}'.")

    return "\n".join(lines)


# =========================================================
# 7. EXPORT
# =========================================================
def export_excel(kpis, s):
    path = REPORT_DIR / "sales_summary.xlsx"
    with pd.ExcelWriter(path, engine="openpyxl") as writer:
        pd.DataFrame(list(kpis.items()), columns=["KPI", "Value"]).to_excel(
            writer, sheet_name="KPIs", index=False
        )
        for key in ("category", "region", "segment", "payment_mode", "monthly"):
            s[key].to_excel(writer, sheet_name=key.title())
        s["product"].sort_values("sales", ascending=False).head(10).to_excel(
            writer, sheet_name="Top Products"
        )
    print(f"  saved {path.name}")


# =========================================================
# MAIN
# =========================================================
def main():
    df = add_features(clean_data(load_data()))
    df.to_csv(CLEAN_FILE, index=False)
    print(f"\nClean data saved to {CLEAN_FILE}")

    print("\n--- EXPLORATORY DATA ANALYSIS ---")
    print(df[["quantity", "unit_price", "discount", "sales", "profit"]].describe().round(2))

    kpis = calculate_kpis(df)
    print("\nKPIs:")
    for name, value in kpis.items():
        print(f"  {name}: {value:,}")

    summaries = build_summaries(df)
    make_charts(summaries)

    insights = build_insights(df, summaries)
    (REPORT_DIR / "insights.txt").write_text(insights, encoding="utf-8")
    print("\n" + insights)

    print("\n--- EXCEL EXPORT ---")
    export_excel(kpis, summaries)
    print("\nDone! Check the outputs/ folder.")


if __name__ == "__main__":
    main()