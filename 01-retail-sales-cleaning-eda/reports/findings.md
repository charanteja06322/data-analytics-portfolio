# Key findings

_Computed from the cleaned synthetic dataset by `src/analyze.py`; revenue = net revenue on Completed orders._

1. **Revenue grew 20% year on year** ($98,097 in 2023 to $117,978 in 2024). Seasonality is strong: December was the peak month and Oct-Dec delivered 34% of 2024 revenue.
2. **Electronics earns the most profit** ($30,144, 29% of total), but **Stationery has the best margin (63%)** and Home Office the thinnest (44%). The top 3 products (Mechanical Keyboard, Monitor Arm, Desk Mat) generate 25% of all profit.
3. **West leads on revenue ($51,974); Central trails ($34,391).** Average order value is similar across regions ($49 to $53), so the gap is an order-volume gap, not a basket-size gap.
4. **Deep discounts (20%+) do not pay for themselves.** Margin falls from 53% at full price to 37%, and profit per order from $26 to $20, while average basket size only moves from 1.54 to 2.06 units. Deep discounts are applied to 15% of completed orders.
5. **Central ships slowest: 6.4 days on average and 82% of orders take more than 5 days**, versus 2.5 days in North. It is also the lowest-revenue region; this data cannot prove slow delivery causes that, but it is the first hypothesis to test (e.g. repeat-order rate by delivery time).
6. **Return rate is 7.6% overall**, highest in Stationery (8.2%) and lowest in Electronics (6.7%).
7. **Credit Card is the most-used payment method (34% of completed orders).**
