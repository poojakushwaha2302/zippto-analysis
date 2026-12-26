<p align="center"><img src="Dashboard/images/logo.svg" alt="Zippto" width="170"></p>

<h1 align="center">Zippto Night Owl: does night delivery pay?</h1>

<p align="center">India AI Open · Round 2 · Data Analyst (Build)</p>

<p align="center">
<a href="https://zippto-night-owl-pooja.streamlit.app/"><b>Live dashboard</b></a> ·
<a href="Report/Zippto_Night_Owl_Report.pdf"><b>Report</b></a> ·
<a href="Report/CFO_Memo.pdf"><b>CFO memo</b></a> ·
<a href="Documentation/4_dashboard_pages.md"><b>Dashboard guide</b></a> ·
<a href="#answers-to-the-12-questions"><b>12 answers</b></a> ·
<a href="Documentation/8_bonus_and_insights.md"><b>Bonus</b></a> ·
<a href="Documentation/7_ai_judgment.md"><b>AI judgment</b></a> ·
<a href="Documentation/Walkthrough.md"><b>Walkthrough</b></a> ·
<a href="#run-it"><b>Run it</b></a>
</p>

Zippto is a quick-delivery business in Bengaluru, Mumbai, Gurugram and Hyderabad. On 28 September 2026 it started delivering between midnight and 04:00, and gave half of its customers free delivery at night as an experiment.

**Not yet, but it can in Bengaluru.** Night delivery loses money because each night store gets too few orders, and because half of the customers do not pay for delivery.

| −₹21.52 | ₹97.17 | 32.7 of 47.2 | −30.96% |
|:---:|:---:|:---:|:---:|
| margin per night order | margin per day order | orders per store a night, against break-even | night margin per customer with free delivery, before the store cost |

