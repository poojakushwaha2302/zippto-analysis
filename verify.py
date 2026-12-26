"""Run from the project root. Reads saved data. Pass --rebuild to run the notebooks first."""
import argparse
import csv
import os
from pathlib import Path
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parent
os.chdir(ROOT)
sys.path.insert(0, str(ROOT / 'Dashboard'))
sys.dont_write_bytecode = True


def run(script):
    subprocess.run([sys.executable, '-B', script], check=True)


def data_checks():
    import duckdb
    import json
    con = duckdb.connect()
    for file in sorted(Path('Output').glob('*.csv')):
        con.execute(f"CREATE TABLE {file.stem} AS FROM read_csv('{file.as_posix()}')")
    def one(query):
        return con.execute(query).fetchone()
    assert one("SELECT COUNT(*),COUNT(DISTINCT order_id),COUNT(contribution_margin) FROM orders_clean") == (316981,)*3
    assert one('SELECT COUNT(*),SUM(fixed_cost),SUM(idle_cost),SUM(orders) FROM store_nights') == (896,2060800,0,29343)
    assert one('SELECT COUNT(*),SUM(orders) FROM unit_economics') == (24,173726)
    assert one("SELECT SUM(mismatches),SUM(night_orders) FROM fee_compliance") == (0,29343)
    assert one("SELECT COUNT(*),SUM(night_orders_since_launch) FROM experiment_users") == (42000,29343)
    assert one("SELECT ROUND(SUM(margin),0), SUM(orders) FROM forecast_plans WHERE plan='₹25 fee and fewer stores'") == (77170,13645)
    assert one("SELECT ROUND(total_margin,0),ROUND(Gurugram,0) FROM retention_sensitivity WHERE retained_pct=90") == (48300,-2735)
    assert one("SELECT ROUND(margin,0),break_even_pct FROM refund_sensitivity WHERE liability_pct=50") == (-30084,41.51)
    assert one("SELECT COUNT(*) FROM store_scenarios JOIN forecast_plans USING(plan,city) WHERE expected=orders_per_store_night") == (12,)
    # Reconstruct the schedule using physical store counts, independent of the
    # exported budget. Repeat the baseline backtest directly from delivered rows.
    assert one("SELECT COUNT(*), SUM(store_nights), SUM(fixed_cost), SUM(pilot_margin), SUM(rollout_margin) FROM pilot_budget") == (4,392,901600,-51630,77170)
    assert one("""SELECT COUNT(*) FROM pilot_budget b JOIN forecast_plans f USING(city)
        WHERE f.plan='₹25 fee for everyone' AND (b.orders<>f.orders OR
            b.two_store_nights <> IF(b.city IN ('Gurugram','Hyderabad'),14,0)
            OR b.four_store_nights + b.two_store_nights <> 28
            OR b.store_nights <> 4*b.four_store_nights + 2*b.two_store_nights
            OR b.fixed_cost <> b.store_nights*2300
            OR b.pilot_margin <> f.margin + (112-b.store_nights)*2300)""") == (0,)
    assert one("""SELECT COUNT(*) FROM pilot_sensitivity p JOIN retention_sensitivity r USING(retained_pct)
                  WHERE p.fee_margin=-180430 AND p.rollout_margin=r.total_margin
                    AND ABS(p.pilot_margin - (r.total_margin-180430)/2) < 0.006""") == (5,)
    assert one("""SELECT COUNT(*) FROM pilot_thresholds t JOIN pilot_budget USING(city)
        WHERE min_deliveries=38*2*14 AND abs(floor_pct-212800.0/orders)<0.001
        AND abs(break_even_pct-12880000.0/(rollout_margin+128800))<0.001
        AND NOT passes_floor_at_90 AND orders_per_store_at_90<38 AND floor_pct>break_even_pct""") == (2,)
    assert one("SELECT COUNT(*),COUNT(DISTINCT (city,origin_week)) FROM forecast_totals") == (10,10)
    for city, origin, first, last, forecast, actual, err, pct in con.execute('SELECT * FROM forecast_totals').fetchall():
        assert origin in (11,12) and (first,last)==(origin+1,origin+4)
        expected, seen = con.execute("""SELECT 4*COUNT(*) FILTER (WHERE week_no=?),
            COUNT(*) FILTER(WHERE week_no BETWEEN ? AND ?) FROM orders_clean
            WHERE order_hour<4 AND (?='All cities' OR city=?)""",[origin,first,last,city,city]).fetchone()
        assert (forecast, actual, err, pct) == (expected, seen, expected-seen, round(100*abs(expected-seen)/seen,2))
    print('Pilot budget, retention thresholds and all ten cumulative backtests passed.')
    assert one("SELECT COUNT(*) FROM orders_clean WHERE order_hour IN (4,5)") == (0,)
    # Rebuild every delivered order independently of the notebook, using store city,
    # timestamp suffix and a fixed 56-night charge for the aggregate margin.
    con.execute("""
        CREATE TEMP TABLE raw AS
        SELECT *, replace(replace(created_at,'T',' '),'Z','')::TIMESTAMP +
            IF(ends_with(created_at,'Z'),INTERVAL '330 minutes',INTERVAL '0 minutes') AS placed
        FROM read_csv('Data/orders.csv', all_varchar=true)
        QUALIFY row_number() OVER(PARTITION BY order_id ORDER BY source_system DESC)=1
    """)
    con.execute("""
        CREATE TEMP TABLE audit AS
        SELECT a.order_id,a.customer_id,s.city,a.placed, a.gmv::DOUBLE AS basket,
               -coalesce(b.gmv::DOUBLE,0) AS refund, a.delivered_minutes::DOUBLE <= a.promised_minutes::DOUBLE AS timely,
               .22*(a.gmv::DOUBLE-a.discount::DOUBLE)+a.delivery_fee::DOUBLE-c.rider_cost_per_order-7 AS earned
        FROM raw a LEFT JOIN raw b ON a.order_id||'-R'=b.order_id
        JOIN 'Data/stores.csv' s ON a.store_id=s.store_id
        JOIN 'Data/cost_rider_by_hour.csv' c ON hour(a.placed)=c.hour
        WHERE a.status='DELIVERED' AND a.is_test='False'
    """)
    assert one("""SELECT COUNT(*) FROM audit a FULL JOIN orders_clean o USING(order_id)
        WHERE a.order_id IS NULL OR o.order_id IS NULL OR a.placed IS DISTINCT FROM o.created_at_ist
        OR a.city IS DISTINCT FROM o.city OR a.basket IS DISTINCT FROM o.gmv OR a.refund IS DISTINCT FROM o.refund_amount
        OR a.timely IS DISTINCT FROM o.is_on_time::BOOLEAN OR a.customer_id IS DISTINCT FROM o.customer_id
        OR (hour(a.placed)<4) IS DISTINCT FROM (o.day_part='Night')
        OR (a.placed >= '2026-09-28') IS DISTINCT FROM (o.period='Since launch')
        OR abs(a.earned - o.contribution_margin - o.store_cost_share) > 1e-6""") == (0,)
    assert one("SELECT ROUND(SUM(earned)-16*56*2300,0), ROUND(SUM(earned-refund)-16*56*2300,0) FROM audit WHERE hour(placed)<4") == (-631513,-1010512)
    assert one("SELECT COUNT(*) FROM orders_clean JOIN 'Data/experiment_assignment.csv' a USING(customer_id) WHERE a.experiment_group IS DISTINCT FROM orders_clean.experiment_group") == (0,)
    for p in Path('Notebooks').glob('*.ipynb'):
        cells = [c for c in json.loads(p.read_text())['cells'] if c['cell_type']=='code']
        assert [c['execution_count'] for c in cells] == list(range(1,len(cells)+1)), p
        assert not any(o['output_type']=='error' for c in cells for o in c['outputs']), p
    for p in [Path('README.md'), *Path('Documentation').glob('*.md')]:
        for pair in re.findall(r'\]\(([^)]+)\)|href="([^"]+)"', p.read_text()):
            link = pair[0] or pair[1]
            if '://' in link:
                continue
            filename, _, fragment = link.partition('#')
            target = p.parent / filename if filename else p
            assert target.exists(), (p, link)
            if fragment and target.suffix == '.md':
                headings = re.findall(r'^#+ (.+)$', target.read_text(), flags=re.M)
                anchors = {re.sub(r'[^\w -]', '', h.lower()).replace(' ', '-') for h in headings}
                assert fragment in anchors, (p, link)
    print('Raw order reconciliation, store-night costs, assignments, notebooks and file links passed.')


