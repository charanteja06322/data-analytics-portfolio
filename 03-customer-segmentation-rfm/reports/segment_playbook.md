# Segment playbook

3,000 customers, 8,519 orders, $653,661 revenue. Recency is measured to the day after the last order.

## Headline numbers

- Top 10% of customers generate 46% of revenue; top 20% generate 64%.
- 39% of customers have bought only once.
- On average 14% of a cohort buys again in the month after their first order.

## Segments

| Segment | Customers | % customers | % revenue | Avg days since last order | Avg orders | Avg spend | Recommended action |
|---|---:|---:|---:|---:|---:|---:|---|
| Champions | 362 | 12.1% | 42.4% | 47 | 8.7 | $766 | Reward and recruit: early access, referral programme. Do not discount - they already buy. |
| Loyal Customers | 444 | 14.8% | 18.7% | 124 | 3.7 | $276 | Grow basket: cross-sell and loyalty tiers; ask for reviews. |
| Potential Loyalists | 662 | 22.1% | 12.1% | 156 | 1.6 | $120 | Nudge a 3rd purchase: bundles and replenishment reminders. |
| New Customers | 332 | 11.1% | 2.7% | 74 | 1.0 | $53 | Onboarding series; aim for a 2nd order within 30 days. |
| At Risk | 284 | 9.5% | 11.6% | 434 | 3.8 | $268 | Priority win-back: personal outreach and a targeted offer - they were valuable and have gone quiet. |
| Hibernating | 432 | 14.4% | 6.2% | 369 | 1.4 | $93 | Low-cost reactivation email; stop spending if there is no response. |
| Lost | 484 | 16.1% | 6.2% | 579 | 1.3 | $84 | One last win-back/survey, then exclude from paid campaigns. |

## Win-back candidates

At Risk customers are 9.5% of the base but hold 11.6% of lifetime revenue and have not ordered for 434 days on average: customers who spent a fair amount and then stopped. They are a sensible group for a first win-back test, with a holdout group to measure the effect.

## Method notes

- R and M scores are quintiles by rank. F uses fixed bins (1, 2, 3-4, 5-7, 8+ orders) because many customers share the same count.
- Segment rules are applied in order; see `build_rfm()` in `src/rfm_analysis.py`.
- Data is synthetic; segment sizes illustrate the method, they are not market benchmarks.
