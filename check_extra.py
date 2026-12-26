"""Additional language checks. Compare results with SQL independent of the parser."""
from check_ask import ask, connect, value, split, repeat, at_night, NIGHT, LIVE

TOTAL = 'SUM(contribution_margin)'
AFTER = 'SUM(contribution_margin) - SUM(refund_amount)'
BEFORE = 'SUM(contribution_margin) + SUM(store_cost_share)'
DAY = LIVE + ' AND order_hour >= 4'
CASES = [
    [('What is the total night margin after refunds?', value(AFTER, NIGHT)),
     ('per order instead', value(f'({AFTER}) / COUNT(*)', NIGHT)),
     ('and in Mumbai', value(f'({AFTER}) / COUNT(*)', at_night("city = 'Mumbai'")))],
    [('Total margin before store cost at night', value(BEFORE, NIGHT)),
     ('per order instead', value(f'({BEFORE}) / COUNT(*)', NIGHT)),
     ('in total instead', value(BEFORE, NIGHT))],
    [('Which city lost the most money at night?', split('city', TOTAL, NIGHT, '2'))],
    [('Which city loses the most money per night order?', split('city', 'AVG(contribution_margin)', NIGHT, '2'))],
    [('Which city has the biggest total night loss?', split('city', TOTAL, NIGHT, '2'))],
    [('Total margin after refunds at night by city', split('city', AFTER, NIGHT, '2 DESC'))],
    [('Total night margin before store cost by city', split('city', BEFORE, NIGHT, '2 DESC'))],
    [('How much did we lose at night after refunds?', value(AFTER, NIGHT))],
    [('How much did we earn before store cost at night?', value(BEFORE, NIGHT))],
    [('Average margin after refunds by city at night', split('city', f'({AFTER}) / COUNT(*)', NIGHT, '2 DESC'))],
    [('Night repeat rate in Mumbai', repeat(at_night("city='Mumbai'")))],
    [('Day repeat rate in Hyderabad', repeat(DAY + " AND city='Hyderabad'"))],
    [('How many orders between 1am and 3am?', value('COUNT(*)', 'order_hour IN (1,2)'))],
    [('Night GMV in week 10', value('SUM(gmv)', at_night('week_no=10')))],
    [('Average order value at night in week 9', value('AVG(gmv)', at_night('week_no=9')))],
    [('Night refund rate in week 16', value('100*SUM(refund_amount)/SUM(gmv)', at_night('week_no=16')))],
    [('Night orders from Pune', 'unknown')], [('Night orders in Jaipur', 'unknown')],
    [('Night orders before launch by city', split('city', 'COUNT(*)', "order_hour<4 AND week_no<9"))],
    [('What is the day margin per order in Mumbai?', value('AVG(contribution_margin)', DAY+" AND city='Mumbai'"))],
    [('Total night revenue after refunds in Chennai', 'unknown')],
    [('Total night margin in Gurugram', value(TOTAL, at_night("city='Gurugram'")))],
    [('Total night discount for Mumbai', value('SUM(discount)', at_night("city='Mumbai'")))],
    [('Night rider cost in total', value('SUM(rider_cost)', NIGHT))],
    [('Total night store cost', value('SUM(store_cost_share)', NIGHT))],
    [('Night orders per customer in Hyderabad', value('COUNT(*) / COUNT(DISTINCT customer_id)', at_night("city='Hyderabad'")))],
    [('Total night loss after refunds in Bengaluru', value(AFTER, at_night("city='Bengaluru'")))],
    [('Total night margin after refunds before store cost', value(BEFORE+' - SUM(refund_amount)', NIGHT))],
    [('Night delivery margin per order before store cost after refunds', value(f'({BEFORE} - SUM(refund_amount))/COUNT(*)', NIGHT))],
    [('Total day margin after refunds', value(AFTER, DAY))],
    [('What was night AOV last week?', value('AVG(gmv)', at_night('week_no=16')))],
    [('How many night orders per assigned user in each experiment group?', 'experiment')],
]


def check():
    from math import isclose
    con = connect()
    failed = []
    for dialog in CASES:
        previous = None
        for question, expected in dialog:
            plan = ask.understand(question, previous)
            previous = plan
            if expected.startswith('SELECT'):
                rows = con.execute(ask.to_sql(plan)).fetchall() if plan['kind'] == 'measure' else None
                want = con.execute(expected).fetchall()
                ok = rows is not None and len(rows) == len(want) and all(
                    a[:-1] == b[:-1] and a[-1] is not None and isclose(float(a[-1]), float(b[-1]), abs_tol=1e-6)
                    for a, b in zip(rows, want))
            else:
                ok = plan['kind'] == expected
            if not ok:
                failed.append(question)
                print('DIFF', question, plan)
    count = sum(map(len, CASES))
    print(f'{count-len(failed)} of {count} additional checks passed.')
    return not failed


if __name__ == '__main__':
    raise SystemExit(not check())
