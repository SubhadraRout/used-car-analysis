# Used Car Market Analysis — India (CarDekho)

An end-to-end analysis of 8,128 used-car listings from the Indian market: cleaning,
SQL analysis, exploratory charts, a price-prediction model, and an interactive
dashboard. Every number in this README, in `sql/results.md` and in the notebooks was
produced by running the code in this repository.

**Data snapshot:** CarDekho listings with model years 1983–2020.
**Clean sample:** 6,919 listings, 32 brands.

---

## 1. Business problem

A used-car marketplace has three pricing problems: sellers do not know what to ask,
buyers do not know what is fair, and the platform cannot rank listings by value.
This project quantifies what actually moves a used-car price in India and turns that
into a reproducible analysis a pricing or category team can use.

### The seven questions

| # | Question | Answered in |
|---|---|---|
| Q1 | What does the market look like in aggregate — size, price, age, transmission mix? | `sql` Q1, dashboard page 1 |
| Q2 | Which brands carry the highest average prices? | `sql` Q2 |
| Q3 | How concentrated is inventory among a few brands? | `sql` Q3 |
| Q4 | How fast does value fall with car age, and what is left after 7–9 years? | `sql` Q4 and Q8 |
| Q5 | Do fuel type and transmission change the price profile? | `sql` Q5 |
| Q6 | Does ownership history matter? | `sql` Q6 |
| Q7 | Who sells — dealers or individuals — and does the listing profile differ? | `sql` Q7 |

Q8 (value retention CTE) and Q9 (top-3 brands per fuel type) are follow-ups on Q4
and Q2/Q3.

---

## 2. Dataset

**Source:** CarDekho "Car details v3" — Kaggle `nehalbirla/vehicle-dataset-from-cardekho`,
downloaded with `curl` from the public mirror
`https://github.com/Rishabh-Gup12/Car-price-Prediction/raw/refs/heads/main/Car%20details%20v3.csv`.

| Stage | Rows | Columns |
|---|---|---|
| Raw CSV (`data/raw/Car details v3.csv`) | **8,128** | **13** |
| After cleaning (`data/processed/cars_clean.csv`) | **6,919** | **18** |

Raw columns: `name`, `year`, `selling_price`, `km_driven`, `fuel`, `seller_type`,
`transmission`, `owner`, `mileage`, `engine`, `max_power`, `torque`, `seats`.

Clean columns add `brand`, `car_age`, `price_lakh`, `km_per_year`, `age_group`,
`price_segment` and replace the three text-numeric fields with `mileage_kmpl`,
`engine_cc`, `max_power_bhp` (`torque` is dropped).

---

## 3. Tools

| Tool | Version | Used for |
|---|---|---|
| Python | 3.14.7 | whole pipeline |
| pandas | 3.1.2 | cleaning, feature engineering, aggregation |
| NumPy | 2.5.5 | log target, metrics |
| Matplotlib | 3.11.2 | the five EDA charts and the two dashboard page renders |
| Seaborn | 0.13.2 | histogram, boxplot, heatmap styling |
| scikit-learn | 1.9.1 | LinearRegression, RandomForestRegressor, OneHotEncoder, train/test split |
| Plotly | 7.2.0 | the interactive offline dashboard |
| SQLite (`sqlite3`) | stdlib | `data/processed/cars.db`, the analysis queries |
| Jupyter / nbconvert | 1.1.1 / 7.17.2 | the three executed notebooks |
| Power BI Desktop | — | rebuild guide only (see `dashboard/powerbi_build_guide.md`) |

---

## 4. Repository structure

