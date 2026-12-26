[Home](../README.md) · [Report](../Report/Zippto_Night_Owl_Report.pdf) · [CFO memo](../Report/CFO_Memo.pdf)

# Walkthrough

Start on **Overview** with the default eight weeks. The network lost ₹631,513 at night. The fee waiver drove more orders and reduced margin per assigned customer. There is no clear evidence of enough extra daytime demand to pay for either loss.

## 1. Which cleaning decision mattered most?

Open [Notebook 1](../Notebooks/01_data_preparation.ipynb), sections 3.3–3.7. A midnight window makes the time zone part of the business definition. The legacy system recorded UTC, while the app used local time. For 1,547 orders recorded in both systems, the raw times differed by exactly 5 hours 30 minutes. Converting 102,224 UTC rows to IST aligned those pairs. Without conversion, 17,710 legacy rows would have the wrong day or night label.

Show the [row reconciliation](../Output/data_quality.csv). Removing duplicate IDs first accounts for 17 repeated test rows. After excluding the remaining 900 tests, link each negative refund to its original order. Its time and city determine the refund attribution.

## 2. How did you calculate margin?

Open the **Cost build-up** table under Overview. Zippto earns 22% of the discounted basket plus the actual fee paid. Deduct the hourly rider charge, ₹7 packaging and the order’s share of the store-night charge. The [scheduled calendar](../Output/store_nights.csv) independently accounts for 16 × 56 × ₹2,300 = ₹2,060,800, even on dates without demand. All 896 scheduled nights had orders here.

Night orders averaged ₹48.71 before fixed cost and carried ₹70.23 of that cost. At 32.7 orders per store-night versus 47.2 needed, contribution was −₹21.52. The supplied cost sheet leaves refunds out of that calculation. Charging their full face value reduces contribution to −₹34.44 per order.

In **Ask the data**, ask “Which city loses the most money at night?” and follow up with “per order instead”. Gurugram loses the most in total. Hyderabad loses the most per order.

## 3. Could the experiment be wrong?

Open **Experiment**. The two groups looked similar on five checks. Every delivered night order had the assigned fee. The denominator includes 42,000 assigned customers, even those who never ordered. The order lift was +14.85% with a relative 95% interval of +10.09% to +19.83%. The absolute difference was +0.0966 orders per assigned user. Conversion and AOV showed no clear difference.

Each assigned user in the free group generated ₹12.48 less night contribution before the fixed store bill. Both groups used the same stores. The trend declined, and the final week’s estimate of −0.03% had a 95% interval from −7.22% to +7.72%. Shared capacity, spillovers and longer-term effects remain uncertain. Both groups had night access, so randomization isolates only the fee.

## 4. What would change the decision?

In **Decision**, open refund exposure. The eight-week 12-store simulation breaks even at 41.5% refund liability with full retention. In **Forecast**, choose the fee and fewer stores, then Gurugram. The projection changes to 2,282 orders and 40.8 per store-night. Under continuous consolidation at 90% retention in the test cities, the network projects +₹48,300 but Gurugram loses ₹2,735. These are projections from 22 November, with no later actuals in the data.

End with the [four-week pilot rules](5_experiment_and_decision.md#refund-liability-and-pilot-design). Hold the fee fixed, compare matched weekdays, measure service and contribution, and decide separately for each city.

## 5. What would the actual pilot cost?

Open **Decision** and show the four-week budget. With ₹25 and full retention, the matched-weekday pilot still loses ₹51,630 across the network. It saves 56 store-nights, or ₹128,800, relative to keeping 16 stores. Continuous consolidation would save another ₹128,800 over four weeks, producing +₹77,170. At 90% retention both test cities miss the proposed 38-order buffer even though Hyderabad clears financial break-even. Count only two-store nights for that rule.

In **Forecast**, expand the complete four-week totals. Errors of 6.03% and 0.28% come from overlapping windows. The fee and store changes have no out-of-sample validation. In **Ask the data**, check “total net revenue at night” (₹3,336,581.57) against “night GMV after refunds” (₹13,561,155.98). Open the SQL to show why these measures differ.
