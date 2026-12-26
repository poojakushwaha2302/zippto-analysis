[Home](../README.md) · **1. Data preparation** · [2. Analysis](2_analysis.md) · [3. Measures](3_measures.md) · [4. Dashboard pages](4_dashboard_pages.md) · [5. Experiment and decision](5_experiment_and_decision.md) · [6. CFO memo](6_cfo_memo.md) · [7. AI judgment](7_ai_judgment.md) · [8. Bonus and insights](8_bonus_and_insights.md)

# 1. Data preparation

How 340,249 raw rows became 316,981 delivered orders. All of this happens in [notebook 1](../Notebooks/01_data_preparation.ipynb), and the section numbers in brackets point to the query and result there.

> **In short.** 340,249 raw rows became 316,981 delivered orders through seven fixes. The time zone fix matters most: without it, 17,710 rows fall in the wrong day or night group.

<details>
<summary><b>Contents</b></summary>

- [Approach](#approach)
- [Definitions](#definitions)
- [Raw files](#raw-files)
- [Path from raw to clean](#path-from-raw-to-clean)
- [Fix 1: city names](#fix-1-city-names)
- [Fix 2: promo codes](#fix-2-promo-codes)
- [Fix 3: time zones](#fix-3-time-zones)
- [Checks on the other files](#checks-on-the-other-files)
- [Fix 4: repeated rows](#fix-4-repeated-rows)
- [Fix 5: test orders](#fix-5-test-orders)
- [Fix 6: refunds](#fix-6-refunds)
- [Fix 7: cancelled orders](#fix-7-cancelled-orders)
- [Checks on the numbers](#checks-on-the-numbers)
- [Costs and margin](#costs-and-margin)
- [Output files](#output-files)
- [Decisions](#decisions)
- [What cleaning changed](#what-cleaning-changed)

</details>

## Approach

- **SQL in a notebook.** DuckDB runs the queries. pandas only displays results, and matplotlib draws the charts.
- **Raw files are only read.** Every column is loaded as text, so nothing is converted before it has been checked.
- **Check, fix, confirm.** Each problem is measured first, fixed in a new table, then checked again. The final allocation reconciles the order table to the independent store calendar before export.

## Definitions

These come from [`questions.md`](../questions.md) and [`cost_sheet.json`](../Data/cost_sheet.json).

| Term | Meaning |
|---|---|
| Night | Ordered from 00:00 to 04:00 IST. Everything else is day |
| Since launch | Ordered on or after 28 September 2026, 00:00 IST |
| Net GMV | GMV minus refunds |
| Net revenue | 22% of (GMV minus discount), plus the delivery fee |
| Night store cost | ₹2,300 per night store per night since launch, shared by that store's orders that night |
| Contribution margin | Net revenue minus rider cost, ₹7 packaging and the night store cost share |

## Raw files

| File | Rows | Holds |
|---|---|---|
| `orders.csv` | 340,249 | Orders, cancellations and refunds: IDs, city, time, source system, status, amounts, promo code, promised and delivered minutes, test flag |
| `customers.csv` | 42,000 | Customer ID, city, signup date |
| `experiment_assignment.csv` | 42,000 | Customer ID, group (`free_delivery` or `control`), assignment date |
| `stores.csv` | 28 | Store ID, city, whether it opens at night |
| `riders.csv` | 240 | Rider ID, city |
| `cost_rider_by_hour.csv` | 24 | Rider cost per order for each hour: ₹58 for hours 0 to 3, ₹42 for hours 4, 5, 22 and 23, ₹34 for the rest |
| `cost_sheet.json` | | 22% margin on goods, ₹7 packaging, ₹2,300 night store cost |

**Blank values (1.5):** only two columns of `orders.csv` have any. `promo_code` is blank on 280,899 rows (82.56%), where no promo was used. `delivered_minutes` is blank on 18,921 rows, which are exactly the cancelled and refunded ones.

## Path from raw to clean

| Step | Fix | Rows before | Rows removed | Rows after | Values changed |
|---|---|---|---|---|---|
| 1 | City names unified | 340,249 | 0 | 340,249 | 102,359 |
| 2 | Blank promo code labelled `NO_PROMO` | 340,249 | 0 | 340,249 | 280,899 |
| 3 | `legacy_pos` times converted to IST | 340,249 | 0 | 340,249 | 102,224 |
| 4 | Repeated rows removed | 340,249 | 3,702 | 336,547 | 0 |
| 5 | Test orders removed | 336,547 | 900 | 335,647 | 0 |
| 6 | Refund rows moved onto their orders | 335,647 | 10,005 | 325,642 | 0 |
| 7 | Cancelled orders left out | 325,642 | 8,661 | 316,981 | 0 |

The same figures are saved in [`data_quality.csv`](../Output/data_quality.csv).

| Table | Built from | Rows | What is new |
|---|---|---|---|
| `orders` | `orders.csv` | 340,249 | Raw, every column as text |
| `orders_names` | `orders` | 340,249 | Four city names, `NO_PROMO` |
| `orders_times` | `orders_names` | 340,249 | One time column in IST |
| `orders_unique` | `orders_times` | 336,547 | One row per order ID |
| `orders_no_test` | `orders_unique` | 335,647 | Test orders removed |
| `refunds` | `orders_no_test` | 10,005 | One positive amount per refunded order |
| `orders_clean` | `orders_no_test`, `refunds` | 316,981 | Delivered orders with their refund |
| `orders_export` | `orders_clean`, experiment, stores, costs | 316,981 | Costs and contribution margin |
| `experiment_users` | experiment, customers, `orders_export` | 42,000 | One row per customer |

> The table `orders_clean` has no cost columns. The file `Output/orders_clean.csv` is written from `orders_export`, which has them.

## Fix 1: city names

**Problem (2.2).** `city` holds 13 spellings. They differ in capitals (`mumbai`), a space at the end (`"bengaluru "`), or name (`Bombay`, `Bangalore`, `BLR`, `Gurgaon`, `Hyd`).

**Evidence (2.3).** Each spelling was compared with the city of the store that took the order. Every spelling appears under exactly one store city, so the 13 spellings stand for four cities and no guess was needed.

**Fix (2.5).** 102,359 values were rewritten. The same query handles promo codes.

```sql
CREATE OR REPLACE TABLE orders_names AS
SELECT * REPLACE (
    CASE lower(trim(city))
        WHEN 'bengaluru' THEN 'Bengaluru'  WHEN 'bangalore' THEN 'Bengaluru'  WHEN 'blr' THEN 'Bengaluru'
        WHEN 'mumbai'    THEN 'Mumbai'     WHEN 'bombay'    THEN 'Mumbai'
        WHEN 'gurugram'  THEN 'Gurugram'   WHEN 'gurgaon'   THEN 'Gurugram'
        WHEN 'hyderabad' THEN 'Hyderabad'  WHEN 'hyd'       THEN 'Hyderabad'
    END AS city,
    COALESCE(promo_code, 'NO_PROMO') AS promo_code
)
FROM orders;
```

**Confirmed (2.6).** Four city names remain, the row count is unchanged, and every city matches the city of its store.

## Fix 2: promo codes

A blank `promo_code` means no promo was used, but it would show as an empty label in a chart. The query above labels all 280,899 blanks `NO_PROMO`. The two real codes, `SAVE15` and `NIGHT15`, were already consistent.

## Fix 3: time zones

This is the fix with the largest effect, because the time decides whether an order is a night order.

**Problem (3.1).** `app` writes `2026-11-10 18:02:19`. `legacy_pos` writes `2026-08-24T13:17:47Z`, where `Z` means UTC. All 102,224 `legacy_pos` rows are in UTC (question 11).

**Evidence (3.2 and 3.3).** The `app` times do not name a zone. But 1,547 order IDs (1,497 orders and 50 refunds) were recorded by both systems, so their times can be compared. **All 1,547 are exactly 330 minutes apart**, which is the gap between IST and UTC. So `app` times are IST.

**What was at stake (3.4 and 3.5).** Read as written, 17,710 `legacy_pos` rows would land in the wrong day or night group and 10,423 on the wrong date. As written, `legacy_pos` seems to peak at 14:00. After conversion it peaks at 19:00, the same hour as `app`.

**Fix (3.6).** Every `legacy_pos` time moves forward 330 minutes, not only those of the shared orders.

```sql
CREATE OR REPLACE TABLE orders_times AS
SELECT * EXCLUDE (created_at),
       CASE WHEN source_system = 'legacy_pos'
            THEN try_strptime(created_at, '%Y-%m-%dT%H:%M:%SZ') + INTERVAL 330 MINUTE
            ELSE try_strptime(created_at, '%Y-%m-%d %H:%M:%S')
       END AS created_at_ist
FROM orders_names;
```

**Confirmed (3.7).** Every time could be read, no row was lost, and all shared orders now show the same time in both rows. Orders run from 3 August to 22 November 2026.

## Checks on the other files

Step 4 found nothing to fix, apart from the test customer.

| Check | Result | Section |
|---|---|---|
| IDs unique in their own table | Yes, so joins cannot multiply rows | 4.1 |
| Store and rider IDs found | All of them | 4.2 |
| Customer IDs found | 917 rows are not, and all belong to `C_TEST_QA` | 4.2, 4.3 |
| Cities agree across order, customer, store and rider | On every matched row | 4.4 |
| Customers with no order rows | 1,598 (839 control, 759 free delivery). They still count in question 12 | 4.5 |
| Blanks and repeated rows | None | 4.6 |
| Signup dates | None is later than the customer's first order | 4.7 |
| Experiment groups | 20,902 control and 21,098 free delivery, all assigned on 28 September | 4.7 |
| Night orders and night stores | Every night order comes from one of the 16 night stores, none before launch | 4.8 |
| Rider cost | One value for each of the 24 hours | 4.9 |
| Stray spaces and odd IDs | None | 4.10 |

## Fix 4: repeated rows

**Problem (5.1).** 340,249 rows hold 336,547 order IDs, so 3,702 rows are extra. No ID appears more than twice.

**Evidence (5.2 to 5.4).** Only 1,133 of the pairs are exact copies. The rest differ in city spelling (1,022), time text (775) or both (772). So removing exact copies from the raw file would have missed 2,569 of them. Once city and time are standard, the two rows of every pair agree on everything except `source_system`. This is why repeats are removed after fixes 1 and 3.

Of the repeats, 1,547 were recorded once by each system and 2,155 twice by the same system.

**Fix (5.7).** One row is kept for each order ID. Where both systems hold the order, the `app` row is kept.

```sql
CREATE OR REPLACE TABLE orders_unique AS
SELECT *
FROM orders_times
QUALIFY ROW_NUMBER() OVER (PARTITION BY order_id ORDER BY source_system) = 1;
```

**Confirmed (5.8).** No order ID repeats. The standardised data holds 336,547 different rows when `source_system` is ignored, so only true copies were removed. The 3,702 (question 10) cover every status. Delivered orders alone would give 3,477.

## Fix 5: test orders

**Evidence (4.3).** The test flag, the customer `C_TEST_QA` and a GMV of ₹1 always occur together, and no real order has any of the three.

**Fix (5.9).** The raw file has 917 test rows. 17 of them were repeats that were already gone, and the other 900 are removed here.

```sql
CREATE OR REPLACE TABLE orders_no_test AS
SELECT *
FROM orders_unique
WHERE is_test = 'False';
```

**Confirmed (5.10).** No test customer, ₹1 order or unknown customer remains.

## Fix 6: refunds

**Problem (1.4 and 5.5).** Refunds are separate rows with a negative GMV. A refund's ID is the order ID with `-R` added, so the two do not match as written. Without the `-R`, all 10,005 refunds find a delivered order.

**Why the order's own time is used (5.6).** Every refund is dated exactly 6 hours after its order. Using the refund's time would put 4,303 refunds in the wrong day or night group, 3,845 on another date and 33 on the other side of the launch.

**Fix (5.11).** Each refund becomes a positive `refund_amount` on its own order.

```sql
CREATE OR REPLACE TABLE refunds AS
SELECT regexp_replace(order_id, '-R$', '') AS order_id,
       -CAST(gmv AS DOUBLE)                AS refund_amount,
       created_at_ist                      AS refunded_at_ist
FROM orders_no_test
WHERE status = 'REFUNDED';

CREATE OR REPLACE TABLE orders_clean AS
SELECT o.*, COALESCE(r.refund_amount, 0) AS refund_amount
FROM orders_no_test o
LEFT JOIN refunds r USING (order_id)
WHERE o.status = 'DELIVERED';
```

**Confirmed (5.12).** All 10,005 refunds found their order, and their total is ₹3,374,553.45 before and after linking.

## Fix 7: cancelled orders

The questions ask about delivered orders, so the 8,661 cancelled orders are left out. The query above does this with `status = 'DELIVERED'`. That leaves **316,981 delivered orders** (question 1).

## Checks on the numbers

Step 6 looked for values that make no sense in the clean orders and found none.

| Check | Result | Section |
|---|---|---|
| Ranges | GMV ₹53.51 to ₹4,088.40, median ₹511.17. No negative or zero order. Delivery takes 4 to 27 minutes | 6.1 |
| Large orders | 430 orders above ₹2,000 look like big baskets, so they are kept | 6.1 |
| Discounts | Both codes take 15% off, up to ₹75. `SAVE15` is used only by day, `NIGHT15` only at night | 6.2 |
| Delivery fees | ₹15 by day. At night ₹25 for control and ₹0 for free delivery, with no exceptions, so the experiment ran as designed | 6.3 |
| Promised minutes | 10 by day and 15 at night | 6.4 |
| Fast deliveries | Day deliveries spike at 4 minutes, the lowest value, which looks like a recording floor. It does not affect the on-time rate | 6.4 |

## Costs and margin

Section 7.1 adds the time columns, experiment group, costs and margin. `{MARGIN}`, `{PACKAGING}` and `{STORE_NIGHT}` are read from `cost_sheet.json`: 0.22, 7 and 2,300.

```sql
CREATE OR REPLACE TABLE orders_export AS
WITH base AS (
    SELECT o.order_id, o.customer_id, o.store_id, o.rider_id, o.city,
           o.created_at_ist,
           CAST(o.created_at_ist AS DATE)                                   AS order_date,
           CAST(date_trunc('week', o.created_at_ist) AS DATE)               AS week_start,
           date_diff('day', DATE '2026-08-03', CAST(o.created_at_ist AS DATE)) // 7 + 1 AS week_no,
           hour(o.created_at_ist)                                           AS order_hour,
           CASE WHEN hour(o.created_at_ist) < 4 THEN 'Night' ELSE 'Day' END AS day_part,
           CASE WHEN o.created_at_ist >= TIMESTAMP '2026-09-28'
                THEN 'Since launch' ELSE 'Before launch' END                AS period,
           e.experiment_group,
           o.promo_code,
           CAST(o.promised_minutes AS INTEGER)                              AS promised_minutes,
           CAST(o.delivered_minutes AS DOUBLE)                              AS delivered_minutes,
           (CAST(o.delivered_minutes AS DOUBLE) <= CAST(o.promised_minutes AS INTEGER))::INTEGER AS is_on_time,
           CAST(o.gmv AS DOUBLE)                                            AS gmv,
           CAST(o.discount AS DOUBLE)                                       AS discount,
           CAST(o.delivery_fee AS DOUBLE)                                   AS delivery_fee,
           o.refund_amount,
           CAST(r.rider_cost_per_order AS DOUBLE)                           AS rider_cost,
           s.night_enabled
    FROM orders_clean o
    JOIN experiment_assignment e ON e.customer_id = o.customer_id
    JOIN stores s                ON s.store_id = o.store_id
    JOIN cost_rider_by_hour r    ON CAST(r.hour AS INTEGER) = hour(o.created_at_ist)
),
costed AS (
    SELECT * EXCLUDE (night_enabled),
           gmv - refund_amount                                   AS net_gmv,
           {MARGIN} * (gmv - discount) + delivery_fee            AS net_revenue,
           {PACKAGING}                                           AS packaging_cost,
           CASE WHEN day_part = 'Night' AND period = 'Since launch'
                THEN COUNT(*) OVER (PARTITION BY store_id, order_date, day_part)
                ELSE 0 END                                       AS store_night_orders,
           CASE WHEN day_part = 'Night' AND period = 'Since launch' AND night_enabled = 'True'
                THEN {STORE_NIGHT} / COUNT(*) OVER (PARTITION BY store_id, order_date, day_part)
                ELSE 0 END                                       AS store_cost_share
    FROM base
)
SELECT *,
       net_revenue - rider_cost - packaging_cost - store_cost_share AS contribution_margin
FROM costed;
```

**How the night store cost is shared.** A store open for a night costs ₹2,300 however many orders arrive, so each order carries ₹2,300 divided by that store's orders that night.

**Store-nights with no orders.** These would cost money with no order to carry it. 16 night stores over 56 nights make 896 store-nights, and all 896 had orders. So the full ₹2,060,800 sits on orders and nothing is missed.

**Refunds are not subtracted from the margin**, because the cost sheet does not subtract them. With refunds taken off, the night margin is −₹34.44 per order instead of −₹21.52, and the day margin ₹86.76 instead of ₹97.17.

The calendar starts with every enabled store and each date from 28 September through 22 November, independently of orders. A left join retains nights with no deliveries. For per-order reporting any idle charges are spread over the same city’s night orders for this period. A city with no orders at all stops the export for separate reporting. No reallocation was needed here.

Before export, assertions check unique order IDs, timestamps, unmatched refunds, assigned-user totals, fixed charges and the row reconciliation. The [verification script](../verify.py) rebuilds delivered orders from raw timestamps and store dimensions and compares individual records.

## Output files

### [`store_nights.csv`](../Output/store_nights.csv) · 896 scheduled store-nights

Each row gives the city, store ID, date, delivered order count, scheduled fixed cost and the part of that cost incurred on an empty night.

### `orders_clean.csv`: one row per delivered order (316,981)

| Column | Meaning |
|---|---|
| `order_id`, `customer_id`, `store_id`, `rider_id` | IDs |
| `city` | Bengaluru, Mumbai, Gurugram or Hyderabad |
| `created_at_ist` | When the order was placed, in IST |
| `order_date`, `order_hour` | Date and hour (0 to 23) of that time |
| `week_start`, `week_no` | Monday of the week, and its number. Week 1 starts on 3 August 2026, so the launch is week 9 |
| `day_part` | `Night` for hours 0 to 3, otherwise `Day` |
| `period` | `Since launch` from 28 September 2026, otherwise `Before launch` |
| `experiment_group` | `free_delivery` or `control` |
| `promo_code` | `SAVE15`, `NIGHT15` or `NO_PROMO` |
| `promised_minutes`, `delivered_minutes` | The promise and the actual time |
| `is_on_time` | 1 when delivered within the promise, otherwise 0 |
| `gmv`, `discount`, `delivery_fee` | In rupees |
| `refund_amount` | Refunded value, 0 when there was no refund |
| `rider_cost` | Rider cost for that hour |
| `net_gmv` | `gmv` − `refund_amount` |
| `net_revenue` | 0.22 × (`gmv` − `discount`) + `delivery_fee` |
| `packaging_cost` | ₹7 |
| `store_night_orders` | For night orders since launch, that store's orders that night. Otherwise 0 |
| `store_cost_share` | For night orders since launch, ₹2,300 ÷ `store_night_orders`. Otherwise 0 |
| `contribution_margin` | `net_revenue` − `rider_cost` − `packaging_cost` − `store_cost_share` |

### `experiment_users.csv`: one row per customer in the experiment (42,000)

It starts from the assignment list, so customers who never ordered stay in with zeros.

```sql
CREATE OR REPLACE TABLE experiment_users AS
SELECT a.customer_id,
       a.experiment_group,
       c.city                        AS home_city,
       CAST(c.signup_date AS DATE)   AS signup_date,
       COUNT(o.order_id) FILTER (WHERE o.period = 'Before launch')                          AS orders_before_launch,
       COUNT(o.order_id) FILTER (WHERE o.period = 'Since launch' AND o.day_part = 'Day')    AS day_orders_since_launch,
       COUNT(o.order_id) FILTER (WHERE o.period = 'Since launch' AND o.day_part = 'Night')  AS night_orders_since_launch,
       ROUND(COALESCE(SUM(o.gmv) FILTER (WHERE o.period = 'Since launch' AND o.day_part = 'Night'), 0), 2)
                                                                                            AS night_gmv,
       ROUND(COALESCE(SUM(o.net_revenue - o.rider_cost - o.packaging_cost)
                FILTER (WHERE o.period = 'Since launch' AND o.day_part = 'Night'), 0), 4)       AS night_margin_before_store_cost
FROM experiment_assignment a
LEFT JOIN customers c     ON c.customer_id = a.customer_id
LEFT JOIN orders_export o ON o.customer_id = a.customer_id
GROUP BY ALL;
```

| Column | Meaning |
|---|---|
| `customer_id`, `experiment_group` | The customer and their group |
| `home_city`, `signup_date` | From `customers.csv` |
| `orders_before_launch`, `day_orders_since_launch`, `night_orders_since_launch` | Delivered orders |
| `night_gmv` | GMV of night orders since launch |
| `night_margin_before_store_cost` | Net revenue minus rider cost and packaging on those orders |

### `data_quality.csv`: one row per fix (7)

`step`, `fix`, `rows_before`, `rows_removed`, `rows_after`, `values_changed`.

### `answer_table.csv`: one row per question (12)

`question_no`, `question`, `answer`, `note`, `query`. It is written by notebook 2.

**Confirmed (7.4).** The files were read back with the expected row counts, and the customers in `experiment_users.csv` account for all 316,981 orders.

### Where each raw file went

| Raw file | Where it is used |
|---|---|
| `orders.csv` | `orders_clean.csv` |
| `customers.csv` | `home_city` and `signup_date` in `experiment_users.csv` |
| `experiment_assignment.csv` | `experiment_group` in both files |
| `stores.csv` | Decides which stores carry the night store cost |
| `riders.csv` | Checks only. It adds no new information |
| `cost_rider_by_hour.csv` | `rider_cost` |
| `cost_sheet.json` | `net_revenue`, `packaging_cost`, `store_cost_share` |

## Decisions

| Decision | Reason |
|---|---|
| Repeats are removed after city and time are standardised | Otherwise 2,569 of the 3,702 would look different and stay in |
| Test orders are removed after repeats | So the duplicate count covers every row |
| The `app` row is kept when both systems hold an order | The two agree once standardised, so this only fixes which one stays |
| A refund takes its order's time and city | Its own time is 6 hours later and would misplace it |
| A blank promo code means no promo | None of those orders has a discount |
| Orders above ₹2,000 are kept | They look like large baskets, not errors |
| Margin leaves refunds in | It follows the cost sheet. Both versions are shown for question 6 |

## What cleaning changed

The left column treats every delivered raw row as an order and reads every time as written.

| Figure | Raw | Clean |
|---|---|---|
| City spellings | 13 | 4 |
| Delivered orders | 321,328 | 316,981 |
| Night orders before launch, when there was no night delivery | 3,490 | 0 |
| Night share of orders since launch | 13.73% | 16.89% |
| Average night order | ₹488.10 | ₹475.08 |
| Night repeat rate | 58.65% | 85.72% |
| Free delivery lift | +13.42% | +14.85% |

The time zone fix matters most. Applied alone, it already moves the night repeat rate from 58.65% to 85.83%.

---

[← README](../README.md) · [Analysis →](2_analysis.md)
