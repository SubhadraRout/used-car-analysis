# Rebuilding this dashboard in Power BI Desktop

The portfolio repo ships a self-contained HTML dashboard (`used_car_dashboard.html`)
because a `.pbix` cannot be authored from a scripted Linux/CI session. This file is
the complete recipe to rebuild the same two pages in Power BI Desktop — budget
about an hour.

Everything below uses `data/processed/cars_clean.csv` (6,919 rows, 18 columns),
produced by `python src/clean.py`.

---

## 1. Load the data

1. Power BI Desktop → **Home → Get data → Text/CSV** → `data/processed/cars_clean.csv`.
2. **Transform Data** and set these data types before loading:

| Column | Type | Notes |
|---|---|---|
| `name` | Text | listing title |
| `brand` | Text | extracted from `name`, 32 distinct values |
| `year` | Whole number | model year |
| `car_age` | Whole number | 2020 − `year` |
| `age_group` | Text | `0-3`, `4-6`, `7-10`, `10+` |
| `selling_price` | Whole number | INR |
| `price_lakh` | Decimal number | `selling_price / 100000` |
| `price_segment` | Text | `Budget`, `Mid`, `Premium`, `Luxury` |
| `km_driven` | Whole number | odometer |
| `km_per_year` | Whole number | derived |
| `fuel` | Text | `Diesel`, `Petrol`, `Cng`, `Lpg` |
| `seller_type` | Text | `Individual`, `Dealer`, `Trustmark Dealer` |
| `transmission` | Text | `Manual`, `Automatic` |
| `owner` | Text | `First Owner` … `Test Drive Car` |
| `mileage_kmpl` | Decimal number | km/l |
| `engine_cc` | Whole number | cc |
| `max_power_bhp` | Decimal number | bhp |
| `seats` | Whole number | 2–10 |

3. Rename the table to `cars`.
4. **Sort `age_group` and `price_segment` by a sort key**, not alphabetically:
   create a small "Sort order" column (`age_group` 1–4, `price_segment` 1–4) and use
   *Column tools → Sort by column*. Without this the age groups render as
   `0-3, 10+, 4-6, 7-10`.

---

## 2. Measures (exact DAX)

Create all measures on `cars`:

```dax
Total Listings = COUNTROWS(cars)
```

```dax
Avg Price (Lakh) = AVERAGE(cars[price_lakh])
```

```dax
Median Price (Lakh) = MEDIAN(cars[price_lakh])
```

```dax
Avg Car Age = AVERAGE(cars[car_age])
```

```dax
Avg KM Driven = AVERAGE(cars[km_driven])
```

```dax
Automatic Share % =
DIVIDE(
    CALCULATE(COUNTROWS(cars), cars[transmission] = "Automatic"),
    COUNTROWS(cars)
)
```

Optional measures used on page 2:

```dax
Luxury Share % =
DIVIDE(
    CALCULATE(COUNTROWS(cars), cars[price_segment] = "Luxury"),
    COUNTROWS(cars)
)
```

```dax
First Owner Share % =
DIVIDE(
    CALCULATE(COUNTROWS(cars), cars[owner] = "First Owner"),
    COUNTROWS(cars)
)
```

Format `Avg Price (Lakh)` and `Median Price (Lakh)` to 2 decimals,
`Avg Car Age` to 1 decimal, `Avg KM Driven` as whole number with thousands separator,
both share measures as percentage with 1 decimal.

---

## 3. Page 1 — Market overview

Page size: 16:9 (1280 × 720). Canvas background light grey, cards white.

**Slicers (top bar, both pages)**
- `brand` — dropdown slicer, "All" selected by default.
- `fuel` — dropdown slicer.
- Add *Format → Slicer settings → Show "Select all" option*.

**KPI cards (top row, 4 equal cards)**
| Card | Field |
|---|---|
| Total listings | `Total Listings` |
| Average price | `Avg Price (Lakh)` |
| Average car age | `Avg Car Age` |
| Automatic share | `Automatic Share %` |

