"""Stage 2 - exploratory analysis: the five portfolio charts plus the numbers
that feed the README and the dashboard.

Run directly:  python src/eda.py
Produces:      images/01_price_distribution.png ... images/05_correlation.png
"""

from __future__ import annotations

import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")

import matplotlib.ticker  # noqa: E402

import matplotlib.pyplot as plt
import pandas as pd
import seaborn as sns

from clean import CLEAN_CSV, PROCESSED_DIR

ROOT = Path(__file__).resolve().parents[1]
IMAGES = ROOT / "images"
SUMMARY_JSON = PROCESSED_DIR / "eda_summary.json"

PALETTE = ["#1f4e79", "#2e75b6", "#5b9bd5", "#9dc3e6", "#c9d9ea"]
ACCENT = "#c55a11"

plt.rcParams.update(
    {
        "figure.dpi": 150,
        "savefig.dpi": 150,
        "font.size": 10,
        "axes.titlesize": 13,
        "axes.titleweight": "bold",
        "axes.labelsize": 10,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "figure.facecolor": "white",
        "axes.grid": True,
        "grid.alpha": 0.25,
        "grid.linestyle": "--",
    }
)


def load_clean() -> pd.DataFrame:
    if not CLEAN_CSV.exists():
        raise FileNotFoundError("Run src/clean.py first - cars_clean.csv is missing.")
    return pd.read_csv(CLEAN_CSV)


def chart_price_distribution(df: pd.DataFrame) -> None:
    fig, ax = plt.subplots(figsize=(9, 5.5))
    prices = df["price_lakh"]
    bins = [0.2, 0.5, 0.75, 1, 1.5, 2, 3, 4, 5, 7, 10, 15, 20, 30, 50, 100]
    sns.histplot(prices, bins=bins, ax=ax, color=PALETTE[1], edgecolor="white")
    ax.set_xscale("log")
    ax.set_xticks([0.5, 1, 2, 3, 5, 10, 20, 50, 100])
    ax.set_xticklabels(["0.5", "1", "2", "3", "5", "10", "20", "50", "100"])
    ax.axvline(prices.median(), color=ACCENT, linestyle="--", linewidth=1.6,
               label=f"Median {prices.median():.2f} lakh")
    ax.axvline(prices.mean(), color="#2f2f2f", linestyle=":", linewidth=1.6,
               label=f"Mean {prices.mean():.2f} lakh")
    ax.set_xlabel("Selling price (lakh INR, log scale)")
    ax.set_ylabel("Number of listings")
    ax.set_title(f"Used-car price distribution - {len(df):,} clean listings")
    ax.legend(frameon=False)
    fig.tight_layout()
    fig.savefig(IMAGES / "01_price_distribution.png")
    plt.close(fig)


def chart_depreciation(df: pd.DataFrame) -> None:
    by_age = (
        df.groupby("car_age")
        .agg(listings=("price_lakh", "size"), avg_price=("price_lakh", "mean"))
        .reset_index()
    )
    by_age = by_age[by_age["listings"] >= 10]
    fig, ax = plt.subplots(figsize=(9, 5.5))
    ax.plot(by_age["car_age"], by_age["avg_price"], marker="o", color=PALETTE[0],
            linewidth=2.2, markersize=5, label="Average price")
    ax.set_xlabel("Car age (years, dataset max year 2020 minus model year)")
    ax.set_ylabel("Average selling price (lakh INR)")
    ax.set_title("Depreciation curve - average price by car age")
    ax2 = ax.twinx()
    ax2.bar(by_age["car_age"], by_age["listings"], color=PALETTE[4], alpha=0.5,
            width=0.7, label="Listings")
    ax2.set_ylabel("Listings (bars)")
    ax2.grid(False)
    ax2.spines["top"].set_visible(False)
    lines = ax.get_lines() + ax2.patches[:1]
    ax.legend(lines, ["Average price", "Listings"], frameon=False, loc="upper right")
    fig.tight_layout()
    fig.savefig(IMAGES / "02_depreciation.png")
    plt.close(fig)


def chart_price_by_fuel(df: pd.DataFrame) -> None:
    order = df["fuel"].value_counts().index.tolist()
    fig, ax = plt.subplots(figsize=(9, 5.5))
    sns.boxplot(data=df, x="fuel", y="price_lakh", order=order, ax=ax,
                hue="fuel", palette="Blues", legend=False, width=0.55,
                fliersize=2)
    ax.set_yscale("log")
    ax.yaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _: f"{v:g}"))
    ax.set_xlabel("Fuel type")
    ax.set_ylabel("Selling price (lakh INR, log scale)")
    ax.set_title("Price spread by fuel type")
    for i, fuel in enumerate(order):
        n = int((df["fuel"] == fuel).sum())
        ax.annotate(f"n={n:,}", (i, 0.02), xycoords=("data", "axes fraction"),
                    ha="center", fontsize=9, color="#2f2f2f")
    fig.tight_layout()
    fig.savefig(IMAGES / "03_price_by_fuel.png")
    plt.close(fig)


