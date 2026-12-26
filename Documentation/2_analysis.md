[Home](../README.md) · [1. Data preparation](1_data_preparation.md) · **2. Analysis** · [3. Measures](3_measures.md) · [4. Dashboard pages](4_dashboard_pages.md) · [5. Experiment and decision](5_experiment_and_decision.md) · [6. CFO memo](6_cfo_memo.md) · [7. AI judgment](7_ai_judgment.md) · [8. Bonus and insights](8_bonus_and_insights.md)

# 2. Analysis

How the 12 questions were answered, and what else the data shows. All of this happens in [notebook 2](../Notebooks/02_analysis.ipynb), which starts from the clean files in `Output/`. Night, since launch, net GMV and margin are [defined here](1_data_preparation.md#definitions).

> **In short.** Night delivery loses ₹21.52 an order because each night store gets 32.7 orders a night and needs 47.2. All 12 answers match their queries.

<details>
<summary><b>Contents</b></summary>

- [Steps](#steps)
- [Answers with queries](#answers-with-queries)
- [How day and night moved by week](#how-day-and-night-moved-by-week)
- [Why night looks more punctual](#why-night-looks-more-punctual)
- [Why night baskets are smaller](#why-night-baskets-are-smaller)
- [Refunds](#refunds)
- [Where a night order loses money](#where-a-night-order-loses-money)
- [Break-even](#break-even)
- [Free delivery](#free-delivery)
- [Suggestions](#suggestions)
- [Limits](#limits)

</details>

## Steps

| Step in the notebook | What it does | Questions |
|---|---|---|
| 1. Load | Loads orders, assigned users and data quality checks. The answer-table export also checks the scheduled store-night ledger | |
| 2. Size of the business | Orders, net GMV by city, night share, weekly trend | 1, 2, 3 |
| 3. Night against day | Order value, punctuality, refunds, and the reasons behind each gap | 4, 5, 9 |
| 4. Does night make money? | Margin line by line, by city, and the break-even point | 6, 7 |
| 5. Customers and free delivery | Repeat rate, the experiment, its margin, and whether the lift lasts | 8, 12 |
| 6. What was cleaned | Counted again from the raw file | 10, 11 |
| Answer table | Saves all 12 answers with their queries | |

## Answers with queries

Queries 10 and 11 read the raw file, and their path starts from the `Notebooks` folder. The other ten use the clean files, loaded as `orders_clean` and `experiment_users`. [`check_answers.py`](../check_answers.py) runs all 12 and compares the results.

### 1. Delivered orders after cleaning

**316,981**

```sql
SELECT COUNT(*) AS delivered_orders
FROM orders_clean
```

### 2. Net GMV by city since launch

**1. Bengaluru ₹32,123,771.74; 2. Mumbai ₹29,164,027.49; 3. Gurugram ₹17,017,372.66; 4. Hyderabad ₹16,815,852.52**. A refund is counted with its order.

```sql
SELECT RANK() OVER (ORDER BY SUM(net_gmv) DESC) AS city_rank,
       city,
       ROUND(SUM(net_gmv), 2)       AS net_gmv,
       ROUND(SUM(gmv), 2)           AS gmv,
       ROUND(SUM(refund_amount), 2) AS refunds
FROM orders_clean
WHERE period = 'Since launch'
GROUP BY city
ORDER BY city_rank
```

### 3. Share of orders that are night orders

**16.89%**

```sql
SELECT COUNT(*) FILTER (WHERE day_part = 'Night') AS night_orders,
       COUNT(*)                                   AS all_orders,
       ROUND(100.0 * COUNT(*) FILTER (WHERE day_part = 'Night') / COUNT(*), 2) AS night_share_pct
FROM orders_clean
WHERE period = 'Since launch'
```

### 4. Average order value

**Night ₹475.08, day ₹575.30**

```sql
SELECT day_part,
       COUNT(*)           AS orders,
       ROUND(AVG(gmv), 2) AS average_order_value
FROM orders_clean
WHERE period = 'Since launch'
GROUP BY day_part
ORDER BY day_part DESC
```

### 5. On-time rate

**Night 80.31%, day 66.58%**. Night is promised 15 minutes, day 10.

```sql
SELECT day_part,
       MIN(promised_minutes)            AS promised_minutes,
       ROUND(100.0 * AVG(is_on_time), 2) AS on_time_pct
FROM orders_clean
WHERE period = 'Since launch'
GROUP BY day_part
ORDER BY day_part DESC
```

### 6. Contribution margin per order

**Night −₹21.52, day ₹97.17**. Refunds are not subtracted, following cost_sheet.json. With refunds taken off: night −₹34.44, day ₹86.76.

```sql
SELECT day_part,
       COUNT(*)                           AS orders,
       ROUND(AVG(contribution_margin), 2) AS margin_per_order
FROM orders_clean
WHERE period = 'Since launch'
GROUP BY day_part
ORDER BY day_part DESC
```

### 7. City with the most negative night margin

**Hyderabad (−₹52.14 per night order)**

```sql
SELECT city,
       COUNT(*)                           AS night_orders,
       ROUND(AVG(contribution_margin), 2) AS margin_per_night_order
FROM orders_clean
WHERE period = 'Since launch' AND day_part = 'Night'
GROUP BY city
ORDER BY margin_per_night_order
```

### 8. Night customers who ordered at night again

**85.72%**

```sql
SELECT COUNT(*) FILTER (WHERE night_orders_since_launch >= 1) AS night_customers,
       COUNT(*) FILTER (WHERE night_orders_since_launch >= 2) AS with_2_or_more,
       ROUND(100.0 * COUNT(*) FILTER (WHERE night_orders_since_launch >= 2)
             / COUNT(*) FILTER (WHERE night_orders_since_launch >= 1), 2) AS night_repeat_rate_pct
FROM experiment_users
```

### 9. Refund rate

**Night 2.72%, day 1.81%**. A refund is night or day according to when its order was placed.

```sql
SELECT day_part,
       ROUND(SUM(refund_amount), 2)                    AS refunded_gmv,
       ROUND(SUM(gmv), 2)                              AS gmv,
       ROUND(100.0 * SUM(refund_amount) / SUM(gmv), 2) AS refund_rate_pct
FROM orders_clean
WHERE period = 'Since launch'
GROUP BY day_part
ORDER BY day_part DESC
```

### 10. Duplicate rows removed

**3,702**. Rows repeating an order ID, any status. Delivered orders only: 3,477.

```sql
SELECT COUNT(*) - COUNT(DISTINCT order_id) AS duplicate_rows_removed
FROM read_csv('../Data/orders.csv', header=true, all_varchar=true)
```

### 11. Raw rows stamped in UTC

**102,224**. Rows whose time ends in Z.

```sql
SELECT COUNT(*) AS utc_stamped_rows
FROM read_csv('../Data/orders.csv', header=true, all_varchar=true)
WHERE created_at LIKE '%Z'
```

### 12. Night orders per assigned user, and the lift

**Free delivery 0.7467, control 0.6501; lift 14.85%**. The lift was +22.37% in weeks 9 to 12 and +7.46% in weeks 13 to 16.

```sql
WITH per_group AS (
    SELECT experiment_group,
           COUNT(*)                                        AS assigned_users,
           CAST(SUM(night_orders_since_launch) AS BIGINT)  AS night_orders,
           SUM(night_orders_since_launch) * 1.0 / COUNT(*) AS per_user
    FROM experiment_users
    GROUP BY experiment_group
)
SELECT experiment_group,
       assigned_users,
       night_orders,
       format('{:.4f}', per_user) AS night_orders_per_user,
       ROUND(100 * (per_user / (SELECT per_user FROM per_group WHERE experiment_group = 'control') - 1), 2)
                                  AS lift_over_control_pct
FROM per_group
ORDER BY experiment_group DESC
```

## How day and night moved by week

Day orders stayed between 17,698 and 18,177 a week before and after the launch, so night orders do not appear to have been taken from the day. Night orders went from 3,946 in week 9 to 3,538 in week 16, and their share from 17.97% to 16.48%. These are totals over time, not a controlled test.

## Why night looks more punctual

| | Night | Day |
|---|---|---|
| Promise | 15 minutes | 10 minutes |
| Median delivery | 13 minutes | 9 minutes |
| On time against its own promise | 80.31% | 66.58% |
| Delivered within 10 minutes | 28.35% | 66.58% |

Night delivery is slower. Its on-time rate is higher only because its promise is 5 minutes longer.

## Why night baskets are smaller

63.3% of night orders are under ₹500, against 46.5% by day, and orders of ₹1,000 or more are 3.0% against 7.3%. The fee waiver showed no clear effect on average night order value (₹475.54 with the waiver and ₹474.54 without).

## Refunds

Night orders are refunded more often (4.62% of orders against 2.99%), for about the same part of the order (59.2% against 60.3% on average). Late orders are refunded no more than on-time ones, and the reason for the gap is unknown. The data does not record why a refund was given.

## Where a night order loses money

Averages per order since launch:

| | Night | Day |
|---|---|---|
| Net revenue | ₹113.71 | ₹138.99 |
| Rider | −₹58.00 | −₹34.81 |
| Packaging | −₹7.00 | −₹7.00 |
| Night store | −₹70.23 | ₹0.00 |
| **Contribution margin** | **−₹21.52** | **₹97.17** |
| Refunds, for reference | −₹12.92 | −₹10.42 |
| Margin with refunds taken off | −₹34.44 | ₹86.76 |

Before the store cost, a night order earns ₹48.71. The store cost turns it into a loss. The cost sheet gives no store cost for the day, so the day margin carries none.

In total, night delivery has lost ₹631,513 since launch, or ₹1,010,512 with refunds taken off.

**The night margin was worked out in two ways:** by averaging the margin on each order, and from the total store cost of 16 stores over 56 nights. Both give −₹21.52.

## Break-even

Orders needed per store per night = ₹2,300 ÷ what a night order earns before the store cost.

| City | Night orders | Orders per store per night | Needed to break even | Margin per night order |
|---|---|---|---|---|
| Bengaluru | 10,070 | 45.0 | 46.6 | −₹1.77 |
| Mumbai | 8,973 | 40.1 | 47.9 | −₹9.41 |
| Gurugram | 5,239 | 23.4 | 48.2 | −₹50.65 |
| Hyderabad | 5,061 | 22.6 | 46.3 | −₹52.14 |
| **All** | **29,343** | **32.7** | **47.2** | **−₹21.52** |

Every city earns about the same before the store cost (₹47.68 to ₹49.65 per order), so the gap between cities comes from volume. Gurugram and Hyderabad get about half the orders they need.

It is not improving. Orders per store per night went from 35.2 in week 9 to 31.6 in week 16, and the loss per order grew from ₹18.96 to ₹22.73.

**What if fewer stores opened at night?** If every order still arrived:

| City | Margin now, 4 stores | With 3 stores | With 2 stores |
|---|---|---|---|
| Bengaluru | −₹1.77 | ₹11.02 | ₹23.81 |
| Mumbai | −₹9.41 | ₹4.95 | ₹19.30 |
| Gurugram | −₹50.65 | −₹26.07 | −₹1.49 |
| Hyderabad | −₹52.14 | −₹26.69 | −₹1.24 |

This is a what-if. The data cannot show whether fewer stores could serve the same orders.

## Free delivery

42,000 customers were split into free night delivery (21,098) and control, who pay ₹25 at night (20,902). Every assigned customer counts, including those who never ordered.

Difference between the groups per customer, tested with Welch's t-test:

| Per customer | Control | Free delivery | Change | 95% range of the difference | p-value |
|---|---|---|---|---|---|
| Orders before launch | 3.4141 | 3.4076 | −0.19% | −0.0648 to 0.0517 | 0.83 |
| Night orders since launch | 0.6501 | 0.7467 | **+14.85%** | 0.0670 to 0.1262 | 1.7e-10 |
| Day orders since launch | 3.4213 | 3.4539 | +0.95% | −0.0260 to 0.0912 | 0.28 |
| Night margin before store cost | ₹40.30 | ₹27.82 | **−30.96%** | −₹14.16 to −₹10.80 | 5.5e-48 |

- **The groups are comparable.** They ordered the same amount before launch.
- **The frequency lift is statistically significant.** Its relative 95% log-ratio interval is +10.09% to +19.83%.
- **No clear daytime change was detected.** Randomization tests the fee waiver. The rollout itself has no untreated comparison group.
- **It does not pay.** The group earned ₹12.48 less per customer. The margin is taken before the store cost, which is the same however many orders arrive.

**Who ordered more?** Free delivery hardly changed how many customers tried night ordering (21.53% against 21.18%). Those who did ordered more often: 3.47 times against 3.07.

**Does the lift last?**

| Week starting | 28 Sep | 5 Oct | 12 Oct | 19 Oct | 26 Oct | 2 Nov | 9 Nov | 16 Nov |
|---|---|---|---|---|---|---|---|---|
| Lift | +36.57% | +27.19% | +12.05% | +14.42% | +10.19% | +12.51% | +7.47% | −0.03% |

It was +22.37% over the first four weeks and +7.46% over the last four. Single weeks are noisy, but the fall between the two halves is large.

**Which city loses most?** Question 7 ranks average loss. Hyderabad is worst at −₹52.14 per order. For the total, Gurugram loses ₹265,380 across 5,239 orders, slightly more than Hyderabad’s ₹263,896 across 5,061.

```sql
SELECT city, SUM(contribution_margin) AS total_margin,
       AVG(contribution_margin) AS margin_per_order
FROM orders_clean
WHERE period = 'Since launch' AND day_part = 'Night'
GROUP BY city ORDER BY total_margin
```

## Suggestions

1. **End free night delivery.** It earned ₹12.48 less for each customer, and the final weekly lift was −0.03% (95% interval −7.22% to +7.72%).
2. **Do not run night delivery as it is.** Compare two versus four stores on matched weekdays in Gurugram and Hyderabad. Consolidate only where two-store nights earn positive contribution after refund costs, improve on four-store nights, pass service checks and average at least 38 deliveries per open store-night. [Document 5](5_experiment_and_decision.md#what-if-everyone-paid-the-fee) works this out city by city.
3. **Report delivery minutes beside the on-time rate**, so the longer night promise is not read as better service.

## Limits

- There are only eight weeks of night delivery, and the first weeks may carry launch interest.
- Costs are those in the cost sheet. It gives no store cost for the day.
- Margin follows the cost sheet and leaves refunds in revenue. The figures with refunds taken off are shown above.
- Day and night are compared as they happened, not by experiment. Only free delivery had a control group.

---

[← Data preparation](1_data_preparation.md) · [Measures →](3_measures.md)
