"""Stage 3 - price model: LinearRegression vs RandomForestRegressor on
log1p(selling_price), evaluated in lakh INR.

Run directly:  python src/model.py
Produces:      data/processed/model_results.json
"""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestRegressor
from sklearn.linear_model import LinearRegression
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder

from clean import CLEAN_CSV, PROCESSED_DIR

ROOT = Path(__file__).resolve().parents[1]
RESULTS_JSON = PROCESSED_DIR / "model_results.json"

NUMERIC = ["car_age", "km_driven", "mileage_kmpl", "engine_cc", "max_power_bhp", "seats"]
CATEGORICAL = ["brand", "fuel", "seller_type", "transmission", "owner"]
RANDOM_STATE = 42


def load_clean() -> pd.DataFrame:
    if not CLEAN_CSV.exists():
        raise FileNotFoundError("Run src/clean.py first - cars_clean.csv is missing.")
    return pd.read_csv(CLEAN_CSV)


def build_preprocessor() -> ColumnTransformer:
    return ColumnTransformer(
        transformers=[
            ("cat", OneHotEncoder(handle_unknown="ignore"), CATEGORICAL),
            ("num", "passthrough", NUMERIC),
        ]
    )


def _metrics(model, X_test, y_test_log, y_test_price) -> dict:
    pred_log = model.predict(X_test)
    pred_price = np.expm1(pred_log)
    return {
        "r2_log": round(float(r2_score(y_test_log, pred_log)), 4),
        "r2_price": round(float(r2_score(y_test_price, pred_price)), 4),
        "mae_lakh": round(float(mean_absolute_error(y_test_price, pred_price) / 100_000), 3),
        "rmse_lakh": round(float(mean_squared_error(y_test_price, pred_price) ** 0.5 / 100_000), 3),
        "mape_pct": round(float(np.mean(np.abs((y_test_price - pred_price) / y_test_price)) * 100), 2),
    }


def feature_importances(rf_model: Pipeline) -> tuple[list[dict], list[dict]]:
    pre = rf_model.named_steps["pre"]
    names = pre.get_feature_names_out()
    importances = rf_model.named_steps["model"].feature_importances_
    individual = sorted(
        [{"feature": str(n).split("__", 1)[1], "importance": round(float(i), 4)}
         for n, i in zip(names, importances)],
        key=lambda d: d["importance"], reverse=True,
    )
    grouped: dict[str, float] = {}
    for name, imp in zip(names, importances):
        if name.startswith("cat__"):
            base = str(name)[5:].split("_")[0]
            if base not in CATEGORICAL:
                base = next((c for c in CATEGORICAL if str(name)[5:].startswith(c)), "other")
        else:
            base = str(name)[5:]
        grouped[base] = grouped.get(base, 0.0) + float(imp)
    grouped_list = sorted(
        [{"feature": k, "importance": round(v, 4)} for k, v in grouped.items()],
        key=lambda d: d["importance"], reverse=True,
    )
    return individual[:10], grouped_list


def main() -> dict:
    df = load_clean()
    X = df[NUMERIC + CATEGORICAL]
    y_price = df["selling_price"].astype(float)
    y_log = np.log1p(y_price)

    X_train, X_test, y_train, y_test = train_test_split(
        X, y_price, test_size=0.2, random_state=RANDOM_STATE
    )
    y_train_log, y_test_log = np.log1p(y_train), np.log1p(y_test)

    models = {
        "Linear Regression": LinearRegression(),
        "Random Forest": RandomForestRegressor(
            n_estimators=300, min_samples_leaf=2, random_state=RANDOM_STATE, n_jobs=-1
        ),
    }
    results: dict = {
        "train_rows": int(len(X_train)),
        "test_rows": int(len(X_test)),
        "random_state": RANDOM_STATE,
        "target": "np.log1p(selling_price)",
        "numeric_features": NUMERIC,
        "categorical_features": CATEGORICAL,
        "models": {},
    }
    fitted: dict[str, Pipeline] = {}
    for label, estimator in models.items():
        pipe = Pipeline([("pre", build_preprocessor()), ("model", estimator)])
        pipe.fit(X_train, y_train_log)
        fitted[label] = pipe
        results["models"][label] = _metrics(pipe, X_test, y_test_log, y_test)

    individual, grouped = feature_importances(fitted["Random Forest"])
    results["rf_top_features"] = individual[:5]
    results["rf_top_features_grouped"] = grouped[:5]

    RESULTS_JSON.write_text(json.dumps(results, indent=2), encoding="utf-8")

    print(f"train/test rows      : {results['train_rows']:,} / {results['test_rows']:,}")
    for label, m in results["models"].items():
        print(f"{label:<20}: R2(log)={m['r2_log']:.4f}  R2(price)={m['r2_price']:.4f}  "
              f"MAE={m['mae_lakh']:.2f} lakh  RMSE={m['rmse_lakh']:.2f} lakh  "
              f"MAPE={m['mape_pct']:.1f}%")
    print("\nTop 5 RF features (individual encoded columns):")
    for row in individual[:5]:
        print(f"  {row['feature']:<32} {row['importance']:.4f}")
    print("\nTop 5 RF features (grouped by original field):")
    for row in grouped[:5]:
        print(f"  {row['feature']:<32} {row['importance']:.4f}")
    return results


if __name__ == "__main__":
    main()