**Recommendation.** Charge ₹25, keep Bengaluru open, review Mumbai after four weeks and test two versus four stores in Gurugram and Hyderabad. In each city, require positive contribution after agreed refunds, improvement over matched four-store nights and [stable service](Documentation/5_experiment_and_decision.md#refund-liability-and-pilot-design). The 38-order minimum applies only to two-store nights.

**What could change the decision?** The eight-week simulation with 12 stores earns ₹147,171 at full retention. It breaks even if Zippto bears [41.5% of refund value](Output/refund_sensitivity.csv). Full liability makes all four cities unprofitable with the existing 16 stores.

**Forecast at 22 November 2026.** For 23 November–20 December 2026, the [alternating pilot](Output/pilot_budget.csv) projects a **₹51,630 loss** at full retention. It saves ₹128,800 against charging ₹25 with all 16 stores open. Running 12 stores throughout would earn **₹77,170** if demand holds. At [90% retention on reduced-coverage nights](Output/pilot_sensitivity.csv), the pilot loses ₹66,065 and the continuous rollout earns ₹48,300 overall but loses ₹2,735 in Gurugram. Both cities would miss the [38-order buffer](Output/pilot_thresholds.csv). Actual results after the cutoff were unavailable when the report was prepared on 26 December.

**Run the dashboard locally** from the project folder with Python 3.12 or 3.13.

```bash
python3 -m pip install -r Dashboard/requirements.txt
python3 -m streamlit run Dashboard/app.py
```

[![Open the live dashboard from the overview](Documentation/screenshots/1_overview.png)](https://zippto-night-owl-pooja.streamlit.app/)

## Key findings

| Finding | Evidence |
|---|---|
| No clear drop in daytime volume after launch | 29,343 night orders, 16.89% of orders since launch. Day orders stayed between 17,698 and 18,177 a week |
| The main cause of the loss is too few orders per store | A night store gets 32.7 orders a night and needs 47.2 to cover its ₹2,300 nightly cost |
| Free delivery is the second cause | If everyone paid the ₹25 fee, a store would need only about 37. Bengaluru would get 42.6, but Gurugram and Hyderabad about 21 |
| Free delivery brings orders but earns less | +14.85% night orders per customer, but 30.96% less night margin before the store cost. The lift faded from +36.57% in the first week to −0.03% in the last |
| Night looks more punctual than it is | 80.31% on time against 66.58% by day, but night is promised in 15 minutes instead of 10. Only 28.35% of night orders arrive within 10 |
| No clear daytime increase among night users | 3.45 day orders each before launch, 3.44 after. The fee waiver changed day orders by +0.03 per assigned user (95% CI −0.03 to +0.09). Both groups had night access |
| Recent weekly demand looks stable | 14,152 night orders projected in the four weeks after the data ends. They would lose ₹332,795 as things are, and ₹180,430 with the fee |
| The smallest baskets lose money on their own | Night orders under ₹250 lose ₹9.64 each before the store is paid for |

## Where to find each requirement

| Requirement | Where it is | Evidence |
|---|---|---|
| **M1** Data quality | [Data preparation](Documentation/1_data_preparation.md) | [`data_quality.csv`](Output/data_quality.csv), [notebook 1](Notebooks/01_data_preparation.ipynb) |
| **M2** Unit economics | [Margin by hour band and city](Documentation/5_experiment_and_decision.md#margin-by-hour-band-and-city) | [Notebook 3](Notebooks/03_decision_and_experiment.ipynb) · [24-row cost table](Output/unit_economics.csv) |
| **M3** The 12 questions | [Answers](#answers-to-the-12-questions), with [their queries](Documentation/2_analysis.md#answers-with-queries) | [`answer_table.csv`](Output/answer_table.csv), [`check_answers.py`](check_answers.py) |
| **M4** Experiment readout | [Experiment](Documentation/5_experiment_and_decision.md#was-the-experiment-fair) | [Notebook 3](Notebooks/03_decision_and_experiment.ipynb) · [24-row cost table](Output/unit_economics.csv) |
| **M5** Dashboard | [Live dashboard](https://zippto-night-owl-pooja.streamlit.app/) · [Dashboard pages](Documentation/4_dashboard_pages.md) | [`Dashboard/`](Dashboard), [measures](Documentation/3_measures.md) |
| **M6** CFO memo | [CFO memo](Documentation/6_cfo_memo.md) | [One-page PDF](Report/CFO_Memo.pdf) |
| **M7** AI judgment | [AI judgment](Documentation/7_ai_judgment.md) | |
| **Bonus** Do night users order more by day? | [Four checks](Documentation/8_bonus_and_insights.md#do-night-users-order-more-by-day) | [Notebook 4](Notebooks/04_bonus.ipynb), [dashboard page](Documentation/4_dashboard_pages.md#day-orders) |
| **Bonus** Four-week forecast | [By city, store and plan](Documentation/8_bonus_and_insights.md#four-week-forecast) | [Notebook 4](Notebooks/04_bonus.ipynb), [`night_forecast.csv`](Output/night_forecast.csv), [dashboard page](Documentation/4_dashboard_pages.md#forecast) |
| **Bonus** Ask the data | [The chat and its test](Documentation/8_bonus_and_insights.md#ask-the-data) | [`check_ask.py`](check_ask.py), [dashboard page](Documentation/4_dashboard_pages.md#ask-the-data) |
| **Extra** Further insights | [Seven findings](Documentation/8_bonus_and_insights.md#further-insights) | [Notebook 4](Notebooks/04_bonus.ipynb), [dashboard page](Documentation/4_dashboard_pages.md#insights) |

What the data can't prove is listed under [limits](Documentation/2_analysis.md#limits), and in the [risks](Documentation/6_cfo_memo.md#risks) of the CFO memo.

## Answers to the 12 questions

| # | Question | Answer |
|---|---|---|
| 1 | [Delivered orders after cleaning](Documentation/2_analysis.md#1-delivered-orders-after-cleaning) | 316,981 |
| 2 | [Net GMV by city since launch](Documentation/2_analysis.md#2-net-gmv-by-city-since-launch) | 1. Bengaluru ₹32,123,771.74; 2. Mumbai ₹29,164,027.49; 3. Gurugram ₹17,017,372.66; 4. Hyderabad ₹16,815,852.52 |
| 3 | [Share of orders that are night orders](Documentation/2_analysis.md#3-share-of-orders-that-are-night-orders) | 16.89% |
| 4 | [Average order value](Documentation/2_analysis.md#4-average-order-value) | Night ₹475.08, day ₹575.30 |
| 5 | [On-time rate](Documentation/2_analysis.md#5-on-time-rate) | Night 80.31%, day 66.58% |
| 6 | [Contribution margin per order](Documentation/2_analysis.md#6-contribution-margin-per-order) | Night −₹21.52, day ₹97.17 |
| 7 | [City with the most negative night margin](Documentation/2_analysis.md#7-city-with-the-most-negative-night-margin) | Hyderabad (−₹52.14 per night order) |
| 8 | [Night customers who ordered at night again](Documentation/2_analysis.md#8-night-customers-who-ordered-at-night-again) | 85.72% |
| 9 | [Refund rate](Documentation/2_analysis.md#9-refund-rate) | Night 2.72%, day 1.81% |
| 10 | [Duplicate rows removed](Documentation/2_analysis.md#10-duplicate-rows-removed) | 3,702 |
| 11 | [Raw rows stamped in UTC](Documentation/2_analysis.md#11-raw-rows-stamped-in-utc) | 102,224 |
| 12 | [Night orders per assigned user, and the lift](Documentation/2_analysis.md#12-night-orders-per-assigned-user-and-the-lift) | Free delivery 0.7467, control 0.6501; lift 14.85% |

Each question links to its query. `py check_answers.py` runs all 12 queries and compares the results. The full wording is in [`questions.md`](questions.md).

## How it was built

```mermaid
flowchart LR
    A[Raw files<br>340,249 order rows] --> B[Notebook 1<br>Check, fix, confirm]
    B --> C[Clean files<br>316,981 delivered orders]
    C --> D[Notebook 2<br>12 answers]
    C --> E[Notebook 3<br>Experiment and fee]
    C --> H[Notebook 4<br>Bonus questions, insights]
    D --> F[Dashboard]
    E --> F
    H --> F
    C --> F
    D --> G[Report and CFO memo]
    E --> G
    H --> G
```

| Step | What happens |
|---|---|
| **Clean** | [Notebook 1](Notebooks/01_data_preparation.ipynb) checks the raw files, fixes them with SQL (DuckDB) and confirms every fix |
| **Analyse** | [Notebook 2](Notebooks/02_analysis.ipynb) answers the 12 questions and works out the break-even point |
| **Decide** | [Notebook 3](Notebooks/03_decision_and_experiment.ipynb) breaks margin down by hour band and city, reads the experiment and tests the ₹25 fee |
| **Go further** | [Notebook 4](Notebooks/04_bonus.ipynb) answers the bonus questions, forecasts four weeks by city, store and plan, and tests the chat |
| **Present** | The [dashboard](Dashboard) (Streamlit) reads the clean files and counts the orders again for every filter and click |

The notebooks are saved with their results, so nothing has to be run to read them. Terms such as *night*, *since launch*, *net GMV* and *margin* mean the same everywhere and are [defined here](Documentation/1_data_preparation.md#definitions).

## The dashboard

It shows orders, GMV, order value, margin per order, repeat rate and on-time rate, filtered by city, hour band, week and experiment group. A click on a bar filters the page, a city opens its stores, and a store opens its hours and orders.

| Page | What it answers |
|---|---|
| Overview | Does night delivery pay, and where does the money go? |
| Drill-down | Which cities, stores and hours are behind the result? |
| Experiment | What did free night delivery change, and did it last? |
| Decision | What should happen next, city by city? |
| **Bonus:** Day orders | Do night users order more during the day too? |
| **Bonus:** Forecast | How many night orders were projected, and what would each plan earn? |
| **Bonus:** Ask the data | A supported question, typed in words, with follow-ups |
| Insights | What else does the data show, beyond the 12 questions? |
| The 12 answers | The brief's questions, each with its query |

| Decision | Forecast |
|:---:|:---:|
| ![Decision page](Documentation/screenshots/5_decision.png) | ![Forecast page](Documentation/screenshots/7_forecast.png) |

| Ask the data | Insights |
|:---:|:---:|
| ![Ask the data page](Documentation/screenshots/8_ask_the_data.png) | ![Insights page](Documentation/screenshots/9_insights.png) |

The chat separates total loss (Gurugram, ₹265,380) from loss per order (Hyderabad, ₹52.14). It also distinguishes net revenue from GMV after refunds and the alternating pilot from continuous consolidation. The [evaluation](Documentation/8_bonus_and_insights.md#how-it-was-tested) covers 384 regression checks (291 original, 36 additional and 57 finance and scenario cases). The earlier first attempt on 38 unfamiliar questions scored 29/38.

## Documentation

| Document | What it covers |
|---|---|
| [1. Data preparation](Documentation/1_data_preparation.md) | The raw files, every check and fix with its query, and every output column |
| [2. Analysis](Documentation/2_analysis.md) | The 12 answers with queries, findings, suggestions and limits |
| [3. Measures](Documentation/3_measures.md) | How each number on the dashboard is calculated, with its query |
| [4. Dashboard pages](Documentation/4_dashboard_pages.md) | Every page in pictures, what is on it, and what each click does |
| [5. Experiment and decision](Documentation/5_experiment_and_decision.md) | Margin by hour band and city, the experiment, the fee, the options |
| [6. CFO memo](Documentation/6_cfo_memo.md) | The decision, the evidence, the risks and the next steps |
| [7. AI judgment](Documentation/7_ai_judgment.md) | Decisions, where AI helped, how it was checked and where it was wrong |
| [8. Bonus and insights](Documentation/8_bonus_and_insights.md) | Day orders of night users, the forecast, the chat and its test, and further insights |

## Project files

| Path | Contents |
|---|---|
| [`Data/`](Data) | The raw files, never changed, with the [dataset's own README](Data/README.md) |
| [`Notebooks/`](Notebooks) | The four notebooks, saved with their results |
| [`Output/`](Output) | Clean orders and users, scheduled store-nights, quality checks, answers, unit economics, experiment, scenarios and forecast backtests |
| [`Dashboard/`](Dashboard) | The dashboard code. Its theme is set in [`.streamlit/`](.streamlit) |
| [`Documentation/`](Documentation) | The eight documents above, the walkthrough and the screenshots |
| [`Report/`](Report) | The report and the CFO memo as PDFs |
| [`check_answers.py`](check_answers.py) | Checks the 12 answers against their queries |
| [`check_ask.py`](check_ask.py) | 212 SQL comparisons and 79 checks of intent or response handling |
| [`check_extra.py`](check_extra.py) | 36 additional cases covering totals, refunds, filters and follow-ups |
| [`check_finance.py`](check_finance.py) | 57 financial and scenario checks, including ambiguity and plan changes |
| [`verify.py`](verify.py) | Reconciles the raw data and runs answer, chat and Streamlit tests |
| [`run_notebooks.py`](run_notebooks.py) | Rebuilds the saved notebooks and CSV files in order |

## Run it

The original analysis used Python 3.13. The refreshed notebooks and dashboard were verified with Python 3.12. The app uses the saved output files without running Jupyter.

**Verify the complete project** from a fresh virtual environment. Use the same environment for the Python kernel.

```bash
python3 -m pip install -r requirements.txt -r Dashboard/requirements.txt
python3 verify.py
python3 verify.py --rebuild
```

The first check reads the saved analysis. The optional rebuild executes the four notebooks, refreshes their outputs and runs the checks again. The tests target dataset v1.1. They reconcile the pilot budget and all ten [four-week backtests](Output/forecast_totals.csv) with the underlying data and check the latest rendered chat response for all 12 official prompts and additional scenarios. See the [walkthrough](Documentation/Walkthrough.md) for the cleaning, margin and experiment questions.

Run these in the project folder. On macOS or Linux, use `python3` instead of `py`.

**Open the dashboard**

```powershell
py -m pip install -r Dashboard/requirements.txt
```

```powershell
py -m streamlit run Dashboard/app.py
```

**Check the 12 answers**

```powershell
py check_answers.py
```

**Test the chat**

```powershell
py check_ask.py
py check_extra.py
py check_finance.py
```

**Run the notebooks again**

```powershell
py -m pip install -r requirements.txt
```

```powershell
py -m jupyter notebook
```

Open each notebook in order and choose **Run → Run All Cells**. They read `Data/` and write `Output/`.
