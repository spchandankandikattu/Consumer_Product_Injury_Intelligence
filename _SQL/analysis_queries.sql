-- analysis_queries.sql
-- Data checks and business questions. The queries run in MySQL 8.0 and in SQLite (notebook 02).
-- In MySQL run this line first:  USE neiss_injuries;
--
-- COUNT(*)       = sample cases (patients in the NEISS hospitals)
-- SUM(weight)    = national estimate (patients in the whole U.S.)
-- admission rate = weighted admitted cases / weighted cases with a known outcome

-- name: quality_check
-- Data quality: are there cases without weight, repeated case numbers or wrong flags? All values must be 0.
SELECT SUM(CASE WHEN weight <= 0 THEN 1 ELSE 0 END) AS cases_without_weight,
       COUNT(*) - COUNT(DISTINCT case_number) AS repeated_case_numbers,
       SUM(CASE WHEN admitted_flag = 1 AND known_outcome_flag = 0 THEN 1 ELSE 0 END) AS wrong_flags
FROM fact_injury_cases;

-- name: missing_dimensions
-- Data quality: LEFT JOIN finds cases whose product is not in the product table. The result must be 0.
SELECT COUNT(*) AS cases_without_product
FROM fact_injury_cases f
LEFT JOIN dim_product p ON p.product_code = f.product_code
WHERE p.product_code IS NULL;

-- name: yearly_trend
-- Question: how do visits and admissions change every year?
WITH yearly AS (
    SELECT d.year, COUNT(*) AS sample_cases, SUM(f.weight) AS estimate,
           100.0 * SUM(f.weight * f.admitted_flag) / SUM(f.weight * f.known_outcome_flag) AS admission_rate
    FROM fact_injury_cases f
    JOIN dim_date d ON d.date_value = f.treatment_date
    GROUP BY d.year
)
SELECT year, sample_cases, ROUND(estimate) AS national_estimate,
       ROUND(100.0 * (estimate - LAG(estimate) OVER (ORDER BY year)) / LAG(estimate) OVER (ORDER BY year), 1) AS change_pct,
       ROUND(admission_rate, 1) AS admission_rate
FROM yearly
ORDER BY year;

-- name: product_ranking
-- Question: which products bring the most people to the emergency room?
SELECT p.product_name, COUNT(*) AS sample_cases, ROUND(SUM(f.weight)) AS national_estimate,
       ROUND(100.0 * SUM(f.weight * f.admitted_flag) / SUM(f.weight * f.known_outcome_flag), 1) AS admission_rate,
       RANK() OVER (ORDER BY SUM(f.weight) DESC) AS product_rank
FROM fact_injury_cases f
JOIN dim_product p ON p.product_code = f.product_code
GROUP BY p.product_name
ORDER BY product_rank
LIMIT 15;

-- name: highest_admission_rate
-- Question: which products have the highest admission rate (at least 1,000 sample cases)?
SELECT p.product_name, COUNT(*) AS sample_cases,
       ROUND(100.0 * SUM(f.weight * f.admitted_flag) / SUM(f.weight * f.known_outcome_flag), 1) AS admission_rate
FROM fact_injury_cases f
JOIN dim_product p ON p.product_code = f.product_code
GROUP BY p.product_name
HAVING COUNT(*) >= 1000
ORDER BY admission_rate DESC, sample_cases DESC
LIMIT 15;

-- name: top3_products_per_age
-- Question: what are the three most common products in each age group? ROW_NUMBER() starts again for every age group.
WITH counts AS (
    SELECT a.age_key, a.age_group, p.product_name, SUM(f.weight) AS estimate,
           ROW_NUMBER() OVER (PARTITION BY a.age_key ORDER BY SUM(f.weight) DESC) AS position_in_group
    FROM fact_injury_cases f
    JOIN dim_age_group a ON a.age_key = f.age_key
    JOIN dim_product p ON p.product_code = f.product_code
    WHERE a.age_group <> 'Unknown'
    GROUP BY a.age_key, a.age_group, p.product_name
)
SELECT age_group, position_in_group, product_name, ROUND(estimate) AS national_estimate
FROM counts
WHERE position_in_group <= 3
ORDER BY age_key, position_in_group;