```
used-car-analysis/
├── data/
│   ├── raw/Car details v3.csv          # 8,128 rows, untouched download
│   └── processed/
│       ├── cars_clean.csv              # 6,919 rows, 18 columns
│       ├── cars.db                     # SQLite, table "cars"
│       ├── clean_stats.json            # every cleaning count used in this README
│       ├── eda_summary.json            # aggregates used by the dashboard
│       └── model_results.json          # metrics and feature importances
├── notebooks/
│   ├── 01_cleaning.ipynb               # executed, outputs saved
│   ├── 02_eda.ipynb                    # executed, charts shown inline
│   └── 03_price_model.ipynb            # executed, metrics and importances shown
├── src/
│   ├── clean.py                        # raw → clean CSV + SQLite
│   ├── eda.py                          # the five charts
│   ├── model.py                        # LinearRegression vs RandomForest
│   ├── dashboard.py                    # HTML dashboard + 1600x900 page renders
│   └── run_pipeline.py                 # runs everything, writes sql/results.md
├── sql/
│   ├── 02_analysis_queries.sql         # Q1–Q9
│   └── results.md                      # real output of every query + meaning
├── dashboard/
│   ├── used_car_dashboard.html         # self-contained, works offline
│   └── powerbi_build_guide.md          # field list, DAX measures, page layouts
├── images/
│   ├── 01_price_distribution.png
│   ├── 02_depreciation.png
│   ├── 03_price_by_fuel.png
│   ├── 04_top_brands.png
│   ├── 05_correlation.png
│   ├── dashboard_page1.png             # 1600x900
│   └── dashboard_page2.png             # 1600x900
├── requirements.txt
├── .gitignore
└── README.md
```

---

## 5. Methodology

Everything below is produced by `python src/run_pipeline.py` and recorded in
`data/processed/clean_stats.json`.

**Cleaning (`src/clean.py`)**
1. **1,202 exact duplicate rows removed** — 8,128 → 6,926. The Kaggle file repeats
   identical listings, which would otherwise overweight popular models.
2. `mileage`, `engine`, `max_power` parsed from text (`"23.4 kmpl"`, `"1248 CC"`,
   `"103.52 bhp"`) into `mileage_kmpl`, `engine_cc`, `max_power_bhp`.
3. `torque` dropped — free text such as `"190Nm@ 2000rpm"` with no consistent shape.
4. **830 missing cells imputed**: 208 `seats` (filled with the mode, 5), 208
   `mileage_kmpl` (median 19.44 km/l), 208 `engine_cc` (median 1,248 cc),
   206 `max_power_bhp` (median 81.83 bhp).
5. `brand` extracted from the listing name; 32 brands; "Land" expanded to
   "Land Rover".
6. **7 rows dropped** above the 0.999 quantile of `km_driven` (cut-off 427,049 km) —
   6,926 → **6,919 rows**.
7. `fuel`, `seller_type`, `transmission`, `owner` title-cased for consistent grouping.
8. Luxury cars kept (109 listings at 20 lakh or above, 1.58% of the sample).

**Feature engineering**
- `car_age` = 2020 (dataset max year) − `year`
- `price_lakh` = `selling_price` / 100,000
- `km_per_year` = `km_driven` / `car_age` (age clipped at 1 to avoid division by zero)
- `age_group`: 0–3, 4–6, 7–10, 10+ years
- `price_segment`: Budget < 3 lakh, Mid 3–8 lakh, Premium 8–20 lakh, Luxury 20 lakh+

**SQL (`sql/02_analysis_queries.sql`)** — nine queries over the `cars` table,
covering aggregation, `HAVING`, a window function for market share, a CTE for value
retention and `ROW_NUMBER()` for the top-3 brands per fuel type.

**Model (`src/model.py`)** — target `np.log1p(selling_price)`, OneHotEncoder for
`brand`, `fuel`, `seller_type`, `transmission`, `owner`, numeric features
`car_age`, `km_driven`, `mileage_kmpl`, `engine_cc`, `max_power_bhp`, `seats`;
80/20 split, `random_state=42`, 5,535 train / 1,384 test rows.

---

## 6. Key insights

1. **Value collapses in the first decade.** Cars aged 0–3 years average
   **8.24 lakh**; cars 10+ years average **1.73 lakh** — an **79% fall**. Cars aged
   7–9 years keep only **45.3%** of the 0–3 year average price (`sql` Q8).
   *Implication:* age is the single strongest pricing lever a used-car platform can
   show a buyer.
2. **Specification beats badge.** `max_power_bhp` correlates with price at
   **r = 0.69** and `engine_cc` at **r = 0.45**, both stronger than the negative age
   effect (r = −0.43). In the random forest, `car_age` (0.51) and `max_power_bhp`
   (0.34) account for **85%** of total importance.
   *Implication:* a pricing engine should ingest engine and power specs, not just
   brand and year.
