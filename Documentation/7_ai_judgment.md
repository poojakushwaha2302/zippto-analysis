[Home](../README.md) · [1. Data preparation](1_data_preparation.md) · [2. Analysis](2_analysis.md) · [3. Measures](3_measures.md) · [4. Dashboard pages](4_dashboard_pages.md) · [5. Experiment and decision](5_experiment_and_decision.md) · [6. CFO memo](6_cfo_memo.md) · **7. AI judgment** · [8. Bonus and insights](8_bonus_and_insights.md)

# 7. AI judgment

**My rule: AI gives a draft, not a decision.** A suggestion became part of this project only after it was checked against the data and I agreed with it.

## The decisions I made

| Decision | Why it mattered |
|---|---|
| Explore every file before answering any question | Four cities had 13 spellings, two time zones were mixed, and orders were repeated. Without the fixes, the night repeat rate would read 58.65% instead of 85.72% |
| Prove the time zone fix with orders recorded by both systems | This fix decides which orders count as night. 17,710 rows would otherwise be in the wrong group |
| Fix each problem where it is found, then confirm it | Every change can be followed from the raw file to the final number |
| Go beyond the 12 questions | It led to the Bonus and Insights pages, which found no clear daytime increase large enough to pay for the night, and that volume decides which stores lose money |
| Keep one dashboard, with charts that can be clicked | A reader can move from a city to a single order in one place |
| Make the final recommendation | Charge the ₹25 fee, keep Bengaluru and Mumbai, and test fewer stores in the other two cities |

## Where AI helped

- **Code:** SQL, Python and dashboard code, written from my instructions.
- **Calculations:** the statistical tests, the forecast and the value of each option.
- **Text:** first drafts of the documents and the memo.

I reviewed the drafts and sent back what was not right.

## Where I did not follow it

| What AI offered | What I did |
|---|---|
| Complete notebooks in one go | Asked for one step at a time, and approved each result before the next |
| A first set of checks on the orders | Added two that were missing: the spelling of cities, systems and promo codes, and whether every ID exists in its own file |
| A short answer to each bonus question | Asked for each one to be worked out in full, in the notebook, the dashboard and the documents |
| Three dashboard designs | Turned them down. One was generic, one was too close to my reference, and one was too heavy |
| Keeping two separate reports | Kept one |

## How it was checked

| What | Check | Result |
|---|---|---|
| The 12 answers | [`check_answers.py`](../check_answers.py) runs every query again | 12 of 12 match |
| Each cleaning fix | A second query after the fix | All confirmed |
| Night margin | Worked out order by order, and from the total store cost | Both give −₹21.52 |
| Dashboard figures | Compared with separate queries under seven filter combinations | All match |
| "Ask the data" | [`check_ask.py`](../check_ask.py) checks SQL, response types and unsupported questions | 291 of 291 original regression checks passed, and [29 of 38](8_bonus_and_insights.md#how-it-was-tested) on new questions at the first try |
| The whole project | Notebooks run again from the raw files in a new Python setup | Same results |

## One place it was wrong

**AI missed that some orders were recorded by both systems, and I caught it.** Its draft counted repeated order IDs, but did not show that 1,547 of them came from both, once from the app and once from the older one. I asked for that check and moved it ahead of the time zone fix. The two times always differ by exactly 5 hours 30 minutes, so the missed check became the proof for the most important fix in the project.

**Its first conclusion was also too simple.** It blamed the night loss only on too few orders: about 33 per store a night, against 47 needed. Splitting the margin by experiment group showed a second cause. A paid order earns ₹61.99 before the store cost, and a free one ₹37.26. If everyone paid, a store would need only about 37 orders. That is why the recommendation starts with the fee.

### A correction during final review

The chat treated “most money lost” as an average. Independent SQL showed that Gurugram had the largest total loss while Hyderabad had the worst margin per order. The parser now distinguishes totals and averages, including after refunds. The review also exposed a crash when “why?” followed an empty city result. The automated dashboard test covers that conversation.

The [additional suite](../check_extra.py) passed 19 of 36 before the changes and all 36 afterwards. These are targeted regression tests. The [full verification](../verify.py) checks all six dashboard figures under seven filters, all nine pages and all 15 city and plan selections.

## Where it was not used

"Ask the data" in the dashboard matches words to a query. No AI model answers questions, so identical wording in the same context gives the same result.

---

[← CFO memo](6_cfo_memo.md) · [Bonus and insights →](8_bonus_and_insights.md)

### What the original regression checks missed

A later review asked for net revenue, GMV after refunds, a two-store forecast and half of refund liability. The chat returned gross GMV, refunds, current-footprint demand and paying-group margin respectively. I checked the financial definitions against the cost sheet and reconciled scenarios against the saved tables. [The added tests](../check_finance.py) cover those cases and related phrasing. The dashboard checks also read the latest visible reply. Passing 384 regression checks describes coverage of known examples only.

Review also caught a difference between the proposed test schedule and the financial scenario. Holding the fee constant, the test saves 56 store-nights over four weeks. Continuous consolidation saves 112. Notebook 4 and the CFO memo now separate both budgets.
