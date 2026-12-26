"""Regression tests for financial language, scenario scope and follow-up questions."""
from math import isclose

from check_ask import ask, connect

# Build the expected measures from source columns, separately from ask.METRICS.
REVENUE = '(.22 * (gmv - discount) + delivery_fee)'
NET = '(gmv - refund_amount)'
NIGHT = "created_at_ist >= '2026-09-28' AND order_hour < 4"
DAY = NIGHT.replace('< 4', '>= 4')
ORDERS = [
    [('What was total net revenue at night?', f'SUM({REVENUE})', NIGHT),
     ('per order instead', f'AVG({REVENUE})', NIGHT),
     ('and in Mumbai?', f'AVG({REVENUE})', NIGHT + " AND city='Mumbai'"),
     ('in total instead', f'SUM({REVENUE})', NIGHT + " AND city='Mumbai'")],
    [('What was our total night GMV after refunds?', f'SUM({NET})', NIGHT),
     ('per order instead', f'AVG({NET})', NIGHT),
     ('and by day?', f'AVG({NET})', DAY)],
    [('Total net night revenue after discounts', f'SUM({REVENUE})', NIGHT)],
    [('How much revenue after discounts did we earn at night?', f'SUM({REVENUE})', NIGHT)],
    [('Day net revenue per order', f'AVG({REVENUE})', DAY)],
    [('Net revenue per customer at night', f'SUM({REVENUE})/COUNT(DISTINCT customer_id)', NIGHT)],
    [('Average net GMV at night', f'AVG({NET})', NIGHT)],
    [('Night sales net of refunds', f'SUM({NET})', NIGHT)],
    [('GMV minus refunds at night in week 10', f'SUM({NET})', NIGHT + ' AND week_no=10')],
    [('What was night GMV less refunds in Gurgaon?', f'SUM({NET})', NIGHT + " AND city='Gurugram'")],
    [('Night gross revenue', 'SUM(gmv)', NIGHT)],
    [('Total refunds at night', 'SUM(refund_amount)', NIGHT)],
]
# Known forecast totals and margins are separately reconciled by verify.py.
SCENARIOS = [
    [('How many orders are forecast for Gurugram with two stores?', ask.ROLLOUT, 2282, 11272),
     ('And in Hyderabad?', ask.ROLLOUT, 2319, 19825),
     ('And all cities?', ask.ROLLOUT, 13645, 77170)],
    [('Forecast for Gurgaon', ask.BASELINE, 2476, -138953),
     ('with 2 stores instead?', ask.ROLLOUT, 2282, 11272)],
    [('Forecast with ₹25 fee for everyone', ask.FEE, 13645, -180430)],
    [('Forecast for the 12-store plan', ask.ROLLOUT, 13645, 77170)],
    [('How much is the alternating pilot expected to lose?', ask.PILOT, 13645, -51630)],
    [('Pilot margin in Gurugram', ask.PILOT, 2282, -53128)],
    [('Pilot margin in Hyderabad', ask.PILOT, 2319, -44575)],
    [('How many night orders are coming?', ask.BASELINE, 14152, -332795)],
    [('How many orders will Mumbai have next week?', ask.BASELINE, 1111, None)],
]
LIABILITY = [
    ('What happens to margin if Zippto pays half the refunds?', 50),
    ('What about 25%?', 25),
    ('At 0% refund liability?', 0),
    ('Zippto bears all refunds', 100),
    ('What if Zippto covers 75 percent of refunds?', 75),
    ('What if Zippto absorbs 41.5% of refunds?', 41.5),
    ('Margin if we bear 12% of the refunds', 12),
]
RETENTION = [
    ('Pilot margin at 90% retention', ask.PILOT, 'pilot_margin', -66064.85),
    ('Rollout margin at 90% retention', ask.ROLLOUT, 'rollout_margin', 48300.30),
    ('12-store forecast at 95% retention', ask.ROLLOUT, 'rollout_margin', 62735.15),
]
CLARIFY = [
    'What if Zippto pays 125% of refunds?', 'Zippto bears -10% of refunds',
    'Forecast night GMV with two stores', 'Forecast with 3 stores in Hyderabad',
    'Forecast with two stores in Mumbai', 'Forecast with 2 stores and free delivery',
    'Forecast total net revenue', 'How much revenue after refunds?',
    'What if Zippto pays half the refunds in Mumbai?', 'Pilot at 50% refund liability',
    'Pilot at 72% retention', 'Forecast for Hyderabad for six weeks',
    'Pilot at 90% retention and 50% refunds', 'Forecast for Chennai',
    'What if Zippto bears half of refunds with 16 stores?',
]


def check():
    con = connect()
    count = 0

    def run(q, kind, prior=None):
        nonlocal count
        plan = ask.understand(q, prior)
        assert plan['kind'] == kind, (q, plan)
        count += 1
        if kind == 'unknown':
            assert plan['why']
            return
        rows = con.execute(ask.to_sql(plan)).fetchall()
        assert rows, (q, plan)
        return plan, rows

    for dialog in ORDERS:
        prior = None
        for q, formula, where in dialog:
            prior, rows = run(q, 'measure', prior)
            expected = con.execute(f'SELECT {formula} FROM o WHERE {where}').fetchone()[0]
            assert len(rows) == len(rows[0]) == 1 and isclose(rows[0][0], expected), (q, prior, rows, expected)

    for dialog in SCENARIOS:
        prior = None
        for q, scenario, orders, margin in dialog:
            prior, rows = run(q, 'forecast', prior)
            assert prior['scenario'] == scenario and sum(r[1] for r in rows) == orders, (q, prior, rows)
            if margin is not None:
                assert sum(r[-1] for r in rows) == margin, (q, rows)

    prior = None
    for q, percent in LIABILITY:
        prior, rows = run(q, 'liability', prior)
        assert len(rows) == 1 and rows[0][0] == percent, (q, rows)
        assert abs(float(rows[0][1]) - (147171.08 - 354511.09 * percent/100)) < .011, (q, rows)

    for q, scenario, column, margin in RETENTION:
        plan, rows = run(q, 'retention')
        assert plan['scenario'] == scenario and len(rows) == 1, (q, plan)
        result = dict(zip([d[0] for d in con.description], rows[0]))
        assert isclose(result[column], margin), (q, result)

    for q in CLARIFY:
        run(q, 'unknown')

    _, rows = run('Which city has the most negative contribution margin per night order?', 'measure')
    assert rows[0][0] == 'Hyderabad' and round(rows[0][1], 2) == -52.14
    for q, column in [('Net revenue at night by city', REVENUE), ('Night GMV after refunds by city', NET)]:
        _, rows = run(q, 'measure')
        expected = con.execute(f'SELECT city, SUM({column}) FROM o WHERE {NIGHT} GROUP BY 1 ORDER BY 2 DESC').fetchall()
        assert len(rows) == 4 and all(a == b and isclose(x, y) for (a,x),(b,y) in zip(rows,expected))
    con.close()
    print(f'{count} financial language and scenario checks passed.')
    return True


if __name__ == '__main__':
    check()
