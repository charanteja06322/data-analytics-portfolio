# 03 - Customer segmentation (RFM) and cohort retention

Python (Pandas, NumPy, Matplotlib)

Each customer gets a score for how recently they bought (R), how often (F) and how much they spent (M). The scores are turned
into seven segments, each with a suggested action. The project also measures how concentrated revenue is, and builds a monthly
cohort retention heat-map.

## Data
Synthetic transaction log: 3,000 customers and 8,519 orders over 2023-2024. The generator gives customers different habits (loyal,
big spender, regular, occasional, lapsed), but that label isn't saved. The analysis only gets `customer_id`, `order_date` and `order_value`,
as it would from a real export. Segment sizes depend on how I set the generator, so don't treat them as benchmarks.

## Results
- Top 10% of customers generate 46% of revenue; top 20% generate 64%.
- 39% of customers have bought only once.
- On average 14% of a cohort buys again in the month after their first order.

| Segment | Customers | % customers | % revenue | Avg days since last order | Avg orders | Avg spend | Recommended action |
|---|---:|---:|---:|---:|---:|---:|---|
| Champions | 362 | 12.1% | 42.4% | 47 | 8.7 | $766 | Reward and recruit: early access, referral programme. Do not discount - they already buy. |
| Loyal Customers | 444 | 14.8% | 18.7% | 124 | 3.7 | $276 | Grow basket: cross-sell and loyalty tiers; ask for reviews. |
| Potential Loyalists | 662 | 22.1% | 12.1% | 156 | 1.6 | $120 | Nudge a 3rd purchase: bundles and replenishment reminders. |
| New Customers | 332 | 11.1% | 2.7% | 74 | 1.0 | $53 | Onboarding series; aim for a 2nd order within 30 days. |
| At Risk | 284 | 9.5% | 11.6% | 434 | 3.8 | $268 | Priority win-back: personal outreach and a targeted offer - they were valuable and have gone quiet. |
| Hibernating | 432 | 14.4% | 6.2% | 369 | 1.4 | $93 | Low-cost reactivation email; stop spending if there is no response. |
| Lost | 484 | 16.1% | 6.2% | 579 | 1.3 | $84 | One last win-back/survey, then exclude from paid campaigns. |

At Risk customers are 9.5% of the base but hold 11.6% of lifetime revenue and have not ordered for 434 days on average: customers who spent a fair amount and then stopped. They are a sensible group for a first win-back test, with a holdout group to measure the effect.

| | |
|---|---|
| ![Segment share](reports/figures/01_segment_share.png) | ![Revenue concentration](reports/figures/04_revenue_concentration.png) |

![Cohort retention](reports/figures/03_cohort_retention.png)

## How the scoring works
- R (days since last order) and M (total spend) are scored 1-5 by quintile rank.
- F (order count) uses fixed bins: 1, 2, 3-4, 5-7, 8+. Many customers have the same count, and quintiles would give identical customers different scores.
- Segments come from ordered rules on R and F, in `build_rfm()` in `src/rfm_analysis.py`.
- Cohort = month of first purchase. Months that haven't happened yet are left blank, not shown as 0%.
- `data/customer_segments.csv` has one row per customer.

## Run
```bash
pip install -r ../requirements.txt
python3 src/generate_transactions.py   # data/transactions.csv
python3 src/rfm_analysis.py            # segments, playbook, charts
```

RFM only describes past behaviour. Whether a win-back offer works has to be tested, ideally with a holdout group.