**Visuals (2 × 2 grid below the cards)**

1. **Price distribution** — *Clustered column chart*.
   Axis: `price_lakh` grouped into bins. Power BI has no log axis, so create a
   calculated column instead:
   ```dax
   Price Bin =
   VAR p = cars[price_lakh]
   VAR lower = SWITCH(TRUE(),
       p < 0.5, "0.2-0.5", p < 1, "0.5-1", p < 1.5, "1-1.5", p < 2, "1.5-2",
       p < 3, "2-3", p < 4, "3-4", p < 5, "4-5", p < 7, "5-7", p < 10, "7-10",
       p < 15, "10-15", p < 20, "15-20", p < 30, "20-30", p < 50, "30-50",
       "50+")
   RETURN lower
   ```
   Axis: `Price Bin` (sort by a numeric sort key). Values: `Total Listings`.
   Add a reference line at the median with *Analytics → Constant line*.

2. **Price spread by fuel type** — *Box and whisker plot* (built-in visual) with
   Category `fuel`, Values `price_lakh`. If the visual is unavailable, use a
   *Clustered column chart* of `Avg Price (Lakh)` by `fuel` and note in the title
   that the HTML version shows the box distribution.

3. **Top 10 brands by listing volume** — *Clustered bar chart*.
   Axis: `brand`, filtered to *Top N = 10 by `Total Listings`*.
   Values: `Total Listings`. Tooltip: `Avg Price (Lakh)`.

4. **Transmission mix** — *Donut chart*. Legend `transmission`,
   Values `Total Listings`, detail labels on.

---

## 4. Page 2 — Depreciation and drivers

Duplicate page 1 (right-click the page tab → *Duplicate page*) and keep the
slicers; replace the KPI cards with:

| Card | Field |
|---|---|
| Median price | `Median Price (Lakh)` |
| Average km driven | `Avg KM Driven` |
| Luxury share | `Luxury Share %` |
| First-owner share | `First Owner Share %` |

**Visuals**

1. **Depreciation curve** — *Line and clustered column chart*.
   Shared axis: `car_age` (filter `car_age` ≤ 20).
   Column values: `Total Listings` (secondary axis).
   Line values: `Avg Price (Lakh)`.
   This is the single most important chart in the report: it shows the steep
   first-years drop.

2. **Listings and average price by age group** — *Clustered column chart*.
   Axis `age_group` (sorted correctly), Values `Avg Price (Lakh)`, Tooltip
   `Total Listings`.

3. **Price segment mix** — *Donut chart*. Legend `price_segment`,
   Values `Total Listings`.

4. **Correlation view** — Power BI has no native correlation matrix. Two options:
   - *Matrix* visual: rows `brand`, values `Avg Price (Lakh)`, `Avg Car Age`,
     `Avg KM Driven` with conditional formatting (background colour scale).
   - *Scatter chart*: X = `max_power_bhp`, Y = `price_lakh`, Details `brand`,
     with a trend line. Good for showing the r = 0.69 relationship.
   Label it clearly as *"correlation shown for max power vs price"*.

5. **Text box — "What drives price"** with the numbers from the model:
   `car_age` 0.51 and `max_power_bhp` 0.34 of random-forest importance.

---

## 5. Polish checklist

- Theme: *View → Themes →* a blue corporate theme; match the HTML
  (`#1f4e79` navy, `#2e75b6` blue, `#c55a11` orange accent).
- Every visual gets a one-line title in plain business language, not a field name.
- Turn off axis titles where the axis is self-explanatory; keep units in the title
  ("lakh INR").
- Add a footer text box: source dataset, cleaning date, row count 6,919.
- *File → Export → PDF* if you want a static copy; the repo already ships
  `images/dashboard_page1.png` and `images/dashboard_page2.png` at 1600 × 900.