-- name: product_group_growth
-- Question: which product groups grew most from 2024 to 2025? LAG() reads the value of the year before.
WITH yearly AS (
    SELECT p.product_group, d.year, SUM(f.weight) AS estimate
    FROM fact_injury_cases f
    JOIN dim_product p ON p.product_code = f.product_code
    JOIN dim_date d ON d.date_value = f.treatment_date
    GROUP BY p.product_group, d.year
), with_last_year AS (
    SELECT product_group, year, estimate, LAG(estimate) OVER (PARTITION BY product_group ORDER BY year) AS last_year
    FROM yearly
)
SELECT product_group, ROUND(last_year) AS estimate_2024, ROUND(estimate) AS estimate_2025,
       ROUND(100.0 * (estimate - last_year) / last_year, 1) AS change_pct
FROM with_last_year
WHERE year = 2025
ORDER BY change_pct DESC;

-- name: powered_rides
-- Question: how fast do powered scooters and e-bikes grow? CASE joins old and new product codes.
SELECT d.year,
       ROUND(SUM(CASE WHEN f.product_code IN (5022, 5042) THEN f.weight ELSE 0 END)) AS powered_scooters,
       ROUND(SUM(CASE WHEN f.product_code IN (3215, 5045, 5046) THEN f.weight ELSE 0 END)) AS ebikes_and_mopeds
FROM fact_injury_cases f
JOIN dim_date d ON d.date_value = f.treatment_date
WHERE f.product_code IN (5022, 5042, 3215, 5045, 5046)
GROUP BY d.year
ORDER BY d.year;

-- name: older_adult_falls
-- Question: which products are involved when adults of 65 and older fall?
SELECT p.product_name, COUNT(*) AS sample_cases, ROUND(SUM(f.weight)) AS national_estimate,
       ROUND(100.0 * SUM(f.weight * f.admitted_flag) / SUM(f.weight * f.known_outcome_flag), 1) AS admission_rate
FROM fact_injury_cases f
JOIN dim_product p ON p.product_code = f.product_code
JOIN dim_age_group a ON a.age_key = f.age_key
WHERE a.age_group IN ('65-79', '80+') AND f.fall_flag = 1
GROUP BY p.product_name
ORDER BY national_estimate DESC
LIMIT 10;

-- name: location_alcohol
-- Question: where do accidents happen, and how often is alcohol involved?
SELECT l.location, COUNT(*) AS sample_cases, ROUND(SUM(f.weight)) AS national_estimate,
       ROUND(100.0 * SUM(f.weight * f.alcohol_flag) / SUM(f.weight), 1) AS alcohol_pct,
       ROUND(100.0 * SUM(f.weight * f.admitted_flag) / SUM(f.weight * f.known_outcome_flag), 1) AS admission_rate
FROM fact_injury_cases f
JOIN dim_location l ON l.location_key = f.location_key
GROUP BY l.location
ORDER BY national_estimate DESC;

-- name: season_products
-- Question: which product group is number one in each season?
WITH counts AS (
    SELECT d.season, p.product_group, SUM(f.weight) AS estimate,
           ROW_NUMBER() OVER (PARTITION BY d.season ORDER BY SUM(f.weight) DESC) AS position_in_season
    FROM fact_injury_cases f
    JOIN dim_date d ON d.date_value = f.treatment_date
    JOIN dim_product p ON p.product_code = f.product_code
    GROUP BY d.season, p.product_group
)
SELECT season, position_in_season, product_group, ROUND(estimate) AS national_estimate
FROM counts
WHERE position_in_season <= 2
ORDER BY season, position_in_season;

-- name: sample_versus_weighted
-- Question: why do we need the weights? The simple rate and the weighted rate are different.
SELECT ROUND(100.0 * SUM(admitted_flag) / SUM(known_outcome_flag), 1) AS simple_rate,
       ROUND(100.0 * SUM(weight * admitted_flag) / SUM(weight * known_outcome_flag), 1) AS weighted_rate
FROM fact_injury_cases;
