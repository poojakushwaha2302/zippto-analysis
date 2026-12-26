[Home](../README.md) · [1. Data preparation](1_data_preparation.md) · [2. Analysis](2_analysis.md) · [3. Measures](3_measures.md) · **4. Dashboard pages** · [5. Experiment and decision](5_experiment_and_decision.md) · [6. CFO memo](6_cfo_memo.md) · [7. AI judgment](7_ai_judgment.md) · [8. Bonus and insights](8_bonus_and_insights.md)

# 4. Dashboard pages

What each page of the dashboard answers, what is on it, and what a click does. The numbers are explained in [document 3](3_measures.md).

> **In short.** Nine pages, with four filters shared by Overview and Drill-down. Most charts can be clicked to filter a page or open more detail.

<details>
<summary><b>Contents</b></summary>

- [How the pages fit together](#how-the-pages-fit-together)
- [Filters and clicks](#filters-and-clicks)
- [Overview](#overview)
- [Drill-down](#drill-down)
- [Experiment](#experiment)
- [Decision](#decision)
- [Day orders](#day-orders)
- [Forecast](#forecast)
- [Ask the data](#ask-the-data)
- [Insights](#insights)
- [The 12 answers](#the-12-answers)
- [Design](#design)
- [Files](#files)
- [Updating the data](#updating-the-data)

</details>

## How the pages fit together

| Page | Question it answers |
|---|---|
| Overview | Does night delivery pay, and where does the money go? |
| Drill-down | Which cities, stores and hours are behind the result? |
| Experiment | What did free night delivery change, and did it last? |
| Decision | What should happen next, city by city? |
| **Bonus:** Day orders | Do night users order more during the day too? |
| **Bonus:** Forecast | How many night orders were projected, and what would each plan earn? |
| **Bonus:** Ask the data | A supported question, typed in words |
| Insights | What else does the data show, beyond the 12 questions? |
| The 12 answers | The brief's questions, each with its query |

The menu stays open on a computer. On a phone it opens and closes, so it does not cover the page.

## Filters and clicks

- **Four filters** sit at the top right of Overview and Drill-down: city, hours, experiment group and weeks. A choice stays when the page changes, and **Reset** clears them all.
- **Charts are filters too.** On Overview, a click filters the whole page, and a second click on the same mark clears it. What was not chosen is faded, not hidden.
- **On the other pages**, a click opens more detail, such as the stores of a city or the orders of an hour.
- **Pointing at a mark** shows its exact numbers.

## Overview

![Overview page](screenshots/1_overview.png)

| Part | What it shows | A click |
|---|---|---|
| 24-hour banner | What each hour earns after all costs. Night hours fall below the line. The owl sits in the two hours without orders | Filters to that part of the day |
| Six cards | Orders, GMV, order value, margin per order, repeat rate and on-time rate, with night and day below | |
| Where the money goes | The average night order and day order as two bills, from basket to margin | |
| Margin by city and time of day | Average margin per order for each city and hour band | Filters to that city and time |
| Orders per week | Day and night orders | Filters to that week |
| Cost build-up | Per-order costs and revenue for each selected city and hour band | Expands the detailed table |
| Night against day | Margin, order value or on-time rate by week | Filters to that week |

## Drill-down

City, then store, then hour, then single orders. The repeat rate uses customers with at least two purchases inside each row and the active filters.

![Drill-down page, all cities](screenshots/2_drill_down.png)

| Part | What it shows | A click |
|---|---|---|
| Measure buttons | Margin per order, orders, GMV, average order value, repeat rate or on-time rate | Changes the bars |
| Bars | The chosen measure by city, or by store inside a city | Opens the city or the store |
| All measures | The same places side by side, with the night margin | |
| Night margin, store by store | One dot per store. A bigger dot has more night orders | Opens the store |

Inside a store, the bars show its hours. Clicking an hour lists the orders placed in it.

![Drill-down page, one store](screenshots/3_store.png)

## Experiment

![Experiment page](screenshots/4_experiment.png)

| Part | What it shows | A click |
|---|---|---|
| Four cards | The change in conversion, frequency, order value and margin, each with its p-value and 95% range | |
| Weekly lift | How the extra orders faded from +36.57% to −0.03% in eight weeks | Compares the two groups in that week |
| The full readout | Both groups, the difference, its range, and p-values before and after correction | |

## Decision

![Decision page](screenshots/5_decision.png)

| Part | What it shows | A click |
|---|---|---|
| Three cards | The recommendation: the fee, the cities to keep, the cities to test | |
| What the fee does to night margin | Each city as it was, and with the ₹25 fee for everyone | Moves the calculator to that city |
| The main risk is refunds | The same margin if Zippto pays every refund in full | Moves the calculator to that city |
| Refund exposure and pilot rules | Eight-week 12-store scenario at five refund shares | Opens the sensitivity table and proposed service limits |
| Four-week pilot budget | All-city and city margins for 16 stores, the alternating schedule and the 12-store rollout | Open “When to keep two stores” for demand thresholds |
| Store calculator | Margin, orders per store and orders needed, for a chosen number of stores and share of orders kept | |

[View the pilot budget and proposed service limits](screenshots/12_pilot_budget.png)

## Day orders

![Day orders page](screenshots/6_day_orders.png)

| Part | What it shows | A click |
|---|---|---|
| City buttons | All cities, or one | Changes the city comparisons. The payback card stays at network level |
| Three cards | Day orders before and after, night customers against others, and the experiment | |
| Day orders around the first night purchase | Day orders per week, lined up by each customer's first night order | Shows that week's numbers |
| Day orders by night order frequency | The change in day orders by number of night orders, with the 95% range | |
| The two groups move together | Day orders per customer each week, for night customers and everyone else | Opens that week in Overview |
| Could more day orders cover the loss? | Extra day orders needed, against the upper 95% confidence limit | |

## Forecast

![Forecast page](screenshots/7_forecast.png)

| Part | What it shows | A click |
|---|---|---|
| Plan buttons | As it is now, the ₹25 fee, or the fee and fewer stores | Updates the forecast, city cards and store estimates. Historical tests stay fixed |
| Night orders per week | Eight known weeks and four forecast weeks, with a range based on historical errors | Shows that week in the city cards |
| City cards | Orders, orders per store each night against break-even, and night margin | Shows that city in the charts |
| One night in a store | Expected orders by hour, and a quiet and a busy night | Compares the cities in that hour |
| Why this method | The average error of five methods on past weeks | |

For example, the two-store Gurugram plan projects 2,282 orders, or 40.8 per store-night. The historical comparison and backtests always use observed data. The retention table shows the impact on both schedules. Open [the cumulative check](screenshots/13_forecast_checks.png) to see four-week totals for the selected city or network.

![Gurugram under the two-store plan](screenshots/11_forecast_pilot.png)

## Ask the data

![Ask the data page](screenshots/8_ask_the_data.png)

Try “What was total net revenue at night?”, “Night GMV after refunds”, “Forecast for Gurugram with two stores” or “What if Zippto pays half the refunds?”. Measured answers show a result and SQL. When the selection is empty, the chat explains the limitation before offering another question.

| Part | What it does | A click |
|---|---|---|
| Six examples | Start the chat | Asks that question |
| A bar in an answer | One city, store, week or other part | Asks about that part only |
| Buttons below the last answer | Questions that make sense next | Asks that question |
| See the query | The SQL that gave the answer | Opens it |

A follow-up such as "and in Mumbai?", "by week" or "why?" keeps what was asked before. [Document 3](3_measures.md#ask-the-data) lists what the chat understands, and [document 8](8_bonus_and_insights.md#how-it-was-tested) how it was tested.

## Insights

![Insights page](screenshots/9_insights.png)

| Part | What it shows | A click |
|---|---|---|
| The smallest night baskets lose money on their own | What a night order earns before the store cost, by basket size | Shows that basket size in numbers |
| Observed baskets were similar with and without NIGHT15 | Night orders with and without NIGHT15 | |
| Night only looks more punctual | The share delivered within any number of minutes, set by a slider | Sets the number of minutes |
| Volume decides which stores lose money | Orders per night against margin, one dot per store | Opens the store in Drill-down |
| Six short findings | Smaller baskets, refunds, new customers, late first orders, the first two hours, and day orders | |

## The 12 answers

![The 12 answers page](screenshots/10_answers.png)

The 12 questions of the brief with their answers. Opening one shows its query.

## Design

| Colour | Used for |
|---|---|
| `#8EBD54` light green | Day |
| `#34613B` dark green | Night |
| `#FCAD48` orange | Losses, and the forecast |
| `#0B2F2B` near-black green | Main text and numbers |
| `#5F746D` grey green | Notes and axis labels |

Chart labels request Urbanist with system sans-serif fallbacks. Interface controls use the Streamlit theme. The banner runs from night to daylight, and the pale picture in each card comes alive when it is pointed at. Movement in the cards and the owl is switched off for people whose system asks for reduced motion.

## Files

| File in `Dashboard/` | What it does |
|---|---|
| `app.py` | Starts the dashboard and lists the pages |
| `data.py` | Loads the clean files, draws the filters and turns them into SQL |
| `look.py` | Colours, cards, tables, chart styles and clicks |
| `ask.py` | Turns a typed question into a query. The three chat suites and `verify.py` test its SQL and visible results |
| `views/` | One file per page |
| `images/` | The logo and the owl |
| `requirements.txt` | The four packages it needs |

## Updating the data

1. For a new dataset, update the v1.1 date window, cost assumptions, expected counts and regression benchmarks before replacing the inputs in `Data/`.
2. Run the four notebooks in order. They write the clean files and results to `Output/`.
3. Run `python3 verify.py` to check the outputs, the chat and the dashboard.
4. Restart the dashboard. It loads the files when it starts.

Orders, filters and charts then follow the new data. Two things are written by hand and need a look: dates and store costs (in `data.py` and the files in `views/`), and the sentences that state a finding.

---

[← Measures](3_measures.md) · [Experiment and decision →](5_experiment_and_decision.md)
