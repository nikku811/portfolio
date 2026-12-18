"""
Generate a SYNTHETIC retail sales dataset for practice.

The data is random but uses a fixed seed, so you get the same file every time.
It is NOT real company data. Some problems (duplicates, missing values, messy
text) are added on purpose so we can practise data cleaning.
"""

from pathlib import Path

import numpy as np
import pandas as pd

SEED = 42
N_ORDERS = 2000
OUTPUT_FILE = Path(__file__).resolve().parent.parent / "data" / "raw" / "sales_data.csv"

rng = np.random.default_rng(SEED)

# category -> {product: typical price in INR}
CATALOG = {
    "Technology": {
        "Laptop": 55000, "Smartphone": 22000, "Headphones": 2500,
        "Monitor": 12000, "Keyboard": 1500,
    },
    "Furniture": {
        "Office Chair": 7000, "Desk": 12000, "Bookshelf": 6000, "Table Lamp": 1200,
    },
    "Office Supplies": {
        "Notebook Pack": 300, "Pen Set": 250, "Printer Paper": 450,
        "Stapler": 150, "File Organizer": 600,
    },
}
CATEGORY_PROBS = [0.25, 0.20, 0.55]  # same order as the CATALOG keys

# Cost as a share of price. Technology has thin margins, supplies have fat ones.
COST_RATIO = {
    "Technology": (0.78, 0.88),
    "Furniture": (0.65, 0.80),
    "Office Supplies": (0.50, 0.65),
}
QTY_RANGE = {"Technology": (1, 3), "Furniture": (1, 4), "Office Supplies": (1, 10)}

REGIONS = {
    "North": ["Delhi", "Chandigarh", "Jaipur"],
    "South": ["Bengaluru", "Chennai", "Hyderabad"],
    "East": ["Kolkata", "Bhubaneswar", "Patna"],
    "West": ["Mumbai", "Pune", "Ahmedabad"],
}

SEGMENTS = ["Consumer", "Corporate", "Small Business"]
SEGMENT_PROBS = [0.5, 0.3, 0.2]

PAYMENT_MODES = ["UPI", "Credit Card", "Debit Card", "Net Banking", "Cash on Delivery"]
PAYMENT_PROBS = [0.35, 0.25, 0.15, 0.10, 0.15]

DISCOUNTS = [0, 0.05, 0.10, 0.15, 0.20]
DISCOUNT_PROBS = [0.40, 0.20, 0.20, 0.10, 0.10]

# Festive months (Oct-Dec) sell more, and the business grows 25% in year 2.
MONTH_FACTOR = {1: 0.8, 2: 0.8, 3: 0.9, 4: 0.9, 5: 0.95, 6: 0.9,
                7: 0.9, 8: 1.0, 9: 1.05, 10: 1.3, 11: 1.5, 12: 1.4}

all_days = pd.date_range("2023-01-01", "2024-12-31", freq="D")
day_weights = np.array(
    [MONTH_FACTOR[d.month] * (1 + 0.25 * (d.year - 2023)) for d in all_days]
)
day_weights = day_weights / day_weights.sum()
day_positions = rng.choice(len(all_days), size=N_ORDERS, p=day_weights)


def build_clean_orders():
    """Create perfectly clean orders first."""
    rows = []
    categories = list(CATALOG)

    for i in range(N_ORDERS):
        category = str(rng.choice(categories, p=CATEGORY_PROBS))
        product = str(rng.choice(list(CATALOG[category])))
        base_price = CATALOG[category][product]
        region = str(rng.choice(list(REGIONS)))
        city = str(rng.choice(REGIONS[region]))
        low, high = QTY_RANGE[category]

        unit_price = round(base_price * rng.uniform(0.95, 1.05), 2)
        unit_cost = round(unit_price * rng.uniform(*COST_RATIO[category]), 2)

        rows.append({
            "order_id": f"ORD-{100001 + i}",
            "order_date": all_days[day_positions[i]].strftime("%Y-%m-%d"),
            "customer_id": f"CUST-{int(rng.integers(1, 401)):04d}",
            "customer_segment": str(rng.choice(SEGMENTS, p=SEGMENT_PROBS)),
            "region": region,
            "city": city,
            "category": category,
            "product": product,
            "quantity": int(rng.integers(low, high + 1)),
            "unit_price": unit_price,
            "unit_cost": unit_cost,
            "discount": float(rng.choice(DISCOUNTS, p=DISCOUNT_PROBS)),
            "payment_mode": str(rng.choice(PAYMENT_MODES, p=PAYMENT_PROBS)),
        })
    return pd.DataFrame(rows)


def add_data_problems(df):
    """Make the data messy, like real-world data."""
    df = df.copy()

    # 1. Inconsistent region text: "north", "NORTH", "  North  "
    for i in df.sample(frac=0.05, random_state=1).index:
        value = df.at[i, "region"]
        df.at[i, "region"] = str(rng.choice([value.lower(), value.upper(), f"  {value}  "]))

    # 2. Missing values
    df.loc[df.sample(frac=0.03, random_state=2).index, "discount"] = np.nan
    df.loc[df.sample(frac=0.01, random_state=3).index, "city"] = np.nan

    # 3. Duplicate rows (25 exact copies), then shuffle the row order
    duplicates = df.sample(n=25, random_state=4)
    df = pd.concat([df, duplicates])
    return df.sample(frac=1, random_state=SEED).reset_index(drop=True)


if __name__ == "__main__":
    data = add_data_problems(build_clean_orders())
    OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)
    data.to_csv(OUTPUT_FILE, index=False)
    print(f"Created {OUTPUT_FILE}")
    print(f"Rows: {len(data)} | Columns: {len(data.columns)}")