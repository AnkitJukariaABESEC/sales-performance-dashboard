"""Reproducible 24-month synthetic multi-table generator for Sales Performance Dashboard.

Generates interconnected raw CSVs in `data/raw/`:
- raw_products.csv (40 products across 8 categories)
- raw_regions.csv (25 region/city/channel combinations)
- raw_customer_segments.csv (45 segment/gender/age_group combinations)
- raw_sales_reps.csv (30 sales representatives across 3 experience tiers)
- raw_sales_orders.csv (15,000 base transactions + 150 duplicates spanning 2024-2025,
  with realistic drivers, seasonality, order statuses, and 10 controlled QA issue types)
- reports/injected_issues_manifest.csv
"""

from __future__ import annotations

import uuid
from pathlib import Path
import numpy as np
import pandas as pd

# ---------------------------------------------------------------------------
# Configuration (Fixed Seed, Size, 24-Month Date Span)
# ---------------------------------------------------------------------------
RANDOM_SEED = 42
BASE_ORDER_COUNT = 15000
DATE_START = "2024-01-01"
DATE_END = "2025-12-31"  # Full 24 months

PROJECT_ROOT = Path(__file__).resolve().parent.parent
RAW_DIR = PROJECT_ROOT / "data" / "raw"
REPORTS_DIR = PROJECT_ROOT / "reports"


