# Data model (star schema)

One fact table at order-line grain, surrounded by four dimensions. Relationships are **many-to-one, single direction
(dimension filters fact)**.

```mermaid
erDiagram
    dim_date     ||--o{ fact_sales : "date_key"
    dim_customer ||--o{ fact_sales : "customer_key"
    dim_product  ||--o{ fact_sales : "product_key"
    dim_region   ||--o{ fact_sales : "region_key"
    dim_region   ||--o{ dim_customer : "region_key (kept inactive)"

    fact_sales {
        int sales_id PK
        int order_id
        int date_key FK
        int customer_key FK
        int product_key FK
        int region_key FK
        int quantity
        float unit_price
        float discount_pct
        float gross_revenue
        float discount_amount
        float net_revenue
        float cost_amount
        int is_returned
    }
    dim_date { int date_key PK
               date date
               int year
               string quarter
               int month_num
               string month_name
               string year_month }
    dim_customer { int customer_key PK
                   string customer_name
                   string segment
                   int region_key }
    dim_product { int product_key PK
                  string category
                  string product_name
                  float list_price
                  float unit_cost }
    dim_region { int region_key PK
                 string city
                 string region }
```

| Table | Grain | Rows (this dataset) |
|---|---|---:|
| `fact_sales` | one row per product line on an order | 9,030 |
| `dim_date` | one row per calendar day, 2023-01-01 to 2024-12-31 | 731 |
| `dim_customer` | one row per customer | 1,200 |
| `dim_product` | one row per product | 24 |
| `dim_region` | one row per city | 8 |

## Modelling decisions worth explaining in an interview

- **Star, not one flat table.** Dimensions are filtered once and shared by every visual; `dim_date` enables time intelligence.
- **`dim_date` is complete and contiguous** (no missing days) and marked as the date table: `SAMEPERIODLASTYEAR`, `TOTALYTD` and `DATESINPERIOD` silently return wrong values otherwise.
- **`region_key` appears in both `fact_sales` and `dim_customer`.** Only the fact relationship is active, to avoid ambiguous filter paths; the customer-to-region link is imported but left inactive.
- **Money is stored on the fact table** (`net_revenue`, `cost_amount`) and aggregated in measures, never summed in a visual's "Sum of..." field well.
- **Returns are a flag, not negative rows**: measures exclude `is_returned = 1` so "Revenue" means kept revenue, while `Return Rate %` uses all lines.
- **Keys are integers** (`date_key` = `YYYYMMDD`) - small, fast, and unambiguous across locales.
