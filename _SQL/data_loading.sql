-- data_loading.sql (MySQL 8.0)
-- Loads the CSV files made by notebook 01. Run schema.sql first.
--
-- Start the MySQL client from the main project folder:
--     mysql --local-infile=1 -u root -p
-- Inside MySQL:
--     SET GLOBAL local_infile = 1;
--     SET GLOBAL innodb_buffer_pool_size = 1073741824;   (1 GB of memory, makes the queries faster)
--     SOURCE 05_SQL/schema.sql;
--     SOURCE 05_SQL/data_loading.sql;
--     SOURCE 05_SQL/analysis_queries.sql;
-- The fact table has 2.4 million rows, so loading can take some minutes.
-- If a file is not found, write the full path with / and not \\

USE neiss_injuries;

LOAD DATA LOCAL INFILE '06_PowerBI/01_Datasets/Dim_Date.csv'
INTO TABLE dim_date CHARACTER SET utf8mb4
FIELDS TERMINATED BY ',' OPTIONALLY ENCLOSED BY '"' ESCAPED BY ''
LINES TERMINATED BY '\n' IGNORE 1 LINES;

LOAD DATA LOCAL INFILE '06_PowerBI/01_Datasets/Dim_Product.csv'
INTO TABLE dim_product CHARACTER SET utf8mb4
FIELDS TERMINATED BY ',' OPTIONALLY ENCLOSED BY '"' ESCAPED BY ''
LINES TERMINATED BY '\n' IGNORE 1 LINES;

LOAD DATA LOCAL INFILE '06_PowerBI/01_Datasets/Dim_Age_Group.csv'
INTO TABLE dim_age_group CHARACTER SET utf8mb4
FIELDS TERMINATED BY ',' OPTIONALLY ENCLOSED BY '"' ESCAPED BY ''
LINES TERMINATED BY '\n' IGNORE 1 LINES;

LOAD DATA LOCAL INFILE '06_PowerBI/01_Datasets/Dim_Sex.csv'
INTO TABLE dim_sex CHARACTER SET utf8mb4
FIELDS TERMINATED BY ',' OPTIONALLY ENCLOSED BY '"' ESCAPED BY ''
LINES TERMINATED BY '\n' IGNORE 1 LINES;

LOAD DATA LOCAL INFILE '06_PowerBI/01_Datasets/Dim_Body_Part.csv'
INTO TABLE dim_body_part CHARACTER SET utf8mb4
FIELDS TERMINATED BY ',' OPTIONALLY ENCLOSED BY '"' ESCAPED BY ''
LINES TERMINATED BY '\n' IGNORE 1 LINES;

LOAD DATA LOCAL INFILE '06_PowerBI/01_Datasets/Dim_Diagnosis.csv'
INTO TABLE dim_diagnosis CHARACTER SET utf8mb4
FIELDS TERMINATED BY ',' OPTIONALLY ENCLOSED BY '"' ESCAPED BY ''
LINES TERMINATED BY '\n' IGNORE 1 LINES;

LOAD DATA LOCAL INFILE '06_PowerBI/01_Datasets/Dim_Location.csv'
INTO TABLE dim_location CHARACTER SET utf8mb4
FIELDS TERMINATED BY ',' OPTIONALLY ENCLOSED BY '"' ESCAPED BY ''
LINES TERMINATED BY '\n' IGNORE 1 LINES;

LOAD DATA LOCAL INFILE '06_PowerBI/01_Datasets/Dim_Disposition.csv'
INTO TABLE dim_disposition CHARACTER SET utf8mb4
FIELDS TERMINATED BY ',' OPTIONALLY ENCLOSED BY '"' ESCAPED BY ''
LINES TERMINATED BY '\n' IGNORE 1 LINES;

LOAD DATA LOCAL INFILE '06_PowerBI/01_Datasets/Fact_Injury_Cases.csv'
INTO TABLE fact_injury_cases CHARACTER SET utf8mb4
FIELDS TERMINATED BY ',' OPTIONALLY ENCLOSED BY '"' ESCAPED BY ''
LINES TERMINATED BY '\n' IGNORE 1 LINES;

-- check: 2391632 cases
SELECT COUNT(*) AS sample_cases, ROUND(SUM(weight)) AS national_estimate FROM fact_injury_cases;

-- Update the table statistics, so that MySQL chooses a fast way to run the queries
ANALYZE TABLE fact_injury_cases, dim_date, dim_product, dim_age_group, dim_sex, dim_body_part, dim_diagnosis, dim_location, dim_disposition;