def build_dimension_tables(rng: np.random.Generator) -> dict[str, pd.DataFrame]:
    """Create canonical raw dimension tables for OmniRetail Commerce."""
    catalog = [
        ("Electronics", "Audio", "Wireless Noise-Canceling Headphones", 179.99, 98.00),
        ("Electronics", "Computers", "14-inch Ultrabook Pro", 899.00, 590.00),
        ("Electronics", "Mobile", "Smart Fitness Watch X2", 229.50, 125.00),
        ("Electronics", "Accessories", "USB-C GaN Fast Charger", 49.99, 21.00),
        ("Electronics", "Display", "27-inch 4K IPS Monitor", 349.00, 210.00),
        ("Home & Kitchen", "Appliances", "Espresso Barista Machine", 279.00, 155.00),
        ("Home & Kitchen", "Cookware", "Cast Iron Dutch Oven", 119.00, 62.00),
        ("Home & Kitchen", "Bedding", "Organic Cotton Sheet Set", 89.50, 40.00),
        ("Home & Kitchen", "Lighting", "Smart Ambient Floor Lamp", 109.00, 52.00),
        ("Home & Kitchen", "Storage", "Modular Pantry Organizer Set", 59.00, 25.00),
        ("Apparel", "Outerwear", "All-Weather Parka Jacket", 149.00, 68.00),
        ("Apparel", "Footwear", "Trail Running Sneakers", 118.00, 54.00),
        ("Apparel", "Casual", "Merino Wool Crew Sweater", 84.00, 38.00),
        ("Apparel", "Activewear", "Compression Training Leggings", 64.00, 27.00),
        ("Apparel", "Formal", "Tailored Linen Blazer", 165.00, 76.00),
        ("Sports & Outdoors", "Fitness", "Adjustable Dumbbell Pair", 215.00, 118.00),
        ("Sports & Outdoors", "Camping", "4-Person Dome Tent", 189.00, 96.00),
        ("Sports & Outdoors", "Cycling", "Commuter Bike Helmet", 74.00, 33.00),
        ("Sports & Outdoors", "Yoga", "Eco-Grip Cork Yoga Mat", 54.00, 22.00),
        ("Sports & Outdoors", "Hydration", "Insulated Steel Flask 32oz", 34.00, 13.00),
        ("Beauty & Personal Care", "Skincare", "Vitamin C Brightening Serum", 46.00, 15.00),
        ("Beauty & Personal Care", "Haircare", "Ionic Ceramic Hair Dryer", 95.00, 44.00),
        ("Beauty & Personal Care", "Grooming", "Precision Beard Trimmer Kit", 68.00, 30.00),
        ("Beauty & Personal Care", "Fragrance", "Botanical Eau de Parfum", 112.00, 42.00),
        ("Beauty & Personal Care", "Bath", "Aromatherapy Spa Gift Box", 52.00, 21.00),
        ("Books & Media", "Technical", "Data Analytics & SQL Handbook", 58.00, 24.00),
        ("Books & Media", "Fiction", "Modern Sci-Fi Hardcover Set", 44.00, 18.00),
        ("Books & Media", "Business", "Product Strategy Playbook", 36.00, 14.00),
        ("Books & Media", "Audio Media", "Vinyl Collector Edition LP", 42.00, 19.00),
        ("Books & Media", "Academic", "Linear Algebra Workbook", 49.00, 20.00),
        ("Toys & Games", "STEM", "Programmable Robotics Kit", 129.00, 66.00),
        ("Toys & Games", "Board Games", "Strategy Tabletop Game", 48.00, 20.00),
        ("Toys & Games", "Building", "Architecture Brick Set 1200pc", 89.00, 43.00),
        ("Toys & Games", "Puzzles", "Wooden 3D Mechanical Puzzle", 39.00, 16.00),
        ("Toys & Games", "Plush", "Organic Plush Dino Companion", 28.00, 11.00),
        ("Office Supplies", "Furniture", "Ergonomic Mesh Task Chair", 265.00, 142.00),
        ("Office Supplies", "Stationery", "Fountain Pen & Leather Journal", 45.00, 18.00),
        ("Office Supplies", "Desk Tech", "Dual-Arm Monitor Stand", 78.00, 37.00),
        ("Office Supplies", "Paper", "Recycled Copy Paper Case", 42.00, 21.00),
        ("Office Supplies", "Organization", "Acoustic Desk Partition", 92.00, 45.00),
    ]
    raw_products = pd.DataFrame(
        [
            {
                "product_id": idx + 1,
                "product_category": row[0],
                "sub_category": row[1],
                "product_name": row[2],
                "base_unit_price": row[3],
                "unit_cost": row[4],
            }
            for idx, row in enumerate(catalog)
        ]
    )

    geo_rows = [
        ("North", "New York"), ("North", "Boston"), ("North", "Chicago"), ("North", "Toronto"), ("North", "Seattle"),
        ("South", "Austin"), ("South", "Atlanta"), ("South", "Miami"), ("South", "Dallas"), ("South", "Charlotte"),
        ("East", "Philadelphia"), ("East", "Newark"), ("East", "Baltimore"), ("East", "Pittsburgh"), ("East", "Raleigh"),
        ("West", "San Francisco"), ("West", "Los Angeles"), ("West", "Denver"), ("West", "Phoenix"), ("West", "San Diego"),
        ("Central", "Columbus"), ("Central", "Indianapolis"), ("Central", "Kansas City"), ("Central", "Minneapolis"), ("Central", "Nashville"),
    ]
    channels = ["Online Web", "Mobile App", "Retail Store", "Wholesale Partner"]
    region_records = []
    reg_id = 1
    for reg_name, city in geo_rows:
        for ch in channels:
            region_records.append(
                {
                    "region_id": reg_id,
                    "region_name": reg_name,
                    "state_or_city": city,
                    "sales_channel": ch,
                }
            )
            reg_id += 1
    raw_regions = pd.DataFrame(region_records)

    seg_records = []
    seg_id = 1
    for seg_name in ["Consumer", "Corporate", "VIP Loyalty"]:
        for gender in ["Male", "Female", "Other"]:
            for age_grp in ["18-24", "25-34", "35-44", "45-54", "55+"]:
                seg_records.append(
                    {
                        "segment_id": seg_id,
                        "segment_name": seg_name,
                        "customer_gender": gender,
                        "age_group": age_grp,
                    }
                )
                seg_id += 1
    raw_customer_segments = pd.DataFrame(seg_records)

    rep_names = [
        ("Aarav Sharma", "Senior"), ("Priya Nair", "Senior"), ("Rohan Verma", "Senior"),
        ("Emily Carter", "Senior"), ("Liam Brooks", "Senior"), ("Sophia Chen", "Senior"),
        ("Daniel Kim", "Senior"), ("Maya Patel", "Senior"), ("Noah Williams", "Senior"),
        ("Ananya Gupta", "Senior"), ("Ethan Davis", "Mid-Level"), ("Chloe Martinez", "Mid-Level"),
        ("Arjun Mehta", "Mid-Level"), ("Olivia Scott", "Mid-Level"), ("Lucas Brown", "Mid-Level"),
        ("Neha Kapoor", "Mid-Level"), ("Mason Clark", "Mid-Level"), ("Zoe Adams", "Mid-Level"),
        ("Kabir Joshi", "Mid-Level"), ("Grace Lee", "Mid-Level"), ("Vikram Rao", "Associate"),
        ("Hannah Taylor", "Associate"), ("Siddharth Iyer", "Associate"), ("Ava Wilson", "Associate"),
        ("Ryan Cooper", "Associate"), ("Meera Krishnan", "Associate"), ("Jack Turner", "Associate"),
        ("Ishita Bose", "Associate"), ("Owen Reed", "Associate"), ("Tara Singh", "Associate"),
    ]
    raw_sales_reps = pd.DataFrame(
        [
            {"rep_id": idx + 1, "sales_representative": name, "rep_tier": tier}
            for idx, (name, tier) in enumerate(rep_names)
        ]
    )

    return {
        "raw_products": raw_products,
        "raw_regions": raw_regions,
        "raw_customer_segments": raw_customer_segments,
        "raw_sales_reps": raw_sales_reps,
    }


