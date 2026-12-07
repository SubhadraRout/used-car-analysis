"""Run the whole project without Jupyter, and regenerate sql/results.md.

    python src/run_pipeline.py

Steps: clean -> SQL analysis -> EDA charts -> model -> dashboard.
"""

from __future__ import annotations

import re
import sqlite3
from pathlib import Path

import pandas as pd

import clean
import dashboard
import eda
import model

ROOT = Path(__file__).resolve().parents[1]
QUERIES_SQL = ROOT / "sql" / "02_analysis_queries.sql"
RESULTS_MD = ROOT / "sql" / "results.md"
DB_PATH = ROOT / "data" / "processed" / "cars.db"

BUSINESS_MEANING = {
    "Q1": "The marketplace is a mainstream, mid-priced, diesel-heavy used-car market rather than a premium one, "
          "so listings and pricing analysis should be read as mass-market behaviour.",
    "Q2": "Brand price averages separate premium from volume brands, which is what makes brand a useful pricing feature "
          "for both a seller setting a list price and a buyer checking whether an asking price is normal.",
    "Q3": "A handful of volume brands account for most of the inventory, so any brand-level conclusion is really a statement "
          "about these brands and not about the long tail of low-volume names.",
    "Q4": "Average price falls steeply with every additional year of age, which is the core depreciation signal that makes "
          "car age the strongest single pricing input.",
    "Q5": "Diesel dominates volume and commands a clear price premium over petrol, so fuel type has to be in any price model "
          "and any buyer comparison.",
    "Q6": "Most inventory is first-owner stock, and later ownership changes come with older, cheaper cars, so owner history "
          "mostly acts as a proxy for age and condition in negotiation.",
    "Q7": "Dealers carry a small share of listings while individual sellers dominate volume, which means most listings are "
          "one-off sales where the ask price is set by the owner rather than by a professional pricing process.",
    "Q8": "Young cars keep a large share of a three-year-old car's value while cars past seven years retain far less, so the "
          "first few years are where most of the owner's money is lost.",
    "Q9": "The leading brand inside each fuel type is different, so a brand recommendation has to be made per fuel segment "
          "instead of across the whole market.",
}


def split_queries(sql_text: str) -> list[dict]:
    queries: list[dict] = []
    current: dict | None = None
    for line in sql_text.splitlines():
        match = re.match(r"^--\s*(Q\d):\s*(.+?)\s*$", line)
        if match:
            if current:
                queries.append(current)
            current = {"id": match.group(1), "title": match.group(2), "lines": []}
        elif current is not None:
            current["lines"].append(line)
    if current:
        queries.append(current)
    for query in queries:
        body = "\n".join(query["lines"]).strip().rstrip(";").strip()
        query["sql"] = body
    return queries


def _fmt(value) -> str:
    if value is None:
        return ""
    if isinstance(value, float):
        if value == int(value) and abs(value) < 1e9:
            return f"{int(value):,}" if abs(value) >= 1000 else str(int(value))
        return f"{value:,.2f}"
    if isinstance(value, int):
        return f"{value:,}"
    return str(value)


def _table_markdown(df: pd.DataFrame) -> str:
    headers = list(df.columns)
    lines = ["| " + " | ".join(headers) + " |",
             "|" + "|".join(["---"] * len(headers)) + "|"]
    for row in df.itertuples(index=False):
        lines.append("| " + " | ".join(_fmt(v) for v in row) + " |")
    return "\n".join(lines)


def sql_report(stats: dict) -> None:
    if not DB_PATH.exists():
        raise FileNotFoundError("data/processed/cars.db is missing - run src/clean.py first.")
    queries = split_queries(QUERIES_SQL.read_text(encoding="utf-8"))
    blocks = [
        "# SQL analysis results",
        "",
        "Every table below is the real output of `sql/02_analysis_queries.sql` executed against "
        f"`data/processed/cars.db` (table `cars`, {stats['clean_rows']:,} rows). "
        "Regenerate with `python src/run_pipeline.py`.",
        "",
    ]
    with sqlite3.connect(DB_PATH) as conn:
        for query in queries:
            df = pd.read_sql_query(query["sql"], conn)
            blocks.append(f"## {query['id']} — {query['title']}")
            blocks.append("")
            blocks.append("```sql")
            blocks.append(query["sql"].strip())
            blocks.append("```")
            blocks.append("")
            blocks.append(_table_markdown(df))
            blocks.append("")
            blocks.append(f"**Business meaning:** {BUSINESS_MEANING[query['id']]}")
            blocks.append("")
    RESULTS_MD.write_text("\n".join(blocks), encoding="utf-8")
    print(f"sql report     : {RESULTS_MD.relative_to(ROOT)} ({len(queries)} queries)")


def main() -> None:
    df, stats = clean.clean()
    clean.save(df, stats)
    print(f"clean          : {stats['raw_rows']:,} -> {stats['clean_rows']:,} rows")
    sql_report(stats)
    eda.main()
    model.main()
    dashboard.main()


if __name__ == "__main__":
    main()