def dashboard_checks():
    from datetime import date, timedelta
    import duckdb
    from streamlit.testing.v1 import AppTest
    import look
    con = duckdb.connect()
    con.execute("CREATE TABLE o AS FROM 'Output/orders_clean.csv'")
    app = AppTest.from_file('Dashboard/app.py', default_timeout=35).run()
    def body():
        assert not app.exception, [e.message for e in app.exception]
        return ' '.join(x.proto.body for x in app.get('html'))
    for page in sorted(Path('Dashboard/views').glob('*.py')):
        app.switch_page('views/'+page.name).run()
        body()
    app.switch_page('views/overview.py').run()
    cases = [(None,None,None,9,16), ('Mumbai','00-04 Night','control',9,10),
             ('Hyderabad',None,'free_delivery',1,16), ('Bengaluru','10-14 Midday',None,2,5),
             ('Gurugram','22-24 Late','control',16,16), (None,'00-04 Night',None,9,16),
             (None,'18-22 Evening','free_delivery',11,14)]
    for city, band, group, start, end in cases:
        filters = [f'week_no BETWEEN {start} AND {end}']
        for key, val in [('cities',city),('bands',band),('groups',group)]:
            app.pills(key=key).set_value([val] if val else [])
        if city:
            filters.append(f"city='{city}'")
        if group:
            filters.append(f"experiment_group='{group}'")
        if band:
            filters.append(f"order_hour BETWEEN {int(band[:2])} AND {int(band[3:5])-1}")
        app.slider(key='weeks').set_value(tuple(date(2026,8,3)+timedelta(weeks=w-1) for w in (start,end)))
        app.run()
        html = body()
        n,gmv,aov,margin,repeat,timely = con.execute(f"""
            WITH selected AS (SELECT *,count(*) OVER(PARTITION BY customer_id) AS n FROM o WHERE {' AND '.join(filters)})
            SELECT count(*),sum(gmv),avg(gmv),avg(contribution_margin),
                   100*count(DISTINCT customer_id) FILTER(WHERE n>1)/count(DISTINCT customer_id),100*avg(is_on_time)
            FROM selected""").fetchone()
        for val in [f'{n:,}',look.big_rupees(gmv),look.big_rupees(aov),look.big_rupees(margin),f'{repeat:.2f}%',f'{timely:.2f}%']:
            assert f'<p>{val}</p>' in html, (filters,val,html[html.find('class="zk'):][:500])
    app.switch_page('views/decision.py').run()
    for item in ['−₹51,630','₹77,170','₹128,800','93.3%','91.8%','1,064','2 percentage points']:
        assert item in body(), item
    app.switch_page('views/forecast.py').run()
    with open('Output/forecast_plans.csv') as f:
        plans=list(csv.DictReader(f))
    for plan in dict.fromkeys(r['plan'] for r in plans):
        for city in ['All cities','Bengaluru','Mumbai','Gurugram','Hyderabad']:
            app.segmented_control(key='forecast_plan').set_value(plan)
            app.segmented_control(key='forecast_city').set_value(city)
            app.run()
            html=body()
            selected=[r for r in plans if r['plan']==plan and city in ('All cities',r['city'])]
            target=sum(int(r['orders']) for r in selected)
            assert f'{target:,} night orders · {city}' in html
            if city == 'All cities':
                assert all(v in html for v in ['15,164','14,302','6.03%','0.28%'])
            if plan == '₹25 fee and fewer stores':
                assert '−₹51,630' in html and '−₹66,065' in html
            assert f"{selected[0]['orders_per_store_night']} orders per store" in html
    app.switch_page('views/ask_the_data.py').run()
    for question, answer in [('Night margin by city before launch','No orders match'),('why?','No matching orders'),
                             ('Which city loses the most money at night?','Gurugram, −₹265,380'),
                             ('per order instead','Hyderabad, −₹52.14'),
                             ('What is the total night margin after refunds?', '−₹1,010,511.71'),
                             ('What was total net revenue at night?', '₹3,336,581.57'),
                             ('What was our total night GMV after refunds?', '₹13,561,155.98'),
                             ('How many orders are forecast for Gurugram with two stores?', '2,282 night orders'),
                             ('and in Hyderabad?', '2,319 night orders'),
                             ('What happens to margin if Zippto pays half the refunds?', '−₹30,084.46'),
                             ('What about 25%?', '₹58,543.31'),
                             ('What if Zippto pays half the refunds in Mumbai?', 'modelled for all four cities'),
                             ('What is the margin of the alternating pilot?', '−₹51,630'),
                             ('Pilot margin at 90% retention', '−₹66,065'),
                             ('Rollout margin at 90% retention', '₹48,300'),
                             ('What is the baseline forecast?', '14,152 night orders'),
                             ('How many orders will Mumbai have next week?', '1,111 night orders'),
                             ('Forecast with three stores', 'Which plan do you want?'),
                             ('Night GMV post-refunds', '₹13,561,155.98'),
                             ('GMV after deducting refunds at night', '₹13,561,155.98'),
                             ('How many orders are expected in Hyderabad after reducing stores from 4 to 2?', '2,319 night orders'),
                             ('Gurugram forecast with ₹25 and four stores', '−₹117,528'),
                             ('If we retain 90% of orders in the pilot what happens to margin?', '−₹66,065'),
                             ('How much would we save by closing two stores in Gurugram?', 'Savings depend'),
                             ('What is net GMV per assigned user?', 'active customer'),
                             ('Which city has the most negative contribution margin per night order?', 'Worst: <b>Hyderabad, −₹52.14') ]:
        app.chat_input[0].set_value(question).run()
        body()
        reply = [node.proto.body for node in app.get('html') if node.proto.body.startswith('<p class="zsay')][-1]
        assert answer in reply, (question, answer, reply)
    # Paste every official prompt, including its full parenthetical definition.
    # Scope assertions to the newest turn so an earlier successful reply cannot mask an error.
    required = [
        ['316,981'], ['Bengaluru', '₹32,123,771.74', 'Hyderabad', '₹16,815,852.52'],
        ['16.89%'], ['₹475.08','₹575.30'], ['80.31%','66.58%'],
        ['−₹21.52','₹97.17'], ['Worst: <b>Hyderabad, −₹52.14'], ['85.72%'],
        ['2.72%','1.81%'], ['3,702'], ['102,224'], ['0.7467','0.6501','14.85%']]
    with open('Output/answer_table.csv', encoding='utf-8-sig') as f:
        prompts = list(csv.DictReader(f))
    for item, expected in zip(prompts, required, strict=True):
        app.chat_input[0].set_value(item['question']).run()
        body()
        reply = [node.proto.body for node in app.get('html') if node.proto.body.startswith('<p class="zsay')][-1]
        assert all(v in reply for v in expected), (item['question_no'], expected, reply)
    print('All 12 official prompts matched the latest rendered chat response.')
    print('Nine pages, seven filter combinations, 15 forecast selections and chat regressions passed.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--rebuild', action='store_true')
    if parser.parse_args().rebuild:
        run('run_notebooks.py')
    data_checks()
    run('check_answers.py')
    import check_ask
    passed, total = check_ask.check(show=False)
    assert passed == total == 291
    run('check_extra.py')
    run('check_finance.py')
    dashboard_checks()