def generate_orders_with_drivers(
    rng: np.random.Generator, dims: dict[str, pd.DataFrame]
) -> tuple[pd.DataFrame, list[dict]]:
    """Generate 15,000 base orders with realistic drivers, seasonality, and 10 injected QA issues."""
    prods = dims["raw_products"]
    regs = dims["raw_regions"]
    segs = dims["raw_customer_segments"]
    reps = dims["raw_sales_reps"]

    # 1. Seasonal Date Sampling across 24 months
    all_dates = pd.date_range(DATE_START, DATE_END, freq="D")
    month_weights = {
        1: 0.92, 2: 0.85, 3: 1.12, 4: 0.98, 5: 1.00, 6: 1.02,
        7: 1.03, 8: 1.15, 9: 1.04, 10: 1.06, 11: 1.35, 12: 1.48,
    }
    raw_w = np.array([month_weights[d.month] for d in all_dates], dtype=float)
    raw_w /= raw_w.sum()
    order_dates = pd.to_datetime(rng.choice(all_dates, size=BASE_ORDER_COUNT, p=raw_w))

    # 2. Product, Region, Segment, Rep assignment with realistic probability weights
    prod_weights = np.where(prods["product_category"].isin(["Electronics", "Home & Kitchen"]), 1.35, 1.0)
    prod_weights /= prod_weights.sum()
    prod_idx = rng.choice(len(prods), size=BASE_ORDER_COUNT, p=prod_weights)
    chosen_prods = prods.iloc[prod_idx].reset_index(drop=True)

    reg_weights = np.where(regs["region_name"].isin(["North", "West"]), 1.30, 1.0)
    reg_weights = np.where(regs["sales_channel"] == "Online Web", reg_weights * 1.45, reg_weights)
    reg_weights /= reg_weights.sum()
    reg_idx = rng.choice(len(regs), size=BASE_ORDER_COUNT, p=reg_weights)
    chosen_regs = regs.iloc[reg_idx].reset_index(drop=True)

    seg_weights = np.where(segs["segment_name"] == "Consumer", 1.8, np.where(segs["segment_name"] == "Corporate", 1.1, 0.7))
    seg_weights /= seg_weights.sum()
    seg_idx = rng.choice(len(segs), size=BASE_ORDER_COUNT, p=seg_weights)
    chosen_segs = segs.iloc[seg_idx].reset_index(drop=True)

    rep_weights = np.where(reps["rep_tier"] == "Senior", 1.4, np.where(reps["rep_tier"] == "Mid-Level", 1.0, 0.75))
    rep_weights /= rep_weights.sum()
    rep_idx = rng.choice(len(reps), size=BASE_ORDER_COUNT, p=rep_weights)
    chosen_reps = reps.iloc[rep_idx].reset_index(drop=True)

    # 3. Quantity & Pricing Drivers
    qty_base = rng.integers(1, 4, size=BASE_ORDER_COUNT)
    wholesale_boost = np.where(chosen_regs["sales_channel"] == "Wholesale Partner", rng.integers(2, 6, size=BASE_ORDER_COUNT), 0)
    vip_boost = np.where(chosen_segs["segment_name"].isin(["Corporate", "VIP Loyalty"]), rng.integers(0, 2, size=BASE_ORDER_COUNT), 0)
    quantity = qty_base + wholesale_boost + vip_boost

    price_jitter = rng.normal(1.0, 0.04, size=BASE_ORDER_COUNT)
    unit_price = np.round(chosen_prods["base_unit_price"].to_numpy() * np.clip(price_jitter, 0.88, 1.12), 2)
    gross_sales = np.round(unit_price * quantity, 2)

    # 4. Promo & Discount Drivers (higher in Q4 & Apparel/Electronics)
    q4_mask = pd.Series(order_dates).dt.month.isin([11, 12]).to_numpy()
    promo_prob = np.where(q4_mask, 0.52, 0.34)
    is_promo = rng.random(BASE_ORDER_COUNT) < promo_prob
    disc_pct = np.where(is_promo, rng.uniform(0.08, 0.22, size=BASE_ORDER_COUNT), 0.0)
    discount_amount = np.round(gross_sales * disc_pct, 2)
    net_sales = np.round(gross_sales - discount_amount, 2)

    # 5. Customer Age consistent with age_group
    age_bounds = {"18-24": (18, 24), "25-34": (25, 34), "35-44": (35, 44), "45-54": (45, 54), "55+": (55, 72)}
    customer_age = np.array(
        [int(rng.integers(age_bounds[ag][0], age_bounds[ag][1] + 1)) for ag in chosen_segs["age_group"]],
        dtype=float,
    )

    # 6. Order Lifecycle Outcomes (Completed ~86%, Returned ~6%, Pending ~4%, Cancelled ~4%)
    cat_arr = chosen_prods["product_category"].to_numpy()
    ret_prob = np.where(cat_arr == "Apparel", 0.11, np.where(cat_arr == "Beauty & Personal Care", 0.08, 0.05))
    u = rng.random(BASE_ORDER_COUNT)
    order_status = np.where(
        u < 0.04,
        "Cancelled",
        np.where(u < 0.08, "Pending", np.where(u < 0.08 + ret_prob, "Returned", "Completed")),
    )

    # Fulfillment lag (Senior reps ship slightly faster)
    base_lag = np.where(chosen_reps["rep_tier"] == "Senior", rng.integers(1, 4, size=BASE_ORDER_COUNT), rng.integers(2, 8, size=BASE_ORDER_COUNT))
    ship_dates = pd.Series(order_dates) + pd.to_timedelta(base_lag, unit="D")

    df = pd.DataFrame(
        {
            "sales_id": [str(uuid.UUID(int=int(rng.integers(0, 2**63 - 1)))) for _ in range(BASE_ORDER_COUNT)],
            "order_date": pd.Series(order_dates).dt.strftime("%Y-%m-%d").astype(object),
            "ship_date": ship_dates.dt.strftime("%Y-%m-%d").astype(object),
            "product_id": chosen_prods["product_id"].to_numpy(),
            "product_category": chosen_prods["product_category"].astype(object),
            "region_id": chosen_regs["region_id"].to_numpy(),
            "sales_channel": chosen_regs["sales_channel"].astype(object),
            "segment_id": chosen_segs["segment_id"].to_numpy(),
            "customer_gender": chosen_segs["customer_gender"].astype(object),
            "customer_age": customer_age.astype(object),
            "rep_id": chosen_reps["rep_id"].to_numpy(),
            "quantity": quantity.astype(object),
            "unit_price": unit_price.astype(object),
            "gross_sales": gross_sales.astype(object),
            "discount_amount": discount_amount.astype(object),
            "net_sales": net_sales.astype(object),
            "is_promo_applied": np.where(is_promo, "Y", "N").astype(object),
            "order_status": order_status.astype(object),
        }
    )

    manifest: list[dict] = []

    # Legitimately empty values for Pending & Cancelled orders (MUST be retained, NOT treated as errors)
    legit_pending_cancel = df["order_status"].isin(["Pending", "Cancelled"])
    df.loc[legit_pending_cancel, "ship_date"] = None
    df.loc[legit_pending_cancel, "net_sales"] = None
    df.loc[df["order_status"] == "Cancelled", "gross_sales"] = None
    df.loc[df["order_status"] == "Cancelled", "discount_amount"] = None
    manifest.append(
        {
            "issue": "legitimately_empty_status_rows",
            "rows_injected": int(legit_pending_cancel.sum()),
        }
    )

    # Choose injection pool strictly from Completed rows so slices never collide
    completed_indices = df.index[df["order_status"] == "Completed"].to_numpy().copy()
    rng.shuffle(completed_indices)
    cursor = 0

    def take_slice(n: int) -> list[int]:
        nonlocal cursor
        sl = completed_indices[cursor : cursor + n].tolist()
        cursor += n
        return sl

    # 1. Missing values in non-key demographic fields (200)
    idx_missing = take_slice(200)
    df.loc[idx_missing[:100], "customer_age"] = None
    df.loc[idx_missing[100:], "customer_gender"] = None
    manifest.append({"issue": "missing_non_key_demographics", "rows_injected": len(idx_missing)})

    # 2. Inconsistent category labels (case, spaces, spelling) (180)
    idx_cat = take_slice(180)
    messy_cats = ["  electronics ", "APPAREL", "Electrnics", "home & ktchen", "  books & media", "TOYS & GAMES"]
    for i, r_idx in enumerate(idx_cat):
        df.loc[r_idx, "product_category"] = messy_cats[i % len(messy_cats)]
    manifest.append({"issue": "inconsistent_category_labels", "rows_injected": len(idx_cat)})

    # 3. Invalid categorical values (60)
    idx_inv_cat = take_slice(60)
    df.loc[idx_inv_cat[:30], "product_category"] = "Unknown_Cat_X"
    df.loc[idx_inv_cat[30:], "sales_channel"] = "Invalid_Channel_Z"
    manifest.append({"issue": "invalid_categorical_values", "rows_injected": len(idx_inv_cat)})

    # 4. Incorrect date formats (120)
    idx_dates = take_slice(120)
    for i, r_idx in enumerate(idx_dates):
        if i < 40:
            d = pd.to_datetime(df.loc[r_idx, "order_date"])
            df.loc[r_idx, "order_date"] = d.strftime("%d/%m/%Y")
        elif i < 80:
            d = pd.to_datetime(df.loc[r_idx, "order_date"])
            df.loc[r_idx, "order_date"] = d.strftime("%Y.%m.%d")
        else:
            df.loc[r_idx, "order_date"] = "bad-date"
    manifest.append({"issue": "incorrect_date_formats", "rows_injected": len(idx_dates)})

    # 5. End date earlier than start date / negative durations (80)
    idx_neg_dur = take_slice(80)
    for r_idx in idx_neg_dur:
        d = pd.to_datetime(df.loc[r_idx, "order_date"])
        df.loc[r_idx, "ship_date"] = (d - pd.Timedelta(days=4)).strftime("%Y-%m-%d")
    manifest.append({"issue": "ship_date_before_order_date", "rows_injected": len(idx_neg_dur)})

    # 6. Impossible numeric values (100)
    idx_imp_num = take_slice(100)
    df.loc[idx_imp_num[:25], "gross_sales"] = -150.00
    df.loc[idx_imp_num[25:50], "gross_sales"] = 0.00
    df.loc[idx_imp_num[50:75], "discount_amount"] = -25.00
    df.loc[idx_imp_num[75:], "customer_age"] = 185
    manifest.append({"issue": "impossible_numeric_values", "rows_injected": len(idx_imp_num)})

    # 7. Orphan foreign keys (70)
    idx_orphan = take_slice(70)
    df.loc[idx_orphan[:35], "product_id"] = 9999
    df.loc[idx_orphan[35:], "region_id"] = 9999
    manifest.append({"issue": "orphan_foreign_keys", "rows_injected": len(idx_orphan)})

    # 8. Inconsistent flag encodings (200)
    idx_flags = take_slice(200)
    mixed_flags = ["true", "False", "1", "0", "yes", "no", "y", "n"]
    for i, r_idx in enumerate(idx_flags):
        df.loc[r_idx, "is_promo_applied"] = mixed_flags[i % len(mixed_flags)]
    manifest.append({"issue": "inconsistent_flag_encodings", "rows_injected": len(idx_flags)})

    # 9. Duplicate records (150 clean completed rows appended)
    idx_dups = take_slice(150)
    dup_df = df.loc[idx_dups].copy()
    df = pd.concat([df, dup_df], ignore_index=True)
    manifest.append({"issue": "duplicate_records", "rows_injected": len(dup_df)})

    return df, manifest


def main() -> None:
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)

    # Remove old QA sidecar files if present
    for old_raw in ["qa_injected_batch.csv", "raw_dim_product.csv", "raw_dim_region.csv"]:
        p = RAW_DIR / old_raw
        if p.exists():
            p.unlink()

    rng = np.random.default_rng(RANDOM_SEED)
    dims = build_dimension_tables(rng)
    for name, frame in dims.items():
        frame.to_csv(RAW_DIR / f"{name}.csv", index=False)

    orders_df, manifest = generate_orders_with_drivers(rng, dims)
    orders_df.to_csv(RAW_DIR / "raw_sales_orders.csv", index=False)

    manifest_df = pd.DataFrame(manifest)
    manifest_df.to_csv(REPORTS_DIR / "injected_issues_manifest.csv", index=False)

    print(f"Generated {len(orders_df):,} raw synthetic orders spanning {DATE_START} to {DATE_END}")
    print(manifest_df.to_string(index=False))


if __name__ == "__main__":
    main()
