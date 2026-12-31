# Data dictionary: neiss_clean.parquet

Source: CPSC NEISS annual files 2019 to 2025 and `neiss_fmt.txt`, downloaded on 30 December 2026 from https://www.cpsc.gov/cgibin/NEISSQuery/home.aspx.
The clean table has 2,391,632 rows and 25 columns.

| Field | Type | Missing | Meaning | Source | Valid values | Transformation | Missing values |
|---|---|---|---|---|---|---|---|
| case_number | number | 0 | NEISS case number (primary key) | raw: CPSC_Case_Number | unique whole number | Text to number | 12 broken rows removed |
| treatment_date | date | 0 | Date of the emergency visit | raw: Treatment_Date | 2019-01-01 to 2025-12-31 | Text to date | none missing |
| year | number | 0 | Year | treatment_date | 2019 to 2025 | Calculated | - |
| month | number | 0 | Month | treatment_date | 1 to 12 | Calculated | - |
| season | text | 0 | Season | month | Winter, Spring, Summer, Fall | Calculated | - |
| age_years | number | 204 | Age in years | raw: Age | 0 to 113 | Codes 201 to 223 are months, divided by 12 | 0 = unknown, stays empty |
| age_group | text | 0 | Age group | age_years | 0-4 to 80+, Unknown | Grouped | Unknown |
| sex_name | text | 0 | Sex | raw: Sex | Female, Male, Other / unknown | Code to name | Other / unknown |
| body_part_name | text | 0 | First injured body part | raw: Body_Part | 26 names | Code to name | Not recorded |
| diagnosis_name | text | 0 | First diagnosis | raw: Diagnosis | 30 names | Code to name | Other / not stated |
| disposition_name | text | 0 | Result of the visit | raw: Disposition | 5 names | Code to name | Left without being seen and unknown were removed |
| admitted | number | 22,860 | Target: 1 = admitted, transferred or died, 0 = sent home | raw: Disposition | 0, 1 | Codes 2, 4, 8 = 1, code 1 = 0 | Empty for held for observation |
| location_name | text | 0 | Type of place | raw: Location | 8 names | Code to name | Not recorded |
| fall | number | 0 | 1 = a fall word is in the text | raw: Narrative | 0, 1 | Word search | - |
| fire | number | 0 | 1 = fire or smoke was involved | raw: Fire_Involvement | 0, 1 | Code to 0/1 | Unknown = 0 |
| alcohol | number | 0 | 1 = alcohol was involved | raw: Alcohol | 0, 1 | Number | - |
| drug | number | 0 | 1 = drugs were involved | raw: Drug | 0, 1 | Number | - |
| product_1 | number | 0 | First product code | raw: Product_1 | 800 codes | Number | - |
| product_2 | number | 0 | Second product code | raw: Product_2 | 0 = none | Number | 0 |
| product_3 | number | 0 | Third product code | raw: Product_3 | 0 = none | Number | 0 |
| product_name | text | 0 | Official name of the first product | product_1, neiss_fmt.txt | Text | Code to name | - |
| product_group | text | 0 | Product category | product_1 | 16 groups | See product_group_mapping.csv | - |
| stratum | text | 0 | Hospital size group | raw: Stratum | S, M, L, V, C | None | - |
| psu | number | 0 | Hospital number | raw: PSU | Number | None | - |
| weight | number | 0 | Number of U.S. visits that the case represents | raw: Weight | above 0 | None | - |

## Other files

| File | Content |
|---|---|
| processed/narrative_sample.parquet | 300,002 cases with text (stratified by product group and year) for notebooks 04 to 06 |
| processed/narrative_test_set.parquet | Test cases of notebook 04 |
| sample/neiss_sample_500.csv | 500 real cases for a quick look. It is not the complete data |
| data_dictionary/product_group_mapping.csv | Product codes and their groups |
| data_dictionary/abbreviations.csv | Abbreviations that are changed into words |

Race and ethnicity are in the raw files. They were not copied into the clean table and are not used.
