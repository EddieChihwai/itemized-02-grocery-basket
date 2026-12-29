# Data Profile: `usda_food_dollar_nominal_2007_2024.xlsx`

## File & Shape
- **SHA-256:** `e94ce877205c59c6044ceaa2c394fac76e691c1877e48122beb6d2c1993662fd`
- **Size:** 9.346 MB
- **Rows:** 126,901 | **Columns:** 13 | **Exact Duplicate Rows:** 0
- **Excel Sheets:** ReadMe, Data, Data by factor, Data by year

## Key Audit Flags
- **Candidate Primary Keys:** None found
- **100% Null Columns:** None
- **Constant Columns (1 unique value):** None
- **High-Null Columns (>=20%):** None

## Column Inventory
| Column | Dtype | Nulls | Null % | Unique | Candidate PK |
| :--- | :--- | ---: | ---: | ---: | :---: |
| `Data` | `object` | 0 | 0.0% | 19 |  |
| `Unnamed: 1` | `str` | 0 | 0.0% | 3 |  |
| `Unnamed: 2` | `str` | 0 | 0.0% | 6 |  |
| `Unnamed: 3` | `str` | 0 | 0.0% | 4 |  |
| `Unnamed: 4` | `str` | 0 | 0.0% | 48 |  |
| `Unnamed: 5` | `str` | 0 | 0.0% | 48 |  |
| `Unnamed: 6` | `str` | 0 | 0.0% | 6 |  |
| `Unnamed: 7` | `object` | 0 | 0.0% | 20 |  |
| `Unnamed: 8` | `str` | 0 | 0.0% | 22 |  |
| `Unnamed: 9` | `object` | 0 | 0.0% | 6 |  |
| `Unnamed: 10` | `str` | 0 | 0.0% | 6 |  |
| `Unnamed: 11` | `str` | 0 | 0.0% | 3 |  |
| `Unnamed: 12` | `object` | 150 | 0.12% | 28,434 |  |

## Date Coverage
- **`Data`:** `1970-01-01 00:00:00.000002007` to `1970-01-01 00:00:00.000002024` (1 active days across 1 calendar days; parse failures: 1)
  - Weekday distribution: `{'Thursday': 126900}`

## Low-Cardinality Categories (<= 25 values)
- **`Unnamed: 1`:** Food (102,600 / 80.85%), Alcohol (24,300 / 19.15%), Type (1 / 0.0%)
- **`Unnamed: 2`:** Food-at-home (78,300 / 61.7%), Food-away-from-home (21,600 / 17.02%), Alcohol-at-home (10,800 / 8.51%), Alcohol-away-from-home (10,800 / 8.51%), All (5,400 / 4.26%), Channel (1 / 0.0%)
- **`Unnamed: 3`:** Detail (110,700 / 87.23%), Channel total (10,800 / 8.51%), Type total (5,400 / 4.26%), Aggregation (1 / 0.0%)
- **`Unnamed: 6`:** Industry group by primary factor (87,984 / 69.33%), Industry group bill (23,688 / 18.67%), Primary factor bill (6,768 / 5.33%), Total spending (5,076 / 4.0%), Marketing bill (3,384 / 2.67%), Concept (1 / 0.0%)
- **`Unnamed: 7`:** 1 (8,460 / 6.67%), 2 (8,460 / 6.67%), 3 (8,460 / 6.67%), 4 (8,460 / 6.67%), 5 (8,460 / 6.67%), 6 (8,460 / 6.67%), 7 (8,460 / 6.67%), 8 (8,460 / 6.67%), 9 (8,460 / 6.67%), 10 (8,460 / 6.67%)
- **`Unnamed: 8`:** Industry group total (8,460 / 6.67%), Agribusiness (8,460 / 6.67%), Crops (8,460 / 6.67%), Livestock (8,460 / 6.67%), Forestry, fishing, and agricultural services (8,460 / 6.67%), Food processing (8,460 / 6.67%), Transportation and storage (8,460 / 6.67%), Food wholesale (8,460 / 6.67%), Food retail (8,460 / 6.67%), Food services (8,460 / 6.67%)
- **`Unnamed: 9`:** 1 (32,148 / 25.33%), 2 (23,688 / 18.67%), 3 (23,688 / 18.67%), 4 (23,688 / 18.67%), 5 (23,688 / 18.67%), ValueType (1 / 0.0%)
- **`Unnamed: 10`:** Total (32,148 / 25.33%), Salary and benefits (23,688 / 18.67%), Property income (23,688 / 18.67%), Output taxes (23,688 / 18.67%), Imported inputs (23,688 / 18.67%), ValueTypeDesc (1 / 0.0%)
- **`Unnamed: 11`:** Cents per domestic food dollar (63,450 / 50.0%), Million U.S. dollars (63,450 / 50.0%), Unit (1 / 0.0%)
