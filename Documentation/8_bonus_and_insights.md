[Home](../README.md) · [1. Data preparation](1_data_preparation.md) · [2. Analysis](2_analysis.md) · [3. Measures](3_measures.md) · [4. Dashboard pages](4_dashboard_pages.md) · [5. Experiment and decision](5_experiment_and_decision.md) · [6. CFO memo](6_cfo_memo.md) · [7. AI judgment](7_ai_judgment.md) · **8. Bonus and insights**

# 8. Bonus questions and further insights

The three bonus items of the brief, worked out in full, and what else the data shows about night delivery. The work is in [notebook 4](../Notebooks/04_bonus.ipynb) and on the [Bonus pages](4_dashboard_pages.md#day-orders) of the dashboard.

> **In short.** We found no clear daytime increase among night users, and four checks agree. The baseline projected 14,152 orders for the four weeks after 22 November, which would lose ₹332,795 as things are. The dashboard has a chat that answers questions about the data and shows SQL for measured results.

<details>
<summary><b>Contents</b></summary>

- [Do night users order more by day?](#do-night-users-order-more-by-day)
- [Four-week forecast](#four-week-forecast)
- [Ask the data](#ask-the-data)
- [Further insights](#further-insights)
- [What this does not show](#what-this-does-not-show)
- [Saved results](#saved-results)

</details>

## Do night users order more by day?

**No clear increase was detected.** The experiment estimates the effect of a waiver. Both arms had access to night delivery. The rollout itself had no control group.

Of the 42,000 customers in the experiment, 8,968 ordered at night at least once. If night delivery built a habit, they would also order more by day. Four checks look for that in different ways:

| Check | What was compared | Change in day orders per customer | 95% range |
|---|---|---|---|
| Before and after | Night customers against everyone else | −0.05 | −0.11 to +0.01 |
| How often | Customers with six or more night orders, before and after | +0.02 | −0.15 to +0.19 |
| First night order | Day orders a week, before and from the first night order | +0.000 | −0.007 to +0.008 |
| The experiment | Free night delivery against paying ₹25, split at random | +0.03 | −0.03 to +0.09 |

Every range includes zero. The experiment is the strongest check, because chance alone decided who got free delivery. In the other three, customers chose for themselves whether to order at night, so they show a pattern, not a cause.

**Before and after, in numbers**

| Customers | Day orders, eight weeks before | Day orders, eight weeks since |
|---|---|---|
| Night customers (8,968) | 3.45 | 3.44 |
| Everyone else (33,032) | 3.40 | 3.44 |

**By city.** Compared with everyone else in the same city, the change is +0.01 in Bengaluru, −0.07 in Mumbai, −0.12 in Gurugram and −0.07 in Hyderabad. No city shows a clear change.

**Could day orders pay for the night?** The observed changes fall short. A day order earns ₹97.17, which gives the number of extra day orders each customer would have to place in eight weeks:

| To pay for | Extra day orders needed, each | Seen | Upper 95% confidence limit |
|---|---|---|---|
| The ₹631,513 network loss per night user after allocation | 0.72 | −0.05 | 0.01 |
| Free delivery per assigned customer | 0.13 | +0.03 | 0.09 |

The weekly first-purchase comparison has a different window. The two eight-week thresholds above refer to different customer populations. Confidence limits describe uncertainty rather than a maximum possible effect.

![Day orders page of the dashboard](screenshots/6_day_orders.png)

## Four-week forecast

**14,152 projected night orders from 23 November to 20 December 2026, between 13,140 and 15,164, if nothing changes.**

| City | Orders in four weeks | Historical error range | Orders per store a night | Needed to break even |
|---|---|---|---|---|
| Bengaluru | 4,892 | 4,300 to 5,484 | 43.7 | 47.0 |
| Mumbai | 4,444 | 4,148 to 4,740 | 39.7 | 46.5 |
| Gurugram | 2,476 | 2,264 to 2,688 | 22.1 | 48.0 |
| Hyderabad | 2,340 | 2,156 to 2,524 | 20.9 | 44.8 |

The forecast origin is 22 November 2026. The report was prepared on 26 December with no access to subsequent actuals.

### How the method was chosen

Five simple methods each forecast weeks that had already happened, up to four weeks ahead:

| Method | Average error | Largest error |
|---|---|---|
| Same as last week | **2.63%** | 7.15% |
| Average of last 2 weeks | 2.97% | 6.80% |
| Smoothed level | 3.67% | 8.07% |
| Average of last 4 weeks | 4.54% | 8.38% |
| Straight-line trend | 5.19% | 11.18% |

Repeating the last week had the smallest mean absolute percentage error across the five methods. Weekdays make no clear difference (p = 0.63).

**Each city has its own range**, equal to its largest error on past weeks: 12.10% in Bengaluru, 6.69% in Mumbai, 8.54% in Gurugram and 7.89% in Hyderabad. One range for all would have looked too certain, because single cities move more than the total.

| Weeks ahead | Origins | Baseline mean absolute percentage error |
|---:|---:|---:|
| 1 | 5 | 2.52% |
| 2 | 4 | 3.22% |
| 3 | 3 | 1.48% |
| 4 | 2 | 3.45% |

The forecast windows overlap and also informed model selection. The stress range applies the largest observed error to weekly demand. It has no guaranteed coverage. Only two forecasts reached a four-week horizon.

### Does the full four-week total hold up?

| Forecast origin | Weeks evaluated | Predicted | Actual | Forecast minus actual | Absolute error |
|---|---|---:|---:|---:|---:|
| Week 11 | 12–15 | 15,164 | 14,302 | +862 | 6.03% |
| Week 12 | 13–16 | 14,240 | 14,280 | −40 | 0.28% |

The mean absolute percentage error on the two [complete network totals](../Output/forecast_totals.csv) was 3.15%. The 2.63% figure scores individual weeks across horizons, and 3.45% scores the fourth week alone. The totals share three weeks, so they provide limited evidence. No post-cutoff data validates the fee or store changes.

### What one store should plan for

| Store in | Expected orders | Quiet night | Busy night | 00:00 | 01:00 | 02:00 | 03:00 |
|---|---|---|---|---|---|---|---|
| Bengaluru | 43.7 | 33 | 55 | 18.3 | 13.1 | 7.9 | 4.4 |
| Mumbai | 39.7 | 30 | 50 | 16.6 | 11.9 | 7.2 | 4.0 |
| Gurugram | 22.1 | 15 | 30 | 9.3 | 6.6 | 4.0 | 2.2 |
| Hyderabad | 20.9 | 14 | 29 | 8.7 | 6.3 | 3.8 | 2.1 |

The quiet to busy range is meant to cover nine nights in ten. It held in 91.7% of 1,568 checks on past store nights.

### What each plan would earn

| Plan | Night orders | Night margin in four weeks | Bengaluru | Mumbai | Gurugram | Hyderabad |
|---|---|---|---|---|---|---|
| As it is now | 14,152 | −₹332,795 | −₹18,408 | −₹37,900 | −₹138,953 | −₹137,534 |
| ₹25 fee for everyone | 13,645 | −₹180,430 | +₹35,571 | +₹10,502 | −₹117,528 | −₹108,975 |
| ₹25 fee, two stores each in Gurugram and Hyderabad | 13,645 | **+₹77,170** | +₹35,571 | +₹10,502 | +₹11,272 | +₹19,825 |

The fee rows follow customers who already paid ₹25 in the last four weeks, so they assume that customers who lose free delivery will order the same way. The last row assumes no orders are lost when stores close, which nobody has tested. That is why the [recommendation](6_cfo_memo.md) is a four-week test. With the fee, Bengaluru stays just above zero, at ₹111, even with the fewest orders in its range. Mumbai's range includes a small loss. These ranges cover the number of orders, not what each order earns.

### How much demand must stay?

At the forecast’s earnings per retained order the two stores need **92.0%** of Gurugram demand and **86.7%** of Hyderabad demand. The historical estimates of 89% and 85% use all eight weeks. The forecast uses recent paid-group economics and week 16 demand. Only the pilot cities lose orders below. Their fixed bills stay at ₹128,800 each. Figures use the published city estimates rounded to rupees.

| Orders retained | Gurugram | Hyderabad | Four-city margin |
|---:|---:|---:|---:|
| 100% | +₹11,272 | +₹19,825 | +₹77,170 |
| 95% | +₹4,268 | +₹12,394 | +₹62,735 |
| 90% | −₹2,735 | +₹4,963 | +₹48,300 |
| 85% | −₹9,739 | −₹2,469 | +₹33,865 |
| 80% | −₹16,742 | −₹9,900 | +₹19,431 |

### Budget for the alternating pilot

Under the [matched-weekday schedule](5_experiment_and_decision.md#refund-liability-and-pilot-design), two stores operate for 14 nights in each test city, with four stores on the other 14. Bengaluru and Mumbai keep four. This costs 392 store-nights × ₹2,300 = ₹901,600 across the network.

| Four-week network margin at ₹25 | Full retention | 90% retention on two-store nights |
|---|---:|---:|
| All 16 stores | −₹180,430 | −₹180,430 |
| Alternating pilot | **−₹51,630** | **−₹66,065** |
| Continuous 12-store operation | +₹77,170 | +₹48,300 |

The [pilot budget](../Output/pilot_budget.csv) saves ₹128,800 versus keeping all 16 stores at full demand. The [sensitivity table](../Output/pilot_sensitivity.csv) puts half of each test city's expected fee-plan demand on reduced-coverage dates. It holds earnings per retained order fixed and excludes extra switching and refund costs.

### Why require 38 orders?

The 38-order rule provides a safety buffer above break-even. Count only the 14 two-store nights, so each city needs 1,064 orders across 28 store-nights. Compare each city against its own four-store nights. Require positive realized contribution after agreed refunds, an improvement over matched nights and compliance with the proposed service limits.

| City | Financial break-even retention | Retention for 38 orders | Orders per store at 90% |
|---|---:|---:|---:|
| Gurugram | 92.0% | 93.3% | 36.7 |
| Hyderabad | 86.7% | 91.8% | 37.3 |

At 90% retention Hyderabad remains profitable during continuous consolidation. Both cities would miss the [operating minimum](../Output/pilot_thresholds.csv).

![Forecast page of the dashboard](screenshots/7_forecast.png)

## Ask the data

The dashboard has a chat. A question typed in everyday words returns an answer in a sentence, a chart, and the SQL query behind it.

![Ask the data page of the dashboard](screenshots/8_ask_the_data.png)

- **It keeps the thread.** After "Which city loses the most money at night?", the follow-ups "why?", "without Hyderabad" or "in total, by week" work on their own.
- **It knows more than the orders.** It also answers from the forecast, the experiment, the data cleaning and the recommendation.
- **It says no.** Questions the data cannot answer, such as orders in a city Zippto does not serve, are turned down with a reason.
- **It uses no AI model.** Words are matched to a query, so the same wording and conversation context produce the same query, queries run on the dashboard server without an external model or API key. [Document 3](3_measures.md#ask-the-data) explains how.

### How it was tested

[`check_ask.py`](../check_ask.py) runs 291 checks, including 212 SQL comparisons and 79 checks of intent, result availability or rejection. All 291 pass.

That list was also used to improve the chat, so a fairer check was needed. A separate set of 38 questions was written after the chat was finished:

| First try on 38 new questions | Questions |
|---|---|
| Right | 29 |
| Turned down as not understood | 5 |
| Answered a nearby question, such as orders per customer instead of total orders | 4 |

Those nine were then fixed and added to the list. New wordings will still go wrong sometimes. Measured answers name the metric, flag unrecognized words where possible and display the query.

A [second targeted suite](../check_extra.py) passed 19 of 36 on first use and 36 after correction. It covers aggregation, combined cost adjustments, cities, hours, repeat rates and follow-ups. These checks now form part of development. A [third suite](../check_finance.py) adds 57 checks for revenue, refunds, store plans, retention, scope and follow-ups. In total the three suites run 384 known cases. They do not estimate accuracy on arbitrary new wording. Separately, [the Streamlit checks](../verify.py) submit all 12 full questions from the answer table and inspect the newest reply for the relevant figures.

## Further insights

| Finding | Evidence | What it means |
|---|---|---|
| **The smallest baskets lose money on their own** | 3,406 night orders (11.6%) were under ₹250. Each loses ₹9.64 before the store is paid for, ₹32,849 in eight weeks | More of these orders make the loss bigger. Without a promo code, a basket needs about ₹295 to cover rider and packaging with free delivery, and ₹182 with the fee |
| **Observed baskets were similar with and without NIGHT15** | NIGHT15 is used on 18.1% of night orders. The average basket is ₹472.33 with it and ₹475.68 without | Discounts reduced booked margin by ₹69,977 in eight weeks. It should be tested the way free delivery was |
| **Similar repeat rates after late and on-time first orders** | 91.09% ordered at night again after a late first order, 91.27% after one on time (p = 0.87) | Faster delivery may help in other ways, but this data does not show that it brings people back |
| **Night is mostly the first two hours** | 71.8% of night orders come before 02:00 | Most riders are needed early in the night. Closing early saves nothing, because the store is paid for the whole night |
| **Night only looks more punctual** | 80.31% on time against 66.58% by day, but only 28.35% arrive within the 10 minutes promised by day | The two rates should not be compared directly |
| **Volume decides which stores lose money** | Before the store cost, a night order earns ₹45.76 to ₹50.70 in every store | Only 1 of the 16 stores earns money at night, because the others share the cost over too few orders |
| **Night orders are refunded more** | 4.62% of night orders, against 2.99% by day | Late orders are refunded no more than on-time ones, and the cause remains unknown |

Customers chose for themselves whether to use the promo code, so the comparison does not show how many would have ordered without it.

![Insights page of the dashboard](screenshots/9_insights.png)

## What this does not show

- **Longer habits.** Eight weeks is short. A habit that takes months to form would not appear.
- **Festivals and price changes.** The forecast repeats the last known week and knows nothing about what is coming.
- **What closing stores does to orders.** No store has closed yet.

## Saved results

| File in `Output/` | One row per | Used by the dashboard for |
|---|---|---|
| `night_forecast.csv` | Forecast week and city, and one row a week for all cities | Forecast, Ask the data |
| `forecast_methods.csv` | Forecasting method, with its errors on past weeks | Forecast |
| `store_night_plan.csv` | Baseline city, with hourly and quiet-to-busy estimates | Baseline reference |
| `store_scenarios.csv` | Plan and city, with store counts, hourly volume and Poisson limits | Forecast |
| `pilot_budget.csv` | City, operating nights and costs by schedule | Decision, Ask the data |
| `pilot_thresholds.csv` | Test city and continuation thresholds | Decision |
| `pilot_sensitivity.csv` | Retention on two-store nights by schedule | Forecast, Ask the data |
| `forecast_totals.csv` | City or network and forecast origin | Forecast |
| `forecast_horizons.csv` | Method and horizon with number of origins | Forecast |
| `retention_sensitivity.csv` | Share of demand retained | Forecast |
| `forecast_plans.csv` | Plan and city, with orders, break-even and margin | Forecast, Ask the data |

---

[← AI judgment](7_ai_judgment.md) · [README →](../README.md)
