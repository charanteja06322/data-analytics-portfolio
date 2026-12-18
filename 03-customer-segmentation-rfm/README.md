# 03 - Customer segmentation (RFM) and cohort retention

**Tools:** Python, Pandas, NumPy, Matplotlib

Who are the customers worth protecting, and who is slipping away? This project scores every customer on **Recency, Frequency and
Monetary value**, groups them into seven actionable segments, measures revenue concentration, and builds a monthly **cohort
retention** heat-map.

> **About the data:** synthetic transaction log (3,000 customers, 8,519 orders, 2023-2024) with different customer behaviours
> (loyal, big spender, regular, occasional, lapsed). The latent type is **not** in the output - the analysis only sees
> `customer_id`, `order_date`, `order_value`, like a real export.

## Headline numbers
- Top 10% of customers generate **46%** of revenue; top 20% generate **64%**.
- **39%** of customers have bought only once.
- On average **14%** of a cohort buys again in the month after their first order.

## Segments and recommended actions
| Segment | Customers | % customers | % revenue | Avg days since last order | Avg orders | Avg spend | Recommended action |
|---|---:|---:|---:|---:|---:|---:|---|
| Champions | 362 | 12.1% | 42.4% | 47 | 8.7 | $766 | Reward and recruit: early access, referral programme. Do not discount - they already buy. |
| Loyal Customers | 444 | 14.8% | 18.7% | 124 | 3.7 | $276 | Grow basket: cross-sell and loyalty tiers; ask for reviews. |
| Potential Loyalists | 662 | 22.1% | 12.1% | 156 | 1.6 | $120 | Nudge a 3rd purchase: bundles and replenishment reminders. |
| New Customers | 332 | 11.1% | 2.7% | 74 | 1.0 | $53 | Onboarding series; aim for a 2nd order within 30 days. |
| At Risk | 284 | 9.5% | 11.6% | 434 | 3.8 | $268 | Priority win-back: personal outreach and a targeted offer - they were valuable and have gone quiet. |
| Hibernating | 432 | 14.4% | 6.2% | 369 | 1.4 | $93 | Low-cost reactivation email; stop spending if there is no response. |
| Lost | 484 | 16.1% | 6.2% | 579 | 1.3 | $84 | One last win-back/survey, then exclude from paid campaigns. |

**Where to act first.** **At Risk** customers are 9.5% of the base but hold 11.6% of lifetime revenue and have not ordered for 434 days on average: previously valuable customers who went quiet, the natural first group for a win-back test (with a holdout to measure lift).

| | |
|---|---|
| ![Segment share](reports/figures/01_segment_share.png) | ![Revenue concentration](reports/figures/04_revenue_concentration.png) |

![Cohort retention](reports/figures/03_cohort_retention.png)

## Method
- **R** = days since last order, **M** = total spend - scored 1-5 by quintile rank.
- **F** = order count, scored with *fixed bins* (1, 2, 3-4, 5-7, 8+) because many customers share the same count, and quantile
  scoring would split identical customers across different scores.
- Segments come from ordered rules on R and F (`build_rfm()` in [`src/rfm_analysis.py`](src/rfm_analysis.py)).
- Cohort retention: cohort = first-purchase month; cells that haven't happened yet are left blank rather than shown as 0%.
- Output [`data/customer_segments.csv`](data/customer_segments.csv) has one row per customer, ready to load into a CRM or BI tool.

## Run it
```bash
pip install -r ../requirements.txt
python src/generate_transactions.py   # data/transactions.csv
python src/rfm_analysis.py            # segments, playbook and charts
```

## Limits
RFM describes past behaviour; it doesn't prove a campaign would work. The suggested win-back test should run with a **holdout group** to
measure lift. Segment sizes depend on the synthetic data and are not benchmarks.
