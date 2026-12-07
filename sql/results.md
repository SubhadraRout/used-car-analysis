# SQL analysis results

Every table below is the real output of `sql/02_analysis_queries.sql` executed against `data/processed/cars.db` (table `cars`, 6,919 rows). Regenerate with `python src/run_pipeline.py`.

## Q1 — Market overview

```sql
SELECT COUNT(*)                                                       AS total_listings,
       ROUND(AVG(selling_price) / 100000.0, 2)                        AS avg_price_lakh,
       ROUND(MIN(selling_price) / 100000.0, 2)                        AS min_price_lakh,
       ROUND(MAX(selling_price) / 100000.0, 2)                        AS max_price_lakh,
       ROUND(AVG(car_age), 1)                                         AS avg_car_age,
       ROUND(AVG(km_driven), 0)                                       AS avg_km_driven,
       ROUND(100.0 * SUM(CASE WHEN transmission = 'Automatic' THEN 1 ELSE 0 END)
             / COUNT(*), 1)                                           AS automatic_share_pct
FROM cars
```

| total_listings | avg_price_lakh | min_price_lakh | max_price_lakh | avg_car_age | avg_km_driven | automatic_share_pct |
|---|---|---|---|---|---|---|
| 6,919 | 5.17 | 0.30 | 100 | 6.60 | 73,152 | 8.40 |

**Business meaning:** The marketplace is a mainstream, mid-priced, diesel-heavy used-car market rather than a premium one, so listings and pricing analysis should be read as mass-market behaviour.

## Q2 — Average price by brand (only brands with a usable sample, >= 30 listings)

```sql
SELECT brand,
       COUNT(*)                                                       AS listings,
       ROUND(AVG(selling_price) / 100000.0, 2)                        AS avg_price_lakh,
       ROUND(MIN(selling_price) / 100000.0, 2)                        AS min_price_lakh,
       ROUND(MAX(selling_price) / 100000.0, 2)                        AS max_price_lakh
FROM cars
GROUP BY brand
HAVING COUNT(*) >= 30
ORDER BY avg_price_lakh DESC
```

| brand | listings | avg_price_lakh | min_price_lakh | max_price_lakh |
|---|---|---|---|---|
| BMW | 47 | 27.71 | 4.80 | 72 |
| Audi | 33 | 24.22 | 7.30 | 65.23 |
| Mercedes-Benz | 46 | 22.53 | 4 | 60 |
| Toyota | 355 | 8.91 | 1 | 35 |
| Mahindra | 721 | 6.17 | 1.20 | 18 |
| Skoda | 70 | 5.91 | 1 | 32.51 |
| Honda | 362 | 5.74 | 0.50 | 21.25 |
| Ford | 361 | 5.04 | 0.55 | 32.50 |
| Volkswagen | 174 | 4.90 | 2.10 | 21.50 |
| Nissan | 73 | 4.57 | 1.10 | 12 |
| Hyundai | 1,266 | 4.51 | 0.30 | 19.50 |
| Renault | 206 | 4.50 | 2 | 12.65 |
| Maruti | 2,163 | 3.88 | 0.30 | 12 |
| Tata | 647 | 3.44 | 0.40 | 17 |
| Datsun | 57 | 3.16 | 1.50 | 5.90 |
| Fiat | 44 | 2.95 | 0.70 | 7 |
| Chevrolet | 216 | 2.68 | 0.45 | 12.95 |

**Business meaning:** Brand price averages separate premium from volume brands, which is what makes brand a useful pricing feature for both a seller setting a list price and a buyer checking whether an asking price is normal.

## Q3 — Top-10 brands and their share of the whole market (window function)

```sql
SELECT brand,
       COUNT(*)                                                       AS listings,
       ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 2)             AS market_share_pct,
       ROUND(AVG(selling_price) / 100000.0, 2)                        AS avg_price_lakh
FROM cars
GROUP BY brand
ORDER BY listings DESC
LIMIT 10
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

**Business meaning:** A handful of volume brands account for most of the inventory, so any brand-level conclusion is really a statement about these brands and not about the long tail of low-volume names.

## Q4 — Depreciation by car age

```sql
SELECT car_age,
       COUNT(*)                                                       AS listings,
       ROUND(AVG(selling_price) / 100000.0, 2)                        AS avg_price_lakh,
       ROUND(AVG(km_driven), 0)                                       AS avg_km_driven