3. **Diesel is the market's backbone.** 3,751 listings (**54.2%** of the sample)
   are diesel and average **6.40 lakh** against **3.76 lakh** for petrol — a **70%**
   premium. Petrol is 44.4% of listings.
   *Implication:* fuel mix explains a large part of any brand's price gap.
4. **Automatic cars are rare but expensive.** Only **8.4%** of listings are
   automatic, yet they average **13.10 lakh** versus **4.44 lakh** manual, roughly
   **2.9×**. Dealer stock is **25.3%** automatic; individual sellers **6.5%**.
   *Implication:* "automatic" is a proxy for premium trim and a usable segmentation
   field for inventory planning.
5. **Two brands are half the market.** Maruti is **31.26%** of listings (2,163) and
   Hyundai **18.30%** (1,266); the top three brands together are **59.98%**.
   *Implication:* marketplace liquidity and comparable-pricing features should be
   tuned to Maruti and Hyundai inventory first.
6. **Dealers list fewer, newer, pricier cars.** Dealers account for **681 listings
   (9.8%)** at an average of **9.27 lakh** and **4.8 years** old; individuals are
   **6,211 listings (89.8%)** at **4.72 lakh** and **6.8 years** old.
   *Implication:* dealer listings need separate benchmark prices — pricing them with
   an individual-seller model would undervalue them by roughly half.
7. **Prices are right-skewed, so the mean misleads.** Median **4.00 lakh** against a
   mean of **5.17 lakh** (~29% higher); the top price in the sample is 100 lakh.
   *Implication:* dashboards and buyer guidance should lead with the median and
   report the mean as a secondary figure.

---

## 7. Sample SQL query

Market share uses a window function so the total is computed in the same pass as
the per-brand counts (`sql/02_analysis_queries.sql`, Q3). Real output is in
`sql/results.md`.

```sql
SELECT brand,
       COUNT(*)                                                       AS listings,
       ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 2)             AS market_share_pct,
       ROUND(AVG(selling_price) / 100000.0, 2)                        AS avg_price_lakh
FROM cars
GROUP BY brand
ORDER BY listings DESC
LIMIT 10;
```

| brand | listings | market_share_pct | avg_price_lakh |
|---|---|---|---|
| Maruti | 2,163 | 31.26 | 3.88 |
| Hyundai | 1,266 | 18.30 | 4.51 |
| Mahindra | 721 | 10.42 | 6.17 |
| Tata | 647 | 9.35 | 3.44 |
| Honda | 362 | 5.23 | 5.74 |
| Ford | 361 | 5.22 | 5.04 |
| Toyota | 355 | 5.13 | 8.91 |
| Chevrolet | 216 | 3.12 | 2.68 |
| Renault | 206 | 2.98 | 4.50 |
| Volkswagen | 174 | 2.51 | 4.90 |

---

## 8. Model results

Both models predict `log1p(selling_price)`; metrics are computed after converting
back to rupees and reported in **lakh INR** on the 20% hold-out set (1,384 listings).

| Model | R² (price scale) | R² (log scale) | MAE (lakh) | RMSE (lakh) | MAPE |
|---|---|---|---|---|---|
| Linear Regression | 0.790 | 0.875 | **1.07** | 2.42 | 21.8% |
| Random Forest (300 trees, `min_samples_leaf=2`) | **0.921** | **0.917** | **0.76** | 1.48 | 16.7% |

The random forest lowers mean absolute error from 1.07 to **0.76 lakh** — a 29%
reduction — and is the model to reuse. The linear model stays in the notebook as
the interpretable baseline.

**Top 5 random-forest feature importances**

| Rank | Feature | Importance |
|---|---|---|
| 1 | `car_age` | 0.509 |
| 2 | `max_power_bhp` | 0.340 |
| 3 | `engine_cc` | 0.048 |
| 4 | `km_driven` | 0.024 |
| 5 | `mileage_kmpl` | 0.022 |

Brand dummies sum to 0.033 as a group, which places *brand as a whole* fourth if
the one-hot columns are re-aggregated — still well behind age and power.

