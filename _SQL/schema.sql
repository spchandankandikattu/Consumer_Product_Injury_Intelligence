-- schema.sql (MySQL 8.0)
-- Creates the database: one fact table and eight dimension tables (star schema), and two views.
-- Run this file first.

CREATE DATABASE IF NOT EXISTS neiss_injuries CHARACTER SET utf8mb4;
USE neiss_injuries;

DROP VIEW IF EXISTS view_case_details;
DROP VIEW IF EXISTS view_product_summary;
DROP TABLE IF EXISTS fact_injury_cases;       -- first, because it points to the other tables
DROP TABLE IF EXISTS dim_date, dim_product, dim_age_group, dim_sex, dim_body_part, dim_diagnosis, dim_location, dim_disposition;

CREATE TABLE dim_date (
    date_value       DATE PRIMARY KEY,
    year             SMALLINT NOT NULL,
    quarter          CHAR(2) NOT NULL,
    month_number     TINYINT NOT NULL,
    month_name       CHAR(3) NOT NULL,
    year_month_label CHAR(7) NOT NULL,
    season           VARCHAR(10) NOT NULL,
    weekday          VARCHAR(10) NOT NULL
);
CREATE TABLE dim_product (
    product_code  SMALLINT PRIMARY KEY,         -- official NEISS product code
    product_name  VARCHAR(200) NOT NULL,
    product_group VARCHAR(60) NOT NULL
);
CREATE TABLE dim_age_group   (age_key TINYINT PRIMARY KEY,         age_group VARCHAR(10) NOT NULL);
CREATE TABLE dim_sex         (sex_key TINYINT PRIMARY KEY,         sex VARCHAR(20) NOT NULL);
CREATE TABLE dim_body_part   (body_part_key TINYINT PRIMARY KEY,   body_part VARCHAR(40) NOT NULL);
CREATE TABLE dim_diagnosis   (diagnosis_key TINYINT PRIMARY KEY,   diagnosis VARCHAR(40) NOT NULL);
CREATE TABLE dim_location    (location_key TINYINT PRIMARY KEY,    location VARCHAR(40) NOT NULL);
CREATE TABLE dim_disposition (disposition_key TINYINT PRIMARY KEY, disposition VARCHAR(40) NOT NULL);

CREATE TABLE fact_injury_cases (
    case_number        INT PRIMARY KEY,         -- NEISS case number, unique for every patient visit
    treatment_date     DATE NOT NULL,
    product_code       SMALLINT NOT NULL,
    age_key            TINYINT NOT NULL,
    sex_key            TINYINT NOT NULL,
    body_part_key      TINYINT NOT NULL,
    diagnosis_key      TINYINT NOT NULL,
    location_key       TINYINT NOT NULL,
    disposition_key    TINYINT NOT NULL,
    fall_flag          TINYINT NOT NULL,        -- 1 = a fall word is in the narrative
    fire_flag          TINYINT NOT NULL,
    alcohol_flag       TINYINT NOT NULL,
    drug_flag          TINYINT NOT NULL,
    known_outcome_flag TINYINT NOT NULL,        -- 0 = held for observation (not used in admission rates)
    admitted_flag      TINYINT NOT NULL,
    weight             DECIMAL(10,4) NOT NULL,  -- number of U.S. patients that this case represents
    FOREIGN KEY (treatment_date)  REFERENCES dim_date (date_value),
    FOREIGN KEY (product_code)    REFERENCES dim_product (product_code),
    FOREIGN KEY (age_key)         REFERENCES dim_age_group (age_key),
    FOREIGN KEY (sex_key)         REFERENCES dim_sex (sex_key),
    FOREIGN KEY (body_part_key)   REFERENCES dim_body_part (body_part_key),
    FOREIGN KEY (diagnosis_key)   REFERENCES dim_diagnosis (diagnosis_key),
    FOREIGN KEY (location_key)    REFERENCES dim_location (location_key),
    FOREIGN KEY (disposition_key) REFERENCES dim_disposition (disposition_key)
);

-- View 1: all names in one place, useful for quick questions
CREATE VIEW view_case_details AS
SELECT f.case_number, f.treatment_date, p.product_name, p.product_group, a.age_group, s.sex, b.body_part, g.diagnosis,
       l.location, d.disposition, f.admitted_flag, f.known_outcome_flag, f.weight
FROM fact_injury_cases f
JOIN dim_product p     ON p.product_code = f.product_code
JOIN dim_age_group a   ON a.age_key = f.age_key
JOIN dim_sex s         ON s.sex_key = f.sex_key
JOIN dim_body_part b   ON b.body_part_key = f.body_part_key
JOIN dim_diagnosis g   ON g.diagnosis_key = f.diagnosis_key
JOIN dim_location l    ON l.location_key = f.location_key
JOIN dim_disposition d ON d.disposition_key = f.disposition_key;

-- View 2: one row for each product group
CREATE VIEW view_product_summary AS
SELECT p.product_group,
       COUNT(*) AS sample_cases,
       ROUND(SUM(f.weight)) AS national_estimate,
       ROUND(100.0 * SUM(f.weight * f.admitted_flag) / SUM(f.weight * f.known_outcome_flag), 1) AS weighted_admission_rate
FROM fact_injury_cases f
JOIN dim_product p ON p.product_code = f.product_code
GROUP BY p.product_group;