FROM cars
WHERE car_age <= 20
GROUP BY car_age
HAVING COUNT(*) >= 10
ORDER BY car_age
```

| car_age | listings | avg_price_lakh | avg_km_driven |
|---|---|---|---|
| 0 | 63 | 8.88 | 20,641 |
| 1 | 347 | 9.50 | 19,076 |
| 2 | 608 | 8.66 | 34,938 |
| 3 | 808 | 7.32 | 48,582 |
| 4 | 693 | 6.53 | 61,230 |
| 5 | 681 | 5.89 | 70,939 |
| 6 | 581 | 5.12 | 79,416 |
| 7 | 561 | 4.51 | 88,240 |
| 8 | 603 | 3.51 | 94,151 |
| 9 | 551 | 3.18 | 95,561 |
| 10 | 379 | 2.74 | 100,607 |
| 11 | 240 | 2.28 | 99,471 |
| 12 | 205 | 2.08 | 98,479 |
| 13 | 175 | 1.73 | 102,133 |
| 14 | 123 | 1.64 | 105,180 |
| 15 | 91 | 1.38 | 100,076 |
| 16 | 60 | 1.09 | 100,984 |
| 17 | 47 | 0.97 | 95,038 |
| 18 | 26 | 0.99 | 103,053 |
| 20 | 20 | 0.90 | 107,957 |

**Business meaning:** Average price falls steeply with every additional year of age, which is the core depreciation signal that makes car age the strongest single pricing input.

## Q5 — Fuel type x transmission

```sql
SELECT fuel,
       transmission,
       COUNT(*)                                                       AS listings,
       ROUND(AVG(selling_price) / 100000.0, 2)                        AS avg_price_lakh,
       ROUND(100.0 * COUNT(*) / (SELECT COUNT(*) FROM cars), 2)       AS share_of_market_pct
FROM cars
GROUP BY fuel, transmission
ORDER BY listings DESC
```

| fuel | transmission | listings | avg_price_lakh | share_of_market_pct |
|---|---|---|---|---|
| Diesel | Manual | 3,453 | 5.41 | 49.91 |
| Petrol | Manual | 2,788 | 3.31 | 40.29 |
| Diesel | Automatic | 298 | 17.89 | 4.31 |
| Petrol | Automatic | 286 | 8.11 | 4.13 |
| Cng | Manual | 56 | 3 | 0.81 |
| Lpg | Manual | 38 | 2 | 0.55 |

**Business meaning:** Diesel dominates volume and commands a clear price premium over petrol, so fuel type has to be in any price model and any buyer comparison.

## Q6 — Owner history

```sql
SELECT owner,
       COUNT(*)                                                       AS listings,
       ROUND(AVG(selling_price) / 100000.0, 2)                        AS avg_price_lakh,
       ROUND(AVG(car_age), 1)                                         AS avg_car_age,
       ROUND(100.0 * COUNT(*) / (SELECT COUNT(*) FROM cars), 2)       AS share_pct
FROM cars
GROUP BY owner
ORDER BY listings DESC
```

| owner | listings | avg_price_lakh | avg_car_age | share_pct |
|---|---|---|---|---|
| First Owner | 4,241 | 6.15 | 5.10 | 61.29 |
| Second Owner | 1,969 | 3.86 | 8.40 | 28.46 |
| Third Owner | 535 | 2.81 | 10.40 | 7.73 |
| Fourth & Above Owner | 169 | 2.24 | 12 | 2.44 |
| Test Drive Car | 5 | 44.04 | 1 | 0.07 |

**Business meaning:** Most inventory is first-owner stock, and later ownership changes come with older, cheaper cars, so owner history mostly acts as a proxy for age and condition in negotiation.

## Q7 — Dealer vs individual sellers

```sql
SELECT seller_type,
       COUNT(*)                                                       AS listings,
       ROUND(AVG(selling_price) / 100000.0, 2)                        AS avg_price_lakh,
       ROUND(AVG(car_age), 1)                                         AS avg_car_age,
       ROUND(AVG(km_driven), 0)                                       AS avg_km_driven,
       ROUND(100.0 * SUM(CASE WHEN transmission = 'Automatic' THEN 1 ELSE 0 END)
             / COUNT(*), 1)                                           AS automatic_share_pct
