[Home](../README.md) · [1. Data preparation](1_data_preparation.md) · [2. Analysis](2_analysis.md) · [3. Measures](3_measures.md) · [4. Dashboard pages](4_dashboard_pages.md) · [5. Experiment and decision](5_experiment_and_decision.md) · **6. CFO memo** · [7. AI judgment](7_ai_judgment.md) · [8. Bonus and insights](8_bonus_and_insights.md)

# CFO memo: charge for night delivery, and keep it where it pays

| | |
|---|---|
| **To** | Chief Financial Officer |
| **From** | Data Analyst |
| **Date** | 26 December 2026 |
| **Period** | 28 September to 22 November 2026 |

## Decision

Night delivery lost ₹631,513 in eight weeks. I recommend three changes:

1. **Charge every customer the ₹25 night fee**, and end the free delivery offer.
2. **Keep night delivery in Bengaluru and Mumbai**, with four night stores each.
3. **Test two versus four stores in Gurugram and Hyderabad for four weeks.** Randomly assign 14 nights to each schedule per city, balancing weekdays.

| Option, measured on the same eight weeks | Night margin | 95% range |
|---|---|---|
| As it was | −₹631,513 | |
| Fee for everyone, all 16 night stores | −₹368,029 | −₹424,256 to −₹311,802 |
| Fee for everyone, only Bengaluru and Mumbai | +₹69,344 | ₹24,197 to ₹114,492 |
| **Continuous 12-store scenario** with the fee and full retention | **+₹147,171** | ₹90,944 to ₹203,398 |

The 95% ranges cover uncertainty in paying-group means. Demand retention and new delivery costs are additional risks.

## Evidence

**1. Night stores get too few orders.** A night order earns ₹48.71 before the store cost, and a night store costs ₹2,300 a night. Each store needs 47.2 orders a night and gets 32.7. The result is −₹21.52 an order, against +₹97.17 by day, and no night hour is profitable in any city.

**2. Free delivery does not pay.** In a random test of 42,000 customers it raised night orders by 14.85%, but cut night margin per customer, before the store cost, by 30.96%. It made no clear difference to how many customers tried night delivery or how much they spent per order. Lift fell from +36.57% to −0.03% (last week’s 95% interval −7.22% to +7.72%).

**3. With the fee, the answer depends on the city.** Bengaluru pays for itself and Mumbai is close. Gurugram and Hyderabad are too quiet for four stores.

| City | Eight weeks as they were | With the fee for everyone | Orders per store a night | Needed |
|---|---|---|---|---|
| Bengaluru | −₹17,816 | **+₹75,430** | 42.6 | 37.2 |
| Mumbai | −₹84,422 | −₹6,086 | 36.7 | 37.1 |
| Gurugram | −₹265,380 | −₹226,502 | 21.1 | 37.7 |
| Hyderabad | −₹263,896 | −₹210,871 | 21.5 | 36.3 |

## Risks

| Risk | How large | What to do |
|---|---|---|
| **Refunds could reverse the result** | The cost sheet leaves refunds in revenue. If Zippto bears them in full, Bengaluru loses ₹55,433 and Mumbai ₹117,197 with the fee and four stores each. The 12-store plan breaks even at 41.5% liability under full retention | Settle who pays for refunds before approving |
| **Closing stores may lose orders** | Two stores must keep about 89% of Gurugram's orders and 85% of Hyderabad's. The four-week forecast requires 92% and 87% respectively. Retention is untested | Run it as a trial with a clear stop point |
| **Eight weeks is a short history** | The historical 95% estimate for Mumbai ranges from −₹36,899 to +₹24,728 | Review Mumbai after the same four weeks |

## Next steps

| When | Action |
|---|---|
| Before the change | Finance confirms refund liability and Operations checks travel times and capacity |
| Day 1 | Set the universal fee first. Compare two vs four stores on matched weekdays at ₹25 in both test cities |
| Every week | Report margin and deliveries per store. Proposed review triggers versus matched four-store nights are on-time down over 2 points, cancellations up over 1 point, refunded GMV share up over 0.5 points or rider cost up over ₹3 per delivery |
| After four weeks | Require positive margin after refunds, improvement over four stores, stable service and 1,064+ deliveries per city across the 14 two-store nights (38 per store-night). Pause Mumbai if negative |

**Four-week budget at 22 November for 23 November–20 December 2026.** The alternating pilot loses **₹51,630** at full retention, saving ₹128,800 against keeping 16 stores at ₹25. Continuous operation with 12 stores would earn **₹77,170**. At 90% retention on two-store nights, the pilot loses ₹66,065 and continuous operation earns ₹48,300 overall, with Gurugram losing ₹2,735. Both cities miss the 38-order buffer. These estimates exclude extra refund charges and switching costs. See the [pilot design](5_experiment_and_decision.md#refund-liability-and-pilot-design).

---

[← Experiment and decision](5_experiment_and_decision.md) · [AI judgment →](7_ai_judgment.md)
