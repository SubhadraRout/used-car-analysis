"""Stage 1 - cleaning + feature engineering for the CarDekho used-car dataset.

Run directly:  python src/clean.py
Produces:      data/processed/cars_clean.csv, data/processed/cars.db,
               data/processed/clean_stats.json
"""

from __future__ import annotations

import json
import sqlite3
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW_PATH = ROOT / "data" / "raw" / "Car details v3.csv"
PROCESSED_DIR = ROOT / "data" / "processed"
CLEAN_CSV = PROCESSED_DIR / "cars_clean.csv"
DB_PATH = PROCESSED_DIR / "cars.db"
STATS_PATH = PROCESSED_DIR / "clean_stats.json"

EXPECTED_COLUMNS = [
    "name", "year", "selling_price", "km_driven", "fuel", "seller_type",
    "transmission", "owner", "mileage", "engine", "max_power", "torque", "seats",
]

NUMERIC_TEXT_COLUMNS = {
    "mileage": "mileage_kmpl",
    "engine": "engine_cc",
    "max_power": "max_power_bhp",
}


def load_raw(path: Path = RAW_PATH) -> pd.DataFrame:
    """Read the raw CSV and check that the expected 13 columns are present."""
    df = pd.read_csv(path, encoding="utf-8-sig")
    missing = [c for c in EXPECTED_COLUMNS if c not in df.columns]
    if missing:
        raise ValueError(f"Raw file is missing expected columns: {missing}")
    return df


def _to_number(series: pd.Series) -> pd.Series:
    """'23.4 kmpl' / '1248 CC' / '103.52 bhp' -> float."""
    return pd.to_numeric(
        series.astype(str).str.extract(r"([\d.]+)", expand=False), errors="coerce"
    )


def _standardise_brand(name: str) -> str:
    brand = str(name).strip().split()[0]
    # some names start with a two-word brand
    if brand.lower() == "land":
        return "Land Rover"
    if brand.isupper() and len(brand) > 3:
        brand = brand.title()
    return brand


def add_features(df: pd.DataFrame) -> pd.DataFrame:
    """car_age, price_lakh, km_per_year, age_group, price_segment."""
    max_year = int(df["year"].max())
    df = df.copy()
    df["car_age"] = max_year - df["year"]
    df["price_lakh"] = (df["selling_price"] / 100_000).round(3)
    # a brand-new car (car_age == 0) still needs a denominator for km/year
    df["km_per_year"] = (df["km_driven"] / df["car_age"].clip(lower=1)).round(0)

    df["age_group"] = pd.cut(
        df["car_age"],
        bins=[-1, 3, 6, 10, float("inf")],
        labels=["0-3", "4-6", "7-10", "10+"],
    ).astype(str)

    df["price_segment"] = pd.cut(
        df["price_lakh"],
        bins=[-0.001, 3, 8, 20, float("inf")],
        labels=["Budget", "Mid", "Premium", "Luxury"],
    ).astype(str)
    return df


def clean(df: pd.DataFrame | None = None) -> tuple[pd.DataFrame, dict]:
    """Full cleaning pass. Returns the clean frame plus a stats dict used by
    the notebooks, the dashboard and the README."""
    if df is None:
        df = load_raw()

    stats: dict = {
        "raw_rows": int(len(df)),
        "raw_cols": int(df.shape[1]),
        "raw_columns": list(df.columns),
    }

    # 1. exact duplicates
    n_before = len(df)
    df = df.drop_duplicates().reset_index(drop=True)
    stats["duplicates_removed"] = int(n_before - len(df))
    stats["rows_after_dedup"] = int(len(df))

    # 2. parse the three text-numeric columns, then drop inconsistent torque text
    stats["missing_before_fill"] = {}
    for src, dst in NUMERIC_TEXT_COLUMNS.items():
        df[dst] = _to_number(df[src])
        stats["missing_before_fill"][dst] = int(df[dst].isna().sum())
    stats["missing_before_fill"]["seats"] = int(df["seats"].isna().sum())
    df = df.drop(columns=["torque", "mileage", "engine", "max_power"])

    # 3. impute: seats with the mode, the numeric columns with the median
    seat_mode = df["seats"].mode().iloc[0]
    stats["seat_mode_filled"] = float(seat_mode)
    df["seats"] = df["seats"].fillna(seat_mode)
    stats["medians_filled"] = {}
    for col in NUMERIC_TEXT_COLUMNS.values():
        median = df[col].median()
        stats["medians_filled"][col] = round(float(median), 3)
        df[col] = df[col].fillna(median)
    stats["rows_imputed"] = int(
        sum(stats["missing_before_fill"].values())
    )

    # 4. brand from the listing name
    df["brand"] = df["name"].map(_standardise_brand)
    stats["brands"] = int(df["brand"].nunique())

    # 5. single extreme-odometer tail
    km_cutoff = float(df["km_driven"].quantile(0.999))
    n_before = len(df)
    df = df[df["km_driven"] <= km_cutoff].reset_index(drop=True)
    stats["km_cutoff_999"] = int(km_cutoff)
    stats["rows_dropped_km_outlier"] = int(n_before - len(df))

    # 6. consistent casing
    df["fuel"] = df["fuel"].str.strip().str.title()
    df["transmission"] = df["transmission"].str.strip().str.title()
    df["owner"] = df["owner"].str.strip().str.title()
    df["seller_type"] = df["seller_type"].str.strip().str.title()

    df = add_features(df)
    df = df[
        ["name", "brand", "year", "car_age", "age_group", "selling_price",
         "price_lakh", "price_segment", "km_driven", "km_per_year", "fuel",
         "seller_type", "transmission", "owner", "mileage_kmpl", "engine_cc",
         "max_power_bhp", "seats"]
    ]

    stats["clean_rows"] = int(len(df))
    stats["clean_cols"] = int(df.shape[1])
    stats["dataset_max_year"] = int(df["year"].max())
    stats["dataset_min_year"] = int(df["year"].min())
    stats["luxury_rows"] = int((df["price_segment"] == "Luxury").sum())
    stats["rows_changed"] = stats["raw_rows"] - stats["clean_rows"]
    return df, stats


def save(df: pd.DataFrame, stats: dict) -> None:
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    df.to_csv(CLEAN_CSV, index=False)
    with sqlite3.connect(DB_PATH) as conn:
        df.to_sql("cars", conn, if_exists="replace", index=False)
    STATS_PATH.write_text(json.dumps(stats, indent=2), encoding="utf-8")


def main() -> None:
    df, stats = clean()
    save(df, stats)
    print(f"raw            : {stats['raw_rows']:,} rows x {stats['raw_cols']} cols")
    print(f"duplicates     : {stats['duplicates_removed']:,} removed")
    print(f"missing filled : {stats['rows_imputed']:,} cells")
    print(f"km outlier cut : {stats['rows_dropped_km_outlier']:,} rows dropped "
          f"(km_driven > {stats['km_cutoff_999']:,})")
    print(f"clean          : {stats['clean_rows']:,} rows x {stats['clean_cols']} cols")
    print(f"saved          : {CLEAN_CSV.relative_to(ROOT)} and {DB_PATH.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