FROM cars
GROUP BY seller_type
ORDER BY listings DESC
```

| seller_type | listings | avg_price_lakh | avg_car_age | avg_km_driven | automatic_share_pct |
|---|---|---|---|---|---|
| Individual | 6,211 | 4.72 | 6.80 | 75,559 | 6.50 |
| Dealer | 681 | 9.27 | 4.80 | 52,666 | 25.30 |
| Trustmark Dealer | 27 | 7.18 | 3.60 | 36,335 | 37 |

**Business meaning:** Dealers carry a small share of listings while individual sellers dominate volume, which means most listings are one-off sales where the ask price is set by the owner rather than by a professional pricing process.

## Q8 — Value retention - young cars (<= 3 yrs) vs older cars (7-9 yrs), CTE

```sql
WITH buckets AS (
    SELECT CASE WHEN car_age <= 3 THEN '0-3 years'
                WHEN car_age BETWEEN 7 AND 9 THEN '7-9 years'
           END                                             AS age_bucket,
           selling_price
    FROM cars
    WHERE car_age <= 3 OR car_age BETWEEN 7 AND 9
),
agg AS (
    SELECT age_bucket,
           COUNT(*)                  AS listings,
           AVG(selling_price)        AS avg_price
    FROM buckets
    WHERE age_bucket IS NOT NULL
    GROUP BY age_bucket
)
SELECT a.age_bucket,
       a.listings,
       ROUND(a.avg_price / 100000.0, 2)                                        AS avg_price_lakh,
       ROUND(100.0 * a.avg_price / (SELECT avg_price FROM agg
                                    WHERE age_bucket = '0-3 years'), 1)        AS retention_pct
FROM agg a
ORDER BY a.age_bucket
```

| age_bucket | listings | avg_price_lakh | retention_pct |
|---|---|---|---|
| 0-3 years | 1,826 | 8.24 | 100 |
| 7-9 years | 1,715 | 3.73 | 45.30 |

**Business meaning:** Young cars keep a large share of a three-year-old car's value while cars past seven years retain far less, so the first few years are where most of the owner's money is lost.

## Q9 — Top-3 brands per fuel type (ROW_NUMBER over a partition)

```sql
WITH ranked AS (
    SELECT fuel,
           brand,
           COUNT(*)                                  AS listings,
           AVG(selling_price) / 100000.0             AS avg_price_lakh,
           ROW_NUMBER() OVER (PARTITION BY fuel
                              ORDER BY COUNT(*) DESC) AS rank_in_fuel
    FROM cars
    GROUP BY fuel, brand
)
SELECT fuel,
       rank_in_fuel,
       brand,
       listings,
       ROUND(avg_price_lakh, 2)                       AS avg_price_lakh
FROM ranked
WHERE rank_in_fuel <= 3
ORDER BY fuel, rank_in_fuel
```

| fuel | rank_in_fuel | brand | listings | avg_price_lakh |
|---|---|---|---|---|
| Cng | 1 | Maruti | 47 | 3.27 |
| Cng | 2 | Hyundai | 8 | 1.61 |
| Cng | 3 | Tata | 1 | 1.55 |
| Diesel | 1 | Maruti | 794 | 5.46 |
| Diesel | 2 | Mahindra | 691 | 6.23 |
| Diesel | 3 | Tata | 470 | 3.39 |
| Lpg | 1 | Maruti | 22 | 1.73 |
| Lpg | 2 | Hyundai | 14 | 2.44 |
| Lpg | 3 | Chevrolet | 2 | 2 |
| Petrol | 1 | Maruti | 1,300 | 2.97 |
| Petrol | 2 | Hyundai | 792 | 3.81 |
| Petrol | 3 | Honda | 234 | 5.21 |

**Business meaning:** The leading brand inside each fuel type is different, so a brand recommendation has to be made per fuel segment instead of across the whole market.
