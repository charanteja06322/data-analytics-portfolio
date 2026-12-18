# Data quality report

- Raw rows: **5,150**
- Clean rows: **4,948** (202 removed, mostly exact duplicates)
- Clean date range: 2023-01-01 to 2024-12-31

| Issue found | Rows affected | Treatment |
|---|---:|---|
| Duplicate order rows | 150 | Dropped; kept first occurrence per order_id |
| Order dates in mixed formats (not ISO) | 2,213 | Parsed with 4 known formats; slashed dates read as DD/MM/YYYY |
| Unparseable order dates | 0 | Row dropped (cannot place order in time) |
| Ship date earlier than order date | 38 | Values swapped (columns keyed in wrong order) |
| Region spelling / case variants | 1,382 | Case/space normalised; typos matched with difflib (cutoff 0.6) |
| Region could not be resolved | 0 | Row dropped |
| Category / product label case variants | 419 | Product matched case-insensitively; category taken from the product reference table |
| Missing quantity | 52 | Row dropped (revenue cannot be computed) |
| Negative quantity | 20 | Treated as sign typo -> absolute value (returns are tracked via order_status) |
| Unit price with $ symbol | 1,550 | Symbol stripped |
| Missing unit price | 109 | Imputed with the product's median price |
| Price outliers (>3x product median, 100x decimal slip) | 26 | Replaced with product median price |
| Invalid or missing e-mail | 253 | Set to NaN and flagged in email_valid; order kept |
