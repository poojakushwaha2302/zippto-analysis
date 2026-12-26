[Home](../README.md) · [1. Data preparation](1_data_preparation.md) · [2. Analysis](2_analysis.md) · [3. Measures](3_measures.md) · [4. Dashboard pages](4_dashboard_pages.md) · **5. Experiment and decision** · [6. CFO memo](6_cfo_memo.md) · [7. AI judgment](7_ai_judgment.md) · [8. Bonus and insights](8_bonus_and_insights.md)

# 5. Experiment and decision

What the brief asks for beyond the 12 questions: margin by hour band and city, the experiment readout, and what the ₹25 fee would change. All of it comes from [notebook 3](../Notebooks/03_decision_and_experiment.ipynb).

> **In short.** Free delivery raised night orders by 14.85% but cut night margin per assigned customer before fixed costs by 30.96%, and the lift faded in eight weeks. With the ₹25 fee for everyone, Bengaluru pays for itself and Mumbai is close.

<details>
<summary><b>Contents</b></summary>

- [Margin by hour band and city](#margin-by-hour-band-and-city)
- [Was the experiment fair?](#was-the-experiment-fair)
- [What free delivery changed](#what-free-delivery-changed)
- [Novelty effect](#novelty-effect)
- [What if everyone paid the fee?](#what-if-everyone-paid-the-fee)
- [Options](#options)
- [Refund liability and pilot design](#refund-liability-and-pilot-design)
- [Saved results](#saved-results)

</details>

## Margin by hour band and city

**Night orders are not margin-positive in any city or any night hour.** Averages per order since launch, in rupees:

| Hour band | Orders | GMV | Discount | Net revenue | Rider | Packaging | Night store | Margin |
|---|---|---|---|---|---|---|---|---|
| 00–04 Night | 29,343 | 475.08 | −10.84 | 113.71 | −58.00 | −7.00 | −70.23 | **−21.52** |
| 06–10 Morning | 14,529 | 573.72 | −11.67 | 138.65 | −34.00 | −7.00 | 0.00 | 97.65 |
| 10–14 Midday | 31,949 | 576.99 | −11.69 | 139.37 | −34.00 | −7.00 | 0.00 | 98.37 |
| 14–18 Afternoon | 33,701 | 575.63 | −11.70 | 139.07 | −34.00 | −7.00 | 0.00 | 98.07 |
| 18–22 Evening | 49,548 | 574.40 | −11.78 | 138.77 | −34.00 | −7.00 | 0.00 | 97.77 |
| 22–24 Late | 14,656 | 575.48 | −11.74 | 139.02 | −42.00 | −7.00 | 0.00 | 90.02 |

Net revenue is 22% of (GMV − discount) plus the delivery fee. No orders were placed from 04:00 to 06:00.

| Margin per order | 00–04 Night | 06–10 | 10–14 | 14–18 | 18–22 | 22–24 |
|---|---|---|---|---|---|---|
| Bengaluru | **−1.77** | 98.01 | 98.48 | 98.63 | 97.02 | 88.85 |
| Mumbai | **−9.41** | 97.36 | 98.07 | 97.76 | 98.07 | 90.41 |
| Gurugram | **−50.65** | 97.75 | 99.62 | 97.96 | 98.25 | 90.26 |
| Hyderabad | **−52.14** | 97.38 | 97.41 | 97.63 | 98.24 | 91.37 |

The [complete build-up](../Output/unit_economics.csv) gives all 24 city and hour-band combinations, including average discount, discounted basket, fee, revenue and each cost. Open the cost table in Overview to recalculate it with filters.

Within a city, the four night hours are almost the same, so opening for fewer hours would not fix the margin by itself.

## Was the experiment fair?

Five checks found no clear imbalance. These tests cannot establish balance on unmeasured traits.

| Check | Control | Free delivery | p-value |
|---|---|---|---|
| Group sizes, expected 50/50 | 20,902 | 21,098 | 0.34 |
| Mix of home cities | | | 0.49 |
| Mix of sign-up months | | | 0.09 |
| Orders before launch, per customer | 3.4141 | 3.4076 | 0.83 |
| GMV before launch, per customer | ₹1,972.91 | ₹1,961.78 | 0.53 |

The [fee audit](../Output/fee_compliance.csv) confirmed ₹25 on all 13,589 control night orders and ₹0 on all 15,754 free-group orders. No delivered night order had an unexpected fee.

## What free delivery changed

Every assigned customer counts, including those who never ordered. Control customers paid ₹25 at night.

| Measure | Control | Free delivery | Change | 95% range of the difference | p-value | Corrected for four tests |
|---|---|---|---|---|---|---|
| **Conversion:** placed a night order | 21.18% | 21.53% | +1.67% | −0.43 to +1.14 points | 0.38 | 0.75 |
| **Frequency:** night orders per customer | 0.6501 | 0.7467 | **+14.85%** | +0.0670 to +0.1262 | 1.7e-10 | 5e-10 |
| **Order value:** GMV per night order | ₹474.54 | ₹475.54 | +0.21% | −₹4.21 to +₹6.19 | 0.71 | 0.75 |
| **Margin:** night, per customer, before store cost | ₹40.30 | ₹27.82 | **−30.96%** | −₹14.16 to −₹10.80 | 5.5e-48 | 2.2e-47 |

- **No clear change in conversion or order value.** Night customers ordered more often: 3.47 orders each against 3.07.
- **Each free order earns less.** ₹37.26 before the store cost, against ₹61.99 when the customer pays.
- **The loss is not made up by day.** Day and night together, each customer earned ₹7.47 less (p = 0.02).

**Methods:** Welch's t-test for averages per customer, a chi-square test for the splits, and the delta method for averages per order, because orders from one customer are alike. Holm's correction covers the four main tests.

**Decision metric.** The margin comparison uses the assigned customer as the unit. Both groups shared the same 16-store network, so this comparison excludes the fixed store bill. Every operating scenario includes that bill. The relative order lift has a pointwise 95% log-ratio interval of **+10.09% to +19.83%**. The main table reports absolute differences. Daytime outcomes and trends are supporting analyses.

**What could change the interpretation?** Shared riders or store congestion could affect both arms. Eight weeks may miss a later habit. Switching previously free users to a fee may change behaviour. The randomized test identifies the waiver’s effect during this period. Both groups had access to night delivery.

## Novelty effect

The overall trend was downward with some weekly reversals. Week 16 was inconclusive. Its 95% interval includes both a fall and a rise.

| Week | 9 | 10 | 11 | 12 | 13 | 14 | 15 | 16 |
|---|---|---|---|---|---|---|---|---|
| Lift | +36.57% | +27.19% | +12.05% | +14.42% | +10.19% | +12.51% | +7.47% | −0.03% |
| Range from | +26.97% | +18.22% | +4.14% | +6.23% | +2.23% | +4.51% | −0.36% | −7.22% |
| Range to | +46.91% | +36.84% | +20.55% | +23.24% | +18.77% | +21.12% | +15.91% | +7.72% |

- **Trend test:** control customers held steady, while the free delivery group lost 0.29 night orders per 100 customers every week. The difference is very unlikely to be chance (p = 5.5e-14).
- **Initial uptake differed, then converged.** In week 9, 8.57% of the free group had tried night delivery against 6.61% of control. By week 16 it was 21.53% against 21.18%.

## What if everyone paid the fee?

The simulation scales each city’s randomized control group to its assigned population, assuming the same behaviour under a universal fee. Results for the same eight weeks:

| City | Night margin as it was | With the fee for everyone | 95% range | Per order | Orders per store a night | Needed to break even |
|---|---|---|---|---|---|---|
| Bengaluru | −₹17,816 | **+₹75,430** | ₹42,433 to ₹108,427 | ₹7.90 | 42.6 | 37.2 |
| Mumbai | −₹84,422 | −₹6,086 | −₹36,899 to ₹24,728 | −₹0.74 | 36.7 | 37.1 |
| Gurugram | −₹265,380 | −₹226,502 | −₹249,830 to −₹203,174 | −₹47.92 | 21.1 | 37.7 |
| Hyderabad | −₹263,896 | −₹210,871 | −₹234,934 to −₹186,808 | −₹43.85 | 21.5 | 36.3 |

The fee costs some orders, 27,309 instead of 29,343, but each remaining order earns more. Break-even falls from about 47 orders a store each night to about 37. This describes customers who paid from the start. Those who lose free delivery may react differently.

**Refunds are the main caution.** Margin follows the cost sheet, which leaves refunds in revenue. If Zippto bore them in full, all four cities would lose money even with the fee: Bengaluru ₹55,433 and Mumbai ₹117,197.

## Options

| Option, over the same eight weeks | Night margin | 95% range |
|---|---|---|
| As it was | −₹631,513 | |
| ₹25 fee for everyone, all 16 night stores | −₹368,029 | −₹424,256 to −₹311,802 |
| ₹25 fee, night delivery only in Bengaluru and Mumbai | +₹69,344 | ₹24,197 to ₹114,492 |
| ₹25 fee, two night stores each in Gurugram and Hyderabad, no orders lost | +₹147,171 | ₹90,944 to ₹203,398 |

The last option is a what-if. Two stores would have to keep about 89% of Gurugram's orders and 85% of Hyderabad's to break even, and the data cannot show whether they would. That is why the [recommendation](6_cfo_memo.md) is a four-week test. The [forecast](8_bonus_and_insights.md#what-each-plan-would-earn) looks at the same options over the four weeks after the data cutoff.

### Refund liability and pilot design

The 95% ranges use the standard error of the paying-group mean per customer, scaled to the city and combined across cities. They assume fixed costs and full retention. They exclude new travel costs, customer displacement and uncertainty about who pays for refunds.

| Zippto share of refund face value | Eight-week margin with 12 stores and full retention |
|---|---:|
| 0% | +₹147,171 |
| 25% | +₹58,543 |
| 50% | −₹30,084 |
| 75% | −₹118,712 |
| 100% | −₹207,340 |

The implied refund exposure is ₹354,511. The plan breaks even at **41.5%**. Finance must confirm actual liability. This stress test assumes the charge scales linearly with face value.

**Pilot design.** Introduce the fee across all cities first. Use coverage, travel times, rider supply and capacity to select the two remaining stores in each pilot city. These inputs are missing from the supplied files, so no specific closures are assumed. Over four weeks, randomly assign two of each weekday’s four occurrences to two-store operation and the other two to four stores, holding the fee constant. Compare nightly contribution after agreed refund costs within city and weekday. Track order retention, rider spend, refunds, cancellations and on-time rates. Agree service limits with Operations before the pilot and restore coverage if they are breached.

**What the test costs.** With the fee and all 16 stores, four-week contribution projects to −₹180,430. The matched schedule saves 56 store-nights × ₹2,300 = ₹128,800, leaving **−₹51,630** at full retention. Continuous 12-store operation would save twice as much and earn **+₹77,170**. These projections exclude switching costs and additional refund charges. See the [budget](../Output/pilot_budget.csv) and [retention stress test](../Output/pilot_sensitivity.csv).

**Decision after four weeks.** Review each city separately. Compare nightly contribution within weekday, weighting the seven weekday differences equally. Require a positive difference and positive two-store contribution after actual rider and agreed refund costs. Count only the 14 two-store nights for the volume test. The 38-order buffer means at least 1,064 deliveries per city across 28 store-nights. If any condition fails, withhold permanent consolidation. Review whether to pause night service where neither schedule is viable. Review Mumbai separately and pause if its four-week margin is negative.

**Proposed operating limits.** These are suggested management tolerances for Operations to approve before the test. Compare cumulative two-store and four-store results within each city on weekdays observed under both schedules. Review each week and restore coverage for investigation if any limit is breached. Where a denominator is missing, flag insufficient evidence and withhold approval.

| Service measure | Trigger on two-store nights versus matched four-store nights |
|---|---|
| On-time deliveries ÷ delivered orders | Drop greater than 2 percentage points |
| Cancellations ÷ genuine order attempts | Increase greater than 1 percentage point |
| Refund value ÷ delivered GMV | Increase greater than 0.5 percentage points |
| Rider spend ÷ deliveries | Increase greater than ₹3 |

Use the full operational order log for cancellations. Exclude duplicate, test and refund rows from attempts. The cleaned delivered-order table alone cannot measure cancellations. Track travel times and ensure refund windows are equally mature. With only 14 nights per arm, report the city-level uncertainty and extend testing when results are inconclusive.

## Saved results

| File in `Output/` | One row per | Used by the dashboard for |
|---|---|---|
| `experiment_results.csv` | Main measure, with range and p-value | Experiment |
| `experiment_by_week.csv` | Week since launch, with the lift and its range | Experiment |
| `unit_economics.csv` | City and hour band | Reconciliation with Overview |
| `fee_compliance.csv` | Assignment group | Experiment |
| `refund_sensitivity.csv` | Liability assumption | Decision |
| `fee_by_city.csv` | City, as it was and with the fee | Decision |

The forecast files are listed in [document 8](8_bonus_and_insights.md#saved-results).

---

[← Dashboard pages](4_dashboard_pages.md) · [CFO memo →](6_cfo_memo.md)