def chart_top_brands(df: pd.DataFrame) -> pd.DataFrame:
    top = (
        df.groupby("brand")
        .agg(listings=("price_lakh", "size"), avg_price=("price_lakh", "mean"))
        .sort_values("listings", ascending=False)
        .head(10)
        .reset_index()
    )
    fig, ax = plt.subplots(figsize=(9, 5.5))
    plot_df = top.sort_values("listings")
    bars = ax.barh(plot_df["brand"], plot_df["listings"], color=PALETTE[2],
                   edgecolor="white")
    ax.set_xlabel("Number of listings")
    ax.set_ylabel("")
    ax.set_title("Top 10 brands by listing volume")
    for bar, avg in zip(bars, plot_df["avg_price"]):
        ax.text(bar.get_width() + 15, bar.get_y() + bar.get_height() / 2,
                f"{int(bar.get_width()):,}  (avg {avg:.2f} L)", va="center",
                fontsize=8.5)
    ax.set_xlim(0, plot_df["listings"].max() * 1.28)
    fig.tight_layout()
    fig.savefig(IMAGES / "04_top_brands.png")
    plt.close(fig)
    return top


def chart_correlation(df: pd.DataFrame) -> pd.DataFrame:
    cols = ["price_lakh", "car_age", "km_driven", "engine_cc", "max_power_bhp",
            "mileage_kmpl", "seats"]
    corr = df[cols].corr().round(2)
    fig, ax = plt.subplots(figsize=(8, 6.5))
    sns.heatmap(corr, annot=True, fmt=".2f", cmap="Blues", vmin=-1, vmax=1,
                square=True, linewidths=0.6, cbar_kws={"shrink": 0.8}, ax=ax)
    ax.set_title("Correlation matrix of numeric features")
    fig.tight_layout()
    fig.savefig(IMAGES / "05_correlation.png")
    plt.close(fig)
    return corr


def build_summary(df: pd.DataFrame, corr: pd.DataFrame, top_brands: pd.DataFrame) -> dict:
    by_age = df.groupby("age_group", observed=True)["price_lakh"].agg(["size", "mean"])
    fuel = df.groupby("fuel")["price_lakh"].agg(["size", "mean", "median"])
    summary = {
        "rows": int(len(df)),
        "avg_price_lakh": round(float(df["price_lakh"].mean()), 2),
        "median_price_lakh": round(float(df["price_lakh"].median()), 2),
        "max_price_lakh": round(float(df["price_lakh"].max()), 2),
        "avg_car_age": round(float(df["car_age"].mean()), 2),
        "avg_km_driven": int(round(df["km_driven"].mean())),
        "automatic_share": round(float((df["transmission"] == "Automatic").mean() * 100), 1),
        "diesel_share": round(float((df["fuel"] == "Diesel").mean() * 100), 1),
        "petrol_share": round(float((df["fuel"] == "Petrol").mean() * 100), 1),
        "brands": int(df["brand"].nunique()),
        "luxury_share": round(float((df["price_segment"] == "Luxury").mean() * 100), 2),
        "segment_counts": df["price_segment"].value_counts().to_dict(),
        "age_group": {k: {"listings": int(v["size"]), "avg_price": round(float(v["mean"]), 2)}
                      for k, v in by_age.iterrows()},
        "fuel": {k: {"listings": int(v["size"]), "avg_price": round(float(v["mean"]), 2),
                     "median_price": round(float(v["median"]), 2)}
                 for k, v in fuel.iterrows()},
        "top_brands": {r["brand"]: {"listings": int(r["listings"]),
                                    "avg_price": round(float(r["avg_price"]), 2)}
                       for _, r in top_brands.iterrows()},
        "corr_price": {k: float(v) for k, v in corr["price_lakh"].drop("price_lakh").items()},
        "automatic_avg_price": round(float(df.loc[df["transmission"] == "Automatic", "price_lakh"].mean()), 2),
        "manual_avg_price": round(float(df.loc[df["transmission"] == "Manual", "price_lakh"].mean()), 2),
        "first_owner_share": round(float((df["owner"] == "First Owner").mean() * 100), 1),
    }
    return summary


def main() -> dict:
    IMAGES.mkdir(parents=True, exist_ok=True)
    df = load_clean()
    chart_price_distribution(df)
    chart_depreciation(df)
    chart_price_by_fuel(df)
    top_brands = chart_top_brands(df)
    corr = chart_correlation(df)
    summary = build_summary(df, corr, top_brands)
    SUMMARY_JSON.write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(json.dumps({k: v for k, v in summary.items()
                      if k in ("rows", "avg_price_lakh", "median_price_lakh",
                               "avg_car_age", "automatic_share", "luxury_share")},
                     indent=2))
    print(f"charts written to {IMAGES.relative_to(ROOT)}")
    return summary


if __name__ == "__main__":
    main()
