# SQL dialect notes: SQLite vs Postgres (Supabase) vs Oracle

The analysis in this project is **executed on SQLite** (zero setup, anyone can reproduce it). Window functions,
CTEs and joins are standard SQL, so the logic carries over; what changes is date handling and a few keywords.

| Need | SQLite (run here) | Postgres / Supabase | Oracle |
|---|---|---|---|
| Month bucket | `strftime('%Y-%m', d)` | `date_trunc('month', d)` | `TRUNC(d, 'MM')` |
| Format date as text | `strftime(...)` | `to_char(d, 'YYYY-MM')` | `TO_CHAR(d, 'YYYY-MM')` |
| Days between dates | `julianday(a) - julianday(b)` | `a - b` (for `date`) | `a - b` (for `DATE`) |
| Top-N rows | `LIMIT 15` | `LIMIT 15` | `FETCH FIRST 15 ROWS ONLY` (12c+) or `ROWNUM` |
| Table alias | `FROM orders AS o` or `o` | same | `FROM orders o` (**no `AS`**) |
| Null-safe default | `COALESCE` / `IFNULL` | `COALESCE` | `COALESCE` / `NVL` |
| Empty string | stays `''` | stays `''` | **becomes `NULL`** |
| String concat | `a \|\| b` | `a \|\| b` / `concat()` | `a \|\| b` |
| Integer division | `7/2 = 3` | `7/2 = 3` | `7/2 = 3.5` |
| Named `WINDOW` clause | supported | supported | **not supported** - repeat the window |
| Boolean type | 0/1 | `boolean` | none (use `NUMBER(1)` / `CHAR(1)`) |

## What is in this folder

| File | Contents | Verified? |
|---|---|---|
| `postgres_supabase.sql` | Schema (typed columns, FKs, indexes, Row Level Security, `security_invoker` view) + Q1, Q5, Q7 | Hand-translated, **not executed here** |
| `oracle.sql` | Schema (`NUMBER`, `VARCHAR2`, `DATE`) + Q1, Q7, Q11 | Hand-translated, **not executed here** |

The SQLite originals are the source of truth (cross-checked against pandas, see the project README). When you load the
CSVs from `../data/` into Supabase or Oracle, the translated queries should reproduce the matching files in `../results/`.