---

## 9. Dashboard

The interactive dashboard is `dashboard/used_car_dashboard.html`: one self-contained
file (Plotly inlined, data embedded, **no internet needed**), two tabs, KPI cards and
brand/fuel filters that recompute every chart live.

**Page 1 — Market overview**

![Dashboard page 1](images/dashboard_page1.png)

**Page 2 — Depreciation and drivers**

![Dashboard page 2](images/dashboard_page2.png)

A `.pbix` cannot be generated from this environment, so `dashboard/powerbi_build_guide.md`
documents the field list, the exact DAX measures (`Total Listings`,
`Avg Price (Lakh)`, `Median Price (Lakh)`, `Avg Car Age`, `Avg KM Driven`,
`Automatic Share %`) and the page-by-page layout for a one-hour rebuild in Power BI
Desktop.

---

## 10. How to run

```bash
cd used-car-analysis

python -m venv .venv
# Windows
.venv\Scripts\activate
# macOS / Linux
source .venv/bin/activate

pip install -r requirements.txt
```

The raw CSV is committed, so the download is optional. To re-fetch it:

```bash
curl -fsSL -o "data/raw/Car details v3.csv" \
  "https://github.com/Rishabh-Gup12/Car-price-Prediction/raw/refs/heads/main/Car%20details%20v3.csv"
```

Run the whole pipeline (cleaning → SQL report → charts → model → dashboard):

```bash
python src/run_pipeline.py
```

Or run the stages one at a time:

```bash
python src/clean.py       # data/processed/cars_clean.csv + cars.db
python src/eda.py         # images/01..05
python src/model.py       # data/processed/model_results.json
python src/dashboard.py   # dashboard/used_car_dashboard.html + page PNGs
```

Open the notebooks in the same order (01 → 02 → 03):

```bash
jupyter notebook notebooks/
```

**View the dashboard** — no server required, just open the file:

```bash
start dashboard/used_car_dashboard.html        # Windows
open dashboard/used_car_dashboard.html         # macOS
xdg-open dashboard/used_car_dashboard.html     # Linux
```

If your browser blocks local file scripts, serve the folder instead and visit
`http://localhost:8000/dashboard/used_car_dashboard.html`:

```bash
python -m http.server 8000
```

---

## 11. Limitations

- **Historical snapshot.** The newest model year in the data is 2020 and listing
  prices are from around that period. Today's used-car prices are different; the
  percentages are still directionally useful, the absolute lakh figures are not
  current quotes.
- **India only.** All listings are from the Indian market. Brand mixes, diesel
  share and the automatic premium do not transfer to other markets.
- **No condition, accident or location data.** The dataset has no service history,
  accident record, city or state. Two cars with identical specs, age and kilometres
  can differ by lakhs in reality, and this model cannot see that.
- **Value retention is cross-sectional, not tracked.** Q8 compares *different cars*
  of different ages in one snapshot, not the same car over time. It is a market
  average, not observed depreciation of an individual vehicle, and it is confounded
  by model mix (older inventory skews towards cheaper models).
- **CNG/LPG mileage units.** `mileage_kmpl` is km per litre for petrol/diesel but is
  commonly reported as km per kg for CNG/LPG, so those 94 rows are not directly
  comparable. The column is used as a model feature and in the correlation chart
  only, never as the basis of a fuel comparison.
- **Odometer trust.** `km_driven` is self-reported by the seller and is often rolled
  back in the Indian used-car market.
- **Imputation.** 830 cells were filled with medians or the mode. The missing values
  are probably not random (listings with sparse spec sheets tend to be older,
  cheaper cars), so the model is slightly optimistic on those rows.

---

## 12. Author

**Subhadra Rout**
B.Tech, Computer Science and Engineering — Silicon University, Bhubaneswar

- Email: tosubhadra24@gmail.com
- LinkedIn: https://www.linkedin.com/in/subhadra-r-24m2006/
- GitHub: https://github.com/SubhadraRout
- LeetCode: https://leetcode.com/u/Subhadra24/

Dataset: CarDekho "Car details v3" (Kaggle: `nehalbirla/vehicle-dataset-from-cardekho`).
