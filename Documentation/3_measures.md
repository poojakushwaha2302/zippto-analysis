[Home](../README.md) · [1. Data preparation](1_data_preparation.md) · [2. Analysis](2_analysis.md) · **3. Measures** · [4. Dashboard pages](4_dashboard_pages.md) · [5. Experiment and decision](5_experiment_and_decision.md) · [6. CFO memo](6_cfo_memo.md) · [7. AI judgment](7_ai_judgment.md) · [8. Bonus and insights](8_bonus_and_insights.md)

# 3. Measures: how each number is calculated

The logic behind every number on the dashboard. Each query below runs on the clean files and gives the figure beside it.

> **In short.** Six main measures are each defined once in the dashboard code, and every filter becomes a condition in the query.

<details>
<summary><b>Contents</b></summary>

- [Files behind each page](#files-behind-each-page)
- [The orders table](#the-orders-table)
- [Main measures](#main-measures)
- [Night and day](#night-and-day)
- [Hours and cities](#hours-and-cities)
- [Stores and break-even](#stores-and-break-even)
- [Filters](#filters)
- [Experiment](#experiment)
- [Decision and store calculator](#decision-and-store-calculator)
- [Day orders](#day-orders)
- [Forecast](#forecast)
- [Ask the data](#ask-the-data)
- [Insights](#insights)
- [Rules that keep the numbers consistent](#rules-that-keep-the-numbers-consistent)

</details>

## Files behind each page

| File in `Output/` | Rows | Pages that use it |
|---|---|---|
| `orders_clean.csv` | 316,981 | Overview, Drill-down, Day orders, Forecast, Ask the data, Insights |
| `experiment_users.csv` | 42,000 | Day orders, Ask the data, Insights |
| `experiment_results.csv` | 4 | Experiment, Ask the data |
| `experiment_by_week.csv` | 8 | Experiment, Ask the data |
| `fee_by_city.csv` | 4 | Decision |
| `night_forecast.csv` | 20 | Forecast, Ask the data |
| `forecast_methods.csv` | 5 | Forecast |
| `store_night_plan.csv` | 4 | Reference footprint for checking the original plan |
| `store_nights.csv` | 896 | Independent ledger for checking Overview costs |
| `unit_economics.csv` | 24 | Reference build-up for checking filtered costs |
| `fee_compliance.csv` | 2 | Experiment |
| `refund_sensitivity.csv` | 5 | Decision |
| `forecast_horizons.csv` | 20 | Forecast |
| `retention_sensitivity.csv` | 5 | Forecast |
| `store_scenarios.csv` | 12 | Forecast |
| `forecast_plans.csv` | 12 | Forecast, Ask the data |
| `data_quality.csv` | 7 | Ask the data |
| `answer_table.csv` | 12 | The 12 answers |

The dashboard reads saved CSVs. The reference tables support independent verification. Orders are counted live with SQL (DuckDB), so the numbers change with the filters. The statistical tests, the effect of the fee and the forecast are worked out once, in [notebook 3](../Notebooks/03_decision_and_experiment.ipynb) and [notebook 4](../Notebooks/04_bonus.ipynb), and shown as saved.

## The orders table

One row is one delivered order. Its columns are [described in document 1](1_data_preparation.md#output-files). The dashboard adds one column, `hour_band`:

| Hour band | Orders placed |
|---|---|
| `00-04 Night` | 00:00 to 04:00 |
| `06-10 Morning` | 06:00 to 10:00 |
| `10-14 Midday` | 10:00 to 14:00 |
| `14-18 Afternoon` | 14:00 to 18:00 |
| `18-22 Evening` | 18:00 to 22:00 |
| `22-24 Late` | 22:00 to 24:00 |

No orders were placed from 04:00 to 06:00. In the queries below, `orders` is this table, and `week_no >= 9` means since the launch on 28 September.

## Main measures

| Measure | What it means | Formula | Since launch |
|---|---|---|---|
| Orders | Delivered orders | `COUNT(*)` | 173,726 |
| GMV | Value of the baskets before refunds | `SUM(gmv)` | ₹97.0M |
| Order value | GMV per order | `AVG(gmv)` | ₹558.37 |
| Margin per order | Net revenue minus rider, packaging and night store cost | `AVG(contribution_margin)` | ₹77.13 |
| On-time rate | Orders delivered within the promise: 15 minutes at night, 10 by day | `100.0 * AVG(is_on_time)` | 68.90% |
| Repeat rate | Customers with two or more orders in the selection, out of all customers in it | Second query below | 84.40% |

```sql
SELECT COUNT(*)                 AS orders,
       SUM(gmv)                 AS gmv,
       AVG(gmv)                 AS order_value,
       AVG(contribution_margin) AS margin_per_order,
       100.0 * AVG(is_on_time)  AS on_time_rate
FROM orders
WHERE week_no >= 9
```

```sql
SELECT 100.0 * COUNT(*) FILTER (WHERE n >= 2) / COUNT(*) AS repeat_rate,
       COUNT(*)                                          AS customers
FROM (SELECT customer_id, COUNT(*) AS n
      FROM orders
      WHERE week_no >= 9
      GROUP BY customer_id)
```

**Repeat rate is not question 8.** The card counts every order in the selection. Question 8 counts night orders only, which gives 85.72%. Choosing the hours 00–04 on the dashboard gives the same 85.72%.

## Night and day

The two bills on Overview are the average night order and the average day order, line by line. Net revenue is 22% of GMV after discount, plus the delivery fee.

```sql
SELECT day_part,
       AVG(gmv)                 AS basket,
       AVG(net_revenue)         AS net_revenue,
       AVG(rider_cost)          AS rider,
       AVG(packaging_cost)      AS packaging,
       AVG(store_cost_share)    AS night_store,
       AVG(contribution_margin) AS margin
FROM orders
WHERE week_no >= 9
GROUP BY day_part
ORDER BY day_part DESC
```

| Per order | Night | Day |
|---|---|---|
| Basket | ₹475.08 | ₹575.30 |
| Net revenue | ₹113.71 | ₹138.99 |
| Rider | −₹58.00 | −₹34.81 |
| Packaging | −₹7.00 | −₹7.00 |
| Night store | −₹70.23 | none |
| **Margin** | **−₹21.52** | **₹97.17** |

## Hours and cities

**The 24-hour banner** adds up the margin of all orders in each hour:

```sql
SELECT order_hour,
       SUM(contribution_margin) AS total_margin,
       COUNT(*)                 AS orders,
       AVG(contribution_margin) AS margin_per_order
FROM orders
WHERE week_no >= 9
GROUP BY order_hour
ORDER BY order_hour
```

**The city and time map** shows the margin per order for each pair of city and hour band:

```sql
SELECT city, hour_band, AVG(contribution_margin) AS margin_per_order
FROM orders
WHERE week_no >= 9
GROUP BY city, hour_band
ORDER BY city, hour_band
```

## Stores and break-even

A night store costs ₹2,300 a night, however many orders it gets. So break-even depends on what an order earns before that cost:

> Orders needed per store per night = ₹2,300 ÷ average of (margin + store cost share)

```sql
SELECT AVG(contribution_margin + store_cost_share)        AS earned_before_store_cost,
       2300 / AVG(contribution_margin + store_cost_share) AS orders_needed,
       COUNT(*) / (16.0 * 56)                             AS orders_per_store_per_night
FROM orders
WHERE day_part = 'Night'
```

A night order earns ₹48.71 before the store cost, so a store needs 47.2 orders a night. The 16 stores average 32.7 over the 56 nights.

**The store chart** on Drill-down shows the night margin of each store:

```sql
SELECT store_id, city, COUNT(*) AS night_orders, AVG(contribution_margin) AS margin_per_night_order
FROM orders
WHERE day_part = 'Night' AND week_no >= 9
GROUP BY store_id, city
ORDER BY margin_per_night_order DESC
```

## Filters

Overview and Drill-down share four filters. Each one becomes a condition in the query:

| Filter | Default | Condition |
|---|---|---|
| City | All cities | `city IN (...)` |
| Hours | All hours | `hour_band IN (...)` |
| Customers | All customers | `experiment_group IN (...)` |
| Weeks | 28 September to 16 November | `week_no BETWEEN ... AND ...` |

A chart that sets a filter leaves that filter out of its own query. It can then still show what was not chosen, faded, so another choice is one click away.

## Experiment

`experiment_results.csv` holds one row per measure. A change is the free delivery group against the group that pays ₹25, over all 42,000 assigned customers.

| Measure | Definition | Change | p-value |
|---|---|---|---|
| Conversion | Share of customers with at least one night order | +1.67% | 0.38 |
| Frequency | Night orders per customer | +14.85% | 1.7e-10 |
| Order value | GMV per night order | +0.21% | 0.71 |
| Margin | Night margin per customer, before the store cost | −30.96% | 5.5e-48 |

- **The bar under each change** is the 95% range of the difference. Where it crosses the middle line, no change is also possible.
- **The weekly lift** is night orders per 100 customers with free delivery, against the same figure for those who pay.
- [Document 5](5_experiment_and_decision.md#was-the-experiment-fair) gives the tests and the checks for a fair split.

## Decision and store calculator

`fee_by_city.csv` holds each city's night margin as it was, and as it would be if everyone paid ₹25. The second figure scales the paying group up to all customers, because that group was chosen at random.

The calculator works from three choices: a city, a number of night stores and the share of orders kept.

1. **Earned per order before the store cost** = (margin with the fee + 4 stores × 56 nights × ₹2,300) ÷ orders with the fee
2. **Night margin** = orders kept × earned per order − stores × 56 × ₹2,300
3. **Orders per store** = orders kept ÷ stores ÷ 56
4. **Needed** = ₹2,300 ÷ earned per order

**Example.** Gurugram with two stores and all orders kept: a margin of ₹31,098 over eight weeks, 42.2 orders per store a night, and 37.7 needed. How many orders would be kept after closing stores has not been tested.

The [refund table](../Output/refund_sensitivity.csv) subtracts the assumed share of full refund exposure from the historical 12-store margin. The [retention table](../Output/retention_sensitivity.csv) scales contribution before fixed costs in the two pilot cities, then deducts 2 × 28 × ₹2,300 in each city.

## Day orders

**Day orders showed no clear increase.** Day orders per customer in the eight weeks before and after launch. A night customer placed at least one night order.

```sql
SELECT night_orders_since_launch > 0 AS night_customer,
       COUNT(*)                      AS customers,
       AVG(orders_before_launch)     AS day_orders_before,
       AVG(day_orders_since_launch)  AS day_orders_after
FROM experiment_users
GROUP BY night_customer
ORDER BY night_customer DESC
```

- **Night customers against others** is the change of the first group minus the change of the second: (3.44 − 3.45) − (3.44 − 3.40) = −0.05, worked out before rounding.
- **The randomized fee test** compares day orders since launch between customers with free delivery and customers who pay.
- **95% range** = difference ± 1.96 × its standard error.
- **Extra day orders needed** = the margin to recover per customer ÷ ₹97.17, what a day order earns.

**Day volume remained stable.** Day orders stayed between 17,698 and 18,177 in every week.

```sql
SELECT week_no, day_part, COUNT(*) AS orders
FROM orders
GROUP BY week_no, day_part
ORDER BY week_no, day_part
```

## Forecast

The baseline for 23 November–20 December repeats the last week known on 22 November, because that method was the most accurate of five on past weeks. [Document 8](8_bonus_and_insights.md#how-the-method-was-chosen) shows the comparison.

| Shown on the page | How it is worked out |
|---|---|
| Historical error range | The forecast ± the largest error of the method on past weeks, for each city and for all cities together |
| Orders per store a night | The city's orders ÷ its night stores ÷ 28 nights |
| Needed to break even | ₹2,300 ÷ what a night order earned before the store cost in the last four weeks |
| Orders with the fee | The forecast × (orders per paying customer ÷ orders per customer), last four weeks. Customers who lose free delivery are assumed to order like those who always paid |
| Night margin of a plan | Orders × earned per order − stores × 28 nights × ₹2,300 |
| [Cumulative forecast error](../Output/forecast_totals.csv) | Absolute difference between four times the last observed weekly count and the next four weeks combined, divided by that observed total |
| [Pilot budget](../Output/pilot_budget.csv) | At full retention, start with 16-store fee contribution and add back 2 stores × 14 nights × 2 test cities × ₹2,300 |
| [Retention scenarios](../Output/pilot_sensitivity.csv) | Half the test-city demand is exposed to a smaller footprint during the pilot. Network pilot contribution is the midpoint of the 16-store fee and continuous rollout scenarios |
| [38-order threshold](../Output/pilot_thresholds.csv) | 38 × 2 stores × 14 nights = 1,064 deliveries per city. Divide by half the 28-night fee-plan demand to estimate the required retention |
| Quiet and busy night | The range that should hold nine store nights in ten, if orders arrive at random around the expected number (Poisson) |
| Orders by hour | Expected orders × the share of night orders in that hour: 41.9%, 30.0%, 18.1% and 10.1% |

The [scenario store table](../Output/store_scenarios.csv) recomputes expected volume, Poisson limits and hourly demand for each footprint. The four-week total is rounded once per city. The chart distributes rounding remainders across the four weeks so the displayed city totals add up. Scenario error ranges scale the historical weekly bounds by the plan’s volume ratio. The nightly store plan uses the same historical hourly mix throughout.

## Ask the data

Total loss uses `SUM(contribution_margin)`. Per-order loss uses `AVG(contribution_margin)`. To include refunds subtract `refund_amount` first. To exclude the fixed cost add back `store_cost_share` before aggregation. Per-customer order queries use active buyers. The experiment uses all assigned users, including zero-order customers.

Net revenue uses `SUM(0.22 * (gmv - discount) + delivery_fee)`. Net GMV, also called GMV after refunds, uses `SUM(gmv - refund_amount)`. The older plain “revenue” shortcut returns GMV with a label explaining the distinction. Ask explicitly for net revenue to measure Zippto’s earnings before delivery costs.

Financial scenarios are resolved before filtering by payer. The chat uses the historical eight-week 12-store simulation for refund liability. It interpolates unlisted shares linearly between zero and full liability. For forecast demand, “two stores” selects the continuous ₹25 rollout in Gurugram and Hyderabad. “Pilot” selects the alternating schedule. Ask for network margin at 80%, 85%, 90%, 95% or 100% retention to compare the schedules.

The order parser has four steps in [`ask.py`](../Dashboard/ask.py): correct near misses in spelling, find the measure, find how to split it, and find the limits. The result is one SQL query, which runs on the clean files and is shown under the answer.

| Part | What it understands |
|---|---|
| Measures | Orders, customers, GMV, net GMV, net revenue, order value, margin, repeat rate, on-time rate, delivery minutes, refunds, discounts, delivery fees, rider and store cost, break-even orders, riders and stores |
| Ways to count them | A total, an average per order, per customer, per rider, per store or per night, or a share |
| Splits | City, store, hour band, hour, weekday, week, before and after launch, experiment group, promo code, basket size, day or night. Two at a time work too |
| Limits | The same, and "without Mumbai", "after 2 am", "from 5 to 11 October", "weeks 9 to 12", "Saturdays" or "under ₹250" |
| Saved answers | The baseline, fee, alternating pilot and rollout forecasts, refund exposure, retention scenarios, the experiment, its novelty effect, the recommendation, the data cleaning, and what a term means |

- **Weeks:** unless a question says otherwise, an answer covers the weeks since launch.
- **Follow-ups** keep the measure, split and limits of the last question, and change only what is new.
- **A click on a bar** asks the next question: the same measure for that bar only, split one level further.
- **Unrecognized words** are flagged when possible. Unsupported combinations can trigger a clarification. Check the measure, assumptions and displayed SQL before acting on a response.

No AI model is involved, so the same wording and conversation context produce the same query. [Document 8](8_bonus_and_insights.md#how-it-was-tested) shows how it was tested.

## Insights

**The smallest night baskets lose money on their own.** What a night order earns before the store cost, by basket size:

```sql
SELECT CASE WHEN gmv < 250 THEN 'Under 250' WHEN gmv < 500 THEN '250 to 499' WHEN gmv < 750 THEN '500 to 749' ELSE '750 and over' END AS basket,
       COUNT(*)                                    AS night_orders,
       AVG(contribution_margin + store_cost_share) AS each,
       SUM(contribution_margin + store_cost_share) AS in_total
FROM orders
WHERE day_part = 'Night'
GROUP BY basket
ORDER BY MIN(gmv)
```

The basket that covers rider and packaging is (₹58 + ₹7) ÷ 22% = ₹295 with free delivery, and (₹58 + ₹7 − ₹25) ÷ 22% = ₹182 with the fee. A promo code raises both, because Zippto earns nothing on the discount.

**Observed baskets were similar with and without NIGHT15.** The margin given away is 22% of the discount, because Zippto earns 22% of the basket after discount.

```sql
SELECT promo_code,
       COUNT(*)                                    AS night_orders,
       AVG(gmv)                                    AS basket,
       AVG(discount)                               AS discount,
       AVG(contribution_margin + store_cost_share) AS earned_before_store_cost,
       SUM(0.22 * discount)                        AS margin_given_away
FROM orders
WHERE day_part = 'Night'
GROUP BY promo_code
ORDER BY promo_code DESC
```

**Night only looks more punctual.** Night and day are held to the same number of minutes, chosen with the slider. At 10 minutes:

```sql
SELECT day_part, 100.0 * AVG((delivered_minutes <= 10)::INT) AS delivered_within_10
FROM orders
WHERE week_no >= 9
GROUP BY day_part
ORDER BY day_part DESC
```

**Night baskets are smaller, and night orders are refunded more.** The last two columns show similar basket values across the two fee groups.

```sql
SELECT day_part,
       100.0 * AVG((gmv < 500)::INT)                               AS under_500,
       100.0 * AVG((refund_amount > 0)::INT)                       AS refunded,
       AVG(gmv) FILTER (WHERE experiment_group = 'free_delivery')  AS order_value_free,
       AVG(gmv) FILTER (WHERE experiment_group = 'control')        AS order_value_paying
FROM orders
WHERE week_no >= 9
GROUP BY day_part
ORDER BY day_part DESC
```

**No clear change in adoption.** The share who tried night ordering, and how often those customers ordered:

```sql
SELECT experiment_group,
       100.0 * AVG((night_orders_since_launch > 0)::INT)                          AS tried_night_ordering,
       AVG(night_orders_since_launch) FILTER (WHERE night_orders_since_launch > 0) AS night_orders_each
FROM experiment_users
GROUP BY experiment_group
ORDER BY experiment_group DESC
```

**Similar repeat rates after late and on-time first orders.** Customers whose first night order came in weeks 9 to 12, and the share who ordered at night again:

```sql
WITH numbered AS (
    SELECT is_on_time, week_no,
           ROW_NUMBER() OVER (PARTITION BY customer_id ORDER BY created_at_ist, order_id) AS place,
           COUNT(*) OVER (PARTITION BY customer_id)                                      AS night_orders
    FROM orders
    WHERE day_part = 'Night'
)
SELECT is_on_time, COUNT(*) AS customers, 100.0 * AVG((night_orders >= 2)::INT) AS ordered_again
FROM numbered
WHERE place = 1 AND week_no <= 12
GROUP BY is_on_time
ORDER BY is_on_time
```

## Rules that keep the numbers consistent

- **One definition each.** The main measures are written once, in [`data.py`](../Dashboard/data.py), and every chart on Overview and Drill-down uses them.
- **Margin leaves refunds in**, following the cost sheet. Overview and Decision say so on the page.
- **Rates come from orders, not from averages of averages.** A city's margin per order is worked out over its orders, not as the mean of its stores.
- **Rounding happens last.** Numbers are rounded only when they are shown.

---

[← Analysis](2_analysis.md) · [Dashboard pages →](4_dashboard_pages.md)
