-- =====================================================================
-- Used Car Market Analysis (India, CarDekho snapshot) - analysis queries
-- Table: cars  (data/processed/cars.db, built by src/clean.py)
-- Each block is executed by src/run_pipeline.py and its real output is
-- written to sql/results.md.
-- =====================================================================

-- Q1: Market overview
SELECT COUNT(*)                                                       AS total_listings,
       ROUND(AVG(selling_price) / 100000.0, 2)                        AS avg_price_lakh,
       ROUND(MIN(selling_price) / 100000.0, 2)                        AS min_price_lakh,
       ROUND(MAX(selling_price) / 100000.0, 2)                        AS max_price_lakh,
       ROUND(AVG(car_age), 1)                                         AS avg_car_age,
       ROUND(AVG(km_driven), 0)                                       AS avg_km_driven,
       ROUND(100.0 * SUM(CASE WHEN transmission = 'Automatic' THEN 1 ELSE 0 END)
             / COUNT(*), 1)                                           AS automatic_share_pct
FROM cars;

-- Q2: Average price by brand (only brands with a usable sample, >= 30 listings)
SELECT brand,
       COUNT(*)                                                       AS listings,
       ROUND(AVG(selling_price) / 100000.0, 2)                        AS avg_price_lakh,
       ROUND(MIN(selling_price) / 100000.0, 2)                        AS min_price_lakh,
       ROUND(MAX(selling_price) / 100000.0, 2)                        AS max_price_lakh
FROM cars
GROUP BY brand
HAVING COUNT(*) >= 30
ORDER BY avg_price_lakh DESC;

-- Q3: Top-10 brands and their share of the whole market (window function)
SELECT brand,
       COUNT(*)                                                       AS listings,
       ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 2)             AS market_share_pct,
       ROUND(AVG(selling_price) / 100000.0, 2)                        AS avg_price_lakh
FROM cars
GROUP BY brand
ORDER BY listings DESC
LIMIT 10;

-- Q4: Depreciation by car age
SELECT car_age,
       COUNT(*)                                                       AS listings,
       ROUND(AVG(selling_price) / 100000.0, 2)                        AS avg_price_lakh,
       ROUND(AVG(km_driven), 0)                                       AS avg_km_driven
FROM cars
WHERE car_age <= 20
GROUP BY car_age
HAVING COUNT(*) >= 10
ORDER BY car_age;

-- Q5: Fuel type x transmission
SELECT fuel,
       transmission,
       COUNT(*)                                                       AS listings,
       ROUND(AVG(selling_price) / 100000.0, 2)                        AS avg_price_lakh,
       ROUND(100.0 * COUNT(*) / (SELECT COUNT(*) FROM cars), 2)       AS share_of_market_pct
FROM cars
GROUP BY fuel, transmission
ORDER BY listings DESC;

-- Q6: Owner history
SELECT owner,
       COUNT(*)                                                       AS listings,
       ROUND(AVG(selling_price) / 100000.0, 2)                        AS avg_price_lakh,
       ROUND(AVG(car_age), 1)                                         AS avg_car_age,
       ROUND(100.0 * COUNT(*) / (SELECT COUNT(*) FROM cars), 2)       AS share_pct
FROM cars
GROUP BY owner
ORDER BY listings DESC;

-- Q7: Dealer vs individual sellers
SELECT seller_type,
       COUNT(*)                                                       AS listings,
       ROUND(AVG(selling_price) / 100000.0, 2)                        AS avg_price_lakh,
       ROUND(AVG(car_age), 1)                                         AS avg_car_age,
       ROUND(AVG(km_driven), 0)                                       AS avg_km_driven,
       ROUND(100.0 * SUM(CASE WHEN transmission = 'Automatic' THEN 1 ELSE 0 END)
             / COUNT(*), 1)                                           AS automatic_share_pct
FROM cars
GROUP BY seller_type
ORDER BY listings DESC;

-- Q8: Value retention - young cars (<= 3 yrs) vs older cars (7-9 yrs), CTE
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
ORDER BY a.age_bucket;

-- Q9: Top-3 brands per fuel type (ROW_NUMBER over a partition)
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
ORDER BY fuel, rank_in_fuel;
