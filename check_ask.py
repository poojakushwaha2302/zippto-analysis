"""Asks the dashboard's "Ask the data" page a list of questions and checks every answer.

Usage, from the project folder:  py check_ask.py
Needs only duckdb. Each question about the orders has its own query here, written separately from the one the page builds,
and the two results must be the same. Questions answered from a saved result must reach the right one, and questions the
data cannot answer must be turned down. Reads Output/, writes nothing, and exits with 1 if any answer differs.
"""
import sys
from pathlib import Path

import duckdb

PROJECT = Path(__file__).resolve().parent
sys.path.insert(0, str(PROJECT / 'Dashboard'))
sys.dont_write_bytecode = True
import ask  # noqa: E402

NIGHT, LIVE = 'order_hour < 4', "created_at_ist >= '2026-09-28'"


def at_night(where):
    return f'{NIGHT} AND {where}'


def value(sql, where):
    return f'SELECT {sql} FROM o WHERE {where}'


def split(column, sql, where, order='1'):
    return f'SELECT {column}, {sql} FROM o WHERE {where} GROUP BY 1 ORDER BY {order}'


def repeat(where, column=None):
    keys = 'customer_id' + (f', {column}' if column else '')
    return (f"SELECT {column + ', ' if column else ''}100.0 * SUM(CASE WHEN n > 1 THEN 1 ELSE 0 END) / COUNT(*) FROM (SELECT {keys}, COUNT(*) AS n FROM o WHERE {where} GROUP BY {keys})"
            + (' GROUP BY 1 ORDER BY 2' if column else ''))


AOV, MARGIN, ORDERS = 'SUM(gmv) / COUNT(*)', 'SUM(contribution_margin) / COUNT(*)', 'COUNT(*)'
ON_TIME, REFUND = '100.0 * SUM(is_on_time) / COUNT(*)', '100.0 * SUM(refund_amount) / SUM(gmv)'
STORE_NIGHT = 'COUNT(*) / COUNT(DISTINCT store_id) / 56.0'

# Each list is one conversation. A question can lean on the one before it.
CONVERSATIONS = [
    # the brief's own questions, in everyday words
    [('How many delivered orders are there in all 16 weeks?', value(ORDERS, 'TRUE'))],
    [('Net GMV by city', split('city', 'SUM(gmv) - SUM(refund_amount)', LIVE, '2 DESC'))],
    [('What share of orders are night orders?', value(f'100.0 * SUM(CASE WHEN {NIGHT} THEN 1 ELSE 0 END) / COUNT(*)', LIVE))],
    [('Average order value, night vs day', split('day_part', AOV, LIVE, '2 DESC'))],
    [('On-time rate, day and night', split('day_part', ON_TIME, LIVE, '2 DESC'))],
    [('Contribution margin per order for night and day orders', split('day_part', MARGIN, LIVE, '2 DESC'))],
    [('Which city loses the most money at night?', split('city', 'SUM(contribution_margin)', NIGHT, '2'))],
    [('What is the night repeat rate?', repeat(NIGHT))],
    [('Refund rate, night or day', split('day_part', REFUND, LIVE, '2 DESC'))],
    [('How many duplicate rows were removed?', 'cleaning')],
    [('How many rows were in UTC?', 'cleaning')],
    [('How many night orders per assigned user did free delivery bring?', 'experiment')],
    # one measure, one or more limits
    [('Night orders by week in Mumbai', split('week_no', ORDERS, f"{NIGHT} AND city = 'Mumbai'"))],
    [('GMV by store in Hyderabad', split('store_id', 'SUM(gmv)', f"{LIVE} AND city = 'Hyderabad'", '2 DESC'))],
    [('Which hour is busiest?', split('order_hour', ORDERS, LIVE))],
    [('Orders at 8 pm in Bangalore', value(ORDERS, f"{LIVE} AND order_hour = 20 AND city = 'Bengaluru'"))],
    [('How many customers ordered at night in October?', value('COUNT(DISTINCT customer_id)', f"{NIGHT} AND order_date BETWEEN '2026-10-01' AND '2026-10-31'"))],
    [('Orders on 5 October', value(ORDERS, "order_date = '2026-10-05'"))],
    [('Orders before the launch by city', split('city', ORDERS, "created_at_ist < '2026-09-28'", '2 DESC'))],
    [('Average basket at night for the control group', value(AOV, f"{NIGHT} AND experiment_group = 'control'"))],
    [('Repeat rate at night by experiment group', repeat(NIGHT, 'experiment_group') + ' DESC')],
    [('Top 3 stores by night margin', split('store_id', MARGIN, NIGHT, '2 DESC') + ' LIMIT 3')],
    [('Worst 5 stores for margin at night', split('store_id', MARGIN, NIGHT, '2') + ' LIMIT 5')],
    [('Total margin at night', value('SUM(contribution_margin)', NIGHT))],
    [('How much did night delivery lose in total by city?', split('city', 'SUM(contribution_margin)', NIGHT, '2'))],
    [('Orders per store per night by city', split('city', STORE_NIGHT, NIGHT, '2 DESC'))],
    [('How long does delivery take at night?', value('MEDIAN(delivered_minutes)', NIGHT))],
    [('Rider cost by hour', split('order_hour', 'SUM(rider_cost) / COUNT(*)', LIVE))],
    [('Discount per order at night by promo code', split('promo_code', 'SUM(discount) / COUNT(*)', NIGHT, '2 DESC'))],
    [('Night margin by basket size', split("CASE WHEN gmv < 250 THEN '1. Under ₹250' WHEN gmv < 500 THEN '2. ₹250 to 499' WHEN gmv < 750 THEN '3. ₹500 to 749' ELSE '4. ₹750 and over' END", MARGIN, NIGHT))],
    [('Night orders under 250 rupees', value(ORDERS, f'{NIGHT} AND gmv < 250'))],
    [('Margin per order by hour band', split("CASE WHEN order_hour < 4 THEN '00-04 Night' WHEN order_hour < 10 THEN '06-10 Morning' WHEN order_hour < 14 THEN '10-14 Midday' WHEN order_hour < 18 THEN '14-18 Afternoon' WHEN order_hour < 22 THEN '18-22 Evening' ELSE '22-24 Late' END", MARGIN, LIVE))],
    [('Orders by weekday at night', split('isodow(order_date)', ORDERS, NIGHT))],
    [('Margin at night in the last four weeks', value(MARGIN, f"{NIGHT} AND week_start >= '2026-10-26'"))],
    [('Orders per customer by day', value('COUNT(*) * 1.0 / COUNT(DISTINCT customer_id)', f'{LIVE} AND NOT {NIGHT}'))],
    [('Refund rate at store SMUM02 at night', value(REFUND, f"{NIGHT} AND store_id = 'SMUM02'"))],
    [('compare bengaluru and mumbai margin at night', split('city', MARGIN, f"{NIGHT} AND city IN ('Bengaluru', 'Mumbai')", '2 DESC'))],
    [('Night orders by week and experiment group', f'SELECT week_no, experiment_group, COUNT(*) FROM o WHERE {NIGHT} GROUP BY ALL ORDER BY 1, 2')],
    [('GMV before and after launch', split('period', 'SUM(gmv)', 'TRUE', '2 DESC'))],
    # the same things asked in other ways
    [('are night orders profitable?', value(MARGIN, NIGHT))],
    [('which city makes money at night', split('city', MARGIN, NIGHT, '2 DESC'))],
    [('how much money do we lose per night order', value(MARGIN, NIGHT))],
    [('what is the busiest hour at night', split('order_hour', ORDERS, NIGHT))],
    [('which store has the most night orders', split('store_id', ORDERS, NIGHT, '2 DESC'))],
    [('worst city at night', split('city', MARGIN, NIGHT, '2'))],
    [('which promo code is used most', split('promo_code', ORDERS, LIVE, '2 DESC'))],
    [('orders in week 9 vs week 16', split('week_no', ORDERS, 'week_no IN (9, 16)'))],
    [('orders by store and hour', f'SELECT store_id, order_hour, COUNT(*) FROM o WHERE {LIVE} GROUP BY ALL ORDER BY 1, 2')],
    [('margin by city and hour band', f"SELECT city, CASE WHEN order_hour < 4 THEN '00-04 Night' WHEN order_hour < 10 THEN '06-10 Morning' WHEN order_hour < 14 THEN '10-14 Midday' WHEN order_hour < 18 THEN '14-18 Afternoon' WHEN order_hour < 22 THEN '18-22 Evening' ELSE '22-24 Late' END, {MARGIN} FROM o WHERE {LIVE} GROUP BY ALL ORDER BY 1, 2")],
    [('how many orders are late at night', value(ON_TIME, NIGHT))],
    [('what percentage of night customers order again', repeat(NIGHT))],
    [('how many people tried night delivery', value('COUNT(DISTINCT customer_id)', NIGHT))],
    [('show me the trend of night orders', split('week_no', ORDERS, NIGHT))],
    [('gmv in november', value('SUM(gmv)', "order_date >= '2026-11-01'"))],
    [('how many orders below 300', value(ORDERS, f'{LIVE} AND gmv < 300'))],
    [('how many riders work at night', value('COUNT(DISTINCT rider_id)', NIGHT))],
    [('how many stores are open at night', value('COUNT(DISTINCT store_id)', NIGHT))],
    [('did night delivery take orders from the day', split('period', ORDERS, f'NOT ({NIGHT})', '2 DESC'))],
    [("what's the net gmv of gurgaon", value('SUM(gmv) - SUM(refund_amount)', f"{LIVE} AND city = 'Gurugram'"))],
    # follow-ups that lean on the last answer
    [('Margin per order at night', value(MARGIN, NIGHT)),
     ('by city', split('city', MARGIN, NIGHT, '2 DESC')),
     ('only Gurugram', value(MARGIN, f"{NIGHT} AND city = 'Gurugram'")),
     ('by store', split('store_id', MARGIN, f"{NIGHT} AND city = 'Gurugram'", '2 DESC')),
     ('what about Mumbai?', split('store_id', MARGIN, f"{NIGHT} AND city = 'Mumbai'", '2 DESC')),
     ('and the order value?', split('store_id', AOV, f"{NIGHT} AND city = 'Mumbai'", '2 DESC'))],
    [('How many orders in Hyderabad?', value(ORDERS, f"{LIVE} AND city = 'Hyderabad'")),
     ('at night', value(ORDERS, f"{NIGHT} AND city = 'Hyderabad'")),
     ('by hour', split('order_hour', ORDERS, f"{NIGHT} AND city = 'Hyderabad'")),
     ('only at 02:00', value(ORDERS, "order_hour = 2 AND city = 'Hyderabad'")),
     ('all cities', value(ORDERS, 'order_hour = 2'))],
    [('On time rate by city', split('city', ON_TIME, LIVE, '2 DESC')),
     ('now for the free delivery group', split('city', ON_TIME, f"{LIVE} AND experiment_group = 'free_delivery'", '2 DESC')),
     ('in week 12', split('city', ON_TIME, "week_no = 12 AND experiment_group = 'free_delivery'", '2 DESC'))],
    # answers saved by the notebooks
    [('Why does night delivery lose money?', 'why'), ('What should Zippto do?', 'decision'), ('How many night orders are coming?', 'forecast'), ('and in Mumbai?', 'forecast')],
    [('Margin per order at night by city', split('city', MARGIN, NIGHT, '2 DESC')), ('Why?', 'why')],
    [('Forecast for December in Bengaluru', 'forecast')],
    [('Did free delivery work?', 'experiment'), ('Did the lift last?', 'novelty')],
    [('Is it a novelty effect?', 'novelty')],
    [('Do night users order more during the day too?', 'habit')],
    [('What if everyone paid the fee?', 'decision')],
    [('Why is night more on time?', 'why late')],
    [('What is contribution margin?', 'meaning')], [('What does GMV mean?', 'meaning')],
    [('should we close hyderabad', 'decision')], [('what happens if we charge everyone 25', 'decision')], [('margin at night with the fee', 'decision')],
    [('how many orders will we get next month in Hyderabad', 'forecast')], [('is the result significant', 'experiment')], [('how does the experiment look', 'experiment')],
    [('what is the difference between night and day', 'why')], [('why is hyderabad losing money', 'why')], [('what is break even', 'meaning')],
    # questions the data cannot answer
    [('Orders in Delhi', 'unknown')], [('Did rain change night orders?', 'unknown')], [('How do we compare with competitors?', 'unknown')], [('how many new customers', 'unknown')], [('hello there', 'unknown')], [('???', 'unknown')],
    # totals, shares, ranges, exceptions and other wordings that went wrong at some point, or were written to look for trouble
    [('Before discounts, what is the night order value?', value(AOV, NIGHT))],
    [('How many orders do we get per night?', value('COUNT(*) * 1.0 / COUNT(DISTINCT order_date)', NIGHT))],
    [('average daily orders by city', split('city', 'COUNT(*) * 1.0 / COUNT(DISTINCT order_date)', LIVE, '2 DESC'))],
    [('Night margin in Mumbai in week 12', value(MARGIN, at_night("city = 'Mumbai' AND week_no = 12")))],
    [('What do we earn on a daytime order?', value(MARGIN, f'{LIVE} AND order_hour >= 4'))],
    [('How much money did we refund at night?', value('SUM(refund_amount)', NIGHT))],
    [('Total discount given at night', value('SUM(discount)', NIGHT))],
    [('Total rider cost at night by city', split('city', 'SUM(rider_cost)', NIGHT, '2 DESC'))],
    [('Night spend per customer', value('SUM(gmv) / COUNT(DISTINCT customer_id)', NIGHT))],
    [('Margin per customer at night by experiment group', split('experiment_group', 'SUM(contribution_margin) / COUNT(DISTINCT customer_id)', NIGHT, '2 DESC'))],
    [('Orders per rider at night', value('COUNT(*) * 1.0 / COUNT(DISTINCT rider_id)', NIGHT))],
    [('Night margin excluding Hyderabad', value(MARGIN, at_night("city <> 'Hyderabad'")))],
    [('night orders in every city except Mumbai', split('city', ORDERS, at_night("city <> 'Mumbai'"), '2 DESC'))],
    [('Are night orders growing?', split('week_no', ORDERS, NIGHT))],
    [('How many orders in the first four weeks of night delivery at night?', value(ORDERS, at_night('week_no BETWEEN 9 AND 12')))],
    [('Night orders from week 9 to week 12', value(ORDERS, at_night('week_no BETWEEN 9 AND 12')))],
    [('Night orders in the last 2 weeks', value(ORDERS, at_night('week_no >= 15')))],
    [('Orders between 5 October and 11 October', value(ORDERS, "order_date BETWEEN '2026-10-05' AND '2026-10-11'"))],
    [('Margin on Saturday nights', value(MARGIN, at_night('isodow(order_date) = 6')))],
    [('How many night orders were refunded?', value('SUM(CASE WHEN refund_amount > 0 THEN 1 ELSE 0 END)', NIGHT))],
    [('What percent of orders are refunded at night?', value('100.0 * SUM(CASE WHEN refund_amount > 0 THEN 1 ELSE 0 END) / COUNT(*)', NIGHT))],
    [('What percentage of orders are delivered on time at night?', value(ON_TIME, NIGHT))],
    [('What percentage of night orders use a promo code?', value("100.0 * SUM(CASE WHEN promo_code <> 'NO_PROMO' THEN 1 ELSE 0 END) / COUNT(*)", NIGHT))],
    [('Which store is most profitable at night?', split('store_id', MARGIN, NIGHT, '2 DESC'))],
    [('How many orders does the average night customer place?', value('COUNT(*) * 1.0 / COUNT(DISTINCT customer_id)', NIGHT))],
    [('How many customers ordered more than once at night?', f'SELECT COUNT(*) FROM (SELECT customer_id FROM o WHERE {NIGHT} GROUP BY 1 HAVING COUNT(*) > 1)')],
    [('Night orders after 2 am', value(ORDERS, 'order_hour IN (2, 3)'))],
    [('Orders between 1 am and 3 am', value(ORDERS, 'order_hour IN (1, 2)'))],
    [('Orders after 10 pm', value(ORDERS, f'{LIVE} AND order_hour >= 22'))],
    [('How many stores lose money at night?', split('store_id', MARGIN, NIGHT, '2'))],
    [('How much would closing Gurugram save?', 'decision')],
    [('mumbai vs hyderabad on time rate at night', split('city', ON_TIME, at_night("city IN ('Mumbai', 'Hyderabad')"), '2 DESC'))],
    [('How is Mumbai doing at night?', value(MARGIN, at_night("city = 'Mumbai'")))],
    [('Is Bengaluru better than Mumbai at night?', split('city', MARGIN, at_night("city IN ('Bengaluru', 'Mumbai')"), '2 DESC'))],
    [('aov trend at night', split('week_no', AOV, NIGHT))],
    [('compare night order value across cities', split('city', AOV, NIGHT, '2 DESC'))],
    [('How many night orders did the control group place?', value(ORDERS, at_night("experiment_group = 'control'")))],
    [('Do free or paying customers order more at night?', split('experiment_group', 'COUNT(*) * 1.0 / COUNT(DISTINCT customer_id)', NIGHT, '2 DESC'))],
    [('Slowest store at night', split('store_id', 'MEDIAN(delivered_minutes)', NIGHT, '2 DESC, 1'))],
    [('How many night orders use NIGHT15?', value(ORDERS, at_night("promo_code = 'NIGHT15'")))],
    [('Night orders in september', value(ORDERS, at_night('month(order_date) = 9')))],
    [('night gmv per store', split('store_id', 'SUM(gmv)', NIGHT, '2 DESC'))],
    [('What is the median basket at night?', 'unknown')], [('Which payment method is used most?', 'unknown')], [('How old are our customers?', 'unknown')], [('tell me a joke', 'unknown')], [('How many orders came from the app?', 'unknown')],
    [('Which city should we focus on?', 'decision')], [('What is the main risk?', 'decision')],
    [('How many orders will Mumbai have next week?', 'forecast')], [('Did free delivery bring new customers?', 'experiment')], [('Was the experiment fair?', 'experiment')],
    [('Night orders', value(ORDERS, NIGHT)), ('and margin?', value(MARGIN, NIGHT)), ('in the last week', value(MARGIN, at_night('week_no = 16'))), ('compare with day', split('day_part', MARGIN, 'week_no = 16', '2 DESC'))],
    [('Refund rate at night by city', split('city', REFUND, NIGHT, '2 DESC')), ('and on-time rate', split('city', ON_TIME, NIGHT, '2 DESC')), ('without Mumbai', split('city', ON_TIME, at_night("city <> 'Mumbai'"), '2 DESC'))],
    [('Which city has the best repeat rate at night?', repeat(NIGHT, 'city') + ' DESC')],
    [('how many people order at night in hyderbad', value('COUNT(DISTINCT customer_id)', at_night("city = 'Hyderabad'")))],
    [('What did we lose at night in October?', value('SUM(contribution_margin)', at_night("month(order_date) = 10")))],
    [('Night orders on Sundays in Bengaluru', value(ORDERS, at_night("isodow(order_date) = 7 AND city = 'Bengaluru'")))],
    [('Revenue from night orders', value('SUM(gmv)', NIGHT))],
    [('What is the average basket on weekends?', split('isodow(order_date)', AOV, LIVE))],
    [('Orders from 6 pm to 10 pm in Mumbai', value(ORDERS, f"{LIVE} AND order_hour BETWEEN 18 AND 21 AND city = 'Mumbai'"))],
    [('How many orders above 1000 rupees at night?', value(ORDERS, at_night('gmv > 1000')))],
    [('What share of night orders come from Bengaluru?', value("100.0 * SUM(CASE WHEN city = 'Bengaluru' THEN 1 ELSE 0 END) / COUNT(*)", NIGHT))],
    [('What share of night orders are under 250?', value('100.0 * SUM(CASE WHEN gmv < 250 THEN 1 ELSE 0 END) / COUNT(*)', NIGHT))],
    [('share of orders by city', f'SELECT city, 100.0 * COUNT(*) / (SELECT COUNT(*) FROM o WHERE {LIVE}) FROM o WHERE {LIVE} GROUP BY 1 ORDER BY 2 DESC')],
    [('How many orders does a night store need to break even?', value('2300 / AVG(contribution_margin + store_cost_share)', NIGHT))],
    [('break even orders by city', split('city', '2300 / AVG(contribution_margin + store_cost_share)', NIGHT, '2 DESC'))],
    [('night margin after refunds by city', split('city', 'AVG(contribution_margin - refund_amount)', NIGHT, '2 DESC'))],
    [('average delivery minutes in week 10 at night', value('MEDIAN(delivered_minutes)', at_night('week_no = 10')))],
    [('Which week had the lowest night margin?', split('week_no', MARGIN, NIGHT))],
    [('Orders since 9 November by city', split('city', ORDERS, "order_date >= '2026-11-09'", '2 DESC'))],
    [('Margin per night in Gurugram', value('SUM(contribution_margin) / COUNT(DISTINCT order_date)', at_night("city = 'Gurugram'")))],
    [('Which stores have the worst refund rate at night?', split('store_id', REFUND, NIGHT, '2 DESC'))],
    [('Do bigger baskets earn more at night?', split("CASE WHEN gmv < 250 THEN '1. Under ₹250' WHEN gmv < 500 THEN '2. ₹250 to 499' WHEN gmv < 750 THEN '3. ₹500 to 749' ELSE '4. ₹750 and over' END", MARGIN, NIGHT))],
    [('does the promo code increase order value at night', split('promo_code', AOV, NIGHT, '2 DESC'))],
    [('Bengaluru vs Mumbai vs Gurugram night orders', split('city', ORDERS, at_night("city IN ('Bengaluru', 'Mumbai', 'Gurugram')"), '2 DESC'))],
    [('What is the total store cost at night in Mumbai?', value('SUM(store_cost_share)', at_night("city = 'Mumbai'")))],
    [('on time rate in the morning', value(ON_TIME, f'{LIVE} AND order_hour BETWEEN 6 AND 9'))],
    [('Did night orders drop after the first week?', split('week_no', ORDERS, NIGHT))],
    [('How many orders did paying customers place at night in the last week?', value(ORDERS, at_night("experiment_group = 'control' AND week_no = 16")))],
    [('What is the refund amount by day and night?', split('day_part', 'SUM(refund_amount)', LIVE, '2 DESC'))],
    [('gmv per night', value('SUM(gmv) / COUNT(DISTINCT order_date)', NIGHT))],
    [('which hour loses the most money', split('order_hour', 'SUM(contribution_margin)', LIVE))],
    [('is night delivery worth it?', 'decision')], [('Should we stop free delivery?', 'decision')], [('What do you recommend for Mumbai?', 'decision')],
    [('Expected orders in the coming weeks', 'forecast')], [('Was the lift just novelty?', 'novelty')], [('Do night customers buy more during the day?', 'habit')],
    [('How much money was lost because of free delivery?', 'experiment')], [('Why are Gurugram stores losing money at night?', 'why')], [('What does repeat rate mean?', 'meaning')],
    [('How many cancelled orders were removed?', 'cleaning')], [('Which products sell most at night?', 'unknown')], [('What is the capital of India?', 'unknown')], [('How many riders quit?', 'unknown')], [('Orders in Pune last week', 'unknown')],
    [('Night margin in Mumbai', value(MARGIN, at_night("city = 'Mumbai'"))), ('what about Hyderabad', value(MARGIN, at_night("city = 'Hyderabad'"))), ('by week', split('week_no', MARGIN, at_night("city = 'Hyderabad'"))), ('total instead', split('week_no', 'SUM(contribution_margin)', at_night("city = 'Hyderabad'")))],
    [('Orders at night by store in Bengaluru', split('store_id', ORDERS, at_night("city = 'Bengaluru'"), '2 DESC')), ('only week 16', split('store_id', ORDERS, at_night("city = 'Bengaluru' AND week_no = 16"), '2 DESC')), ('and customers?', split('store_id', 'COUNT(DISTINCT customer_id)', at_night("city = 'Bengaluru' AND week_no = 16"), '2 DESC'))],
    [('Which city has the highest refund rate at night?', split('city', REFUND, NIGHT, '2 DESC'))],
    [('How many night orders in Gurugram between 2 am and 4 am?', value(ORDERS, "order_hour IN (2, 3) AND city = 'Gurugram'"))],
    [('Total GMV in Hyderabad since launch', value('SUM(gmv)', f"{LIVE} AND city = 'Hyderabad'"))],
    [('orders by hour on fridays', split('order_hour', ORDERS, f'{LIVE} AND isodow(order_date) = 5'))],
    [('average order value for baskets over 500 at night', value(AOV, at_night('gmv > 500')))],
    [('how fast are deliveries in bombay at night', value('MEDIAN(delivered_minutes)', at_night("city = 'Mumbai'")))],
    [('What did we earn during the day in Bengaluru?', value('SUM(contribution_margin)', f"{LIVE} AND order_hour >= 4 AND city = 'Bengaluru'"))],
    [('What share of customers come back at night?', repeat(NIGHT))],
    [('compare night margin in week 9 and week 16', split('week_no', MARGIN, at_night('week_no IN (9, 16)')))],
    [('How many night orders had a discount?', value(ORDERS, at_night("promo_code <> 'NO_PROMO'")))],
    [('Night orders per customer by city', split('city', 'COUNT(*) * 1.0 / COUNT(DISTINCT customer_id)', NIGHT, '2 DESC'))],
    [('Is night delivery slower than day?', split('day_part', 'MEDIAN(delivered_minutes)', LIVE, '2 DESC'))],
    [('Which three stores have the most night orders?', split('store_id', ORDERS, NIGHT, '2 DESC') + ' LIMIT 3')],
    [('daily gmv in Mumbai', value('SUM(gmv) / COUNT(DISTINCT order_date)', f"{LIVE} AND city = 'Mumbai'"))],
    [('customers who ordered at night in the first week', value('COUNT(DISTINCT customer_id)', at_night('week_no = 9')))],
    [('How much discount did we give in Mumbai at night?', value('SUM(discount)', at_night("city = 'Mumbai'")))],
    [('Night on-time rate from 5 to 18 October', value(ON_TIME, at_night("order_date BETWEEN '2026-10-05' AND '2026-10-18'")))],
    [('Do orders under 250 lose money at night?', value(MARGIN, at_night('gmv < 250')))],
    [('net gmv per week', split('week_no', 'SUM(gmv) - SUM(refund_amount)', LIVE))],
    [('How many riders deliver at night in each city?', split('city', 'COUNT(DISTINCT rider_id)', NIGHT, '2 DESC, 1'))],
    [('Average night order value without a promo code', value(AOV, at_night("promo_code = 'NO_PROMO'")))],
    [('store with the highest gmv at night', split('store_id', 'SUM(gmv)', NIGHT, '2 DESC'))],
    [('refunds per week at night', split('week_no', REFUND, NIGHT))],
    [('What would happen if we charged everyone?', 'decision')], [('Will demand go up in December?', 'forecast')], [('Is free delivery a waste of money?', 'experiment')], [('Does the effect of free delivery fade?', 'novelty')],
    [('What is the average order value?', value(AOV, LIVE))], [('What is GMV?', 'meaning')], [('Why do we lose money in Mumbai at night?', 'why')], [('How did you clean the data?', 'cleaning')],
    [('What was the temperature at night?', 'unknown')], [('Which drinks are popular?', 'unknown')], [('who is the CEO', 'unknown')], [('Which customer spent the most?', 'unknown')],
    [('GMV by city at night', split('city', 'SUM(gmv)', NIGHT, '2 DESC')), ('and for day', split('city', 'SUM(gmv)', f'{LIVE} AND order_hour >= 4', '2 DESC')), ('just Mumbai', value('SUM(gmv)', f"{LIVE} AND order_hour >= 4 AND city = 'Mumbai'"))],
    [('On-time rate at night', value(ON_TIME, NIGHT)), ('for each store', split('store_id', ON_TIME, NIGHT, '2 DESC')), ('worst 3', split('store_id', ON_TIME, NIGHT, '2') + ' LIMIT 3')],
    [('How is the night margin in Bengaluru?', value(MARGIN, at_night("city = 'Bengaluru'")))],
    [('Number of orders placed after midnight in Mumbai', value(ORDERS, at_night("city = 'Mumbai'")))],
    [('Which city gives the biggest discounts at night?', split('city', 'SUM(discount) / COUNT(*)', NIGHT, '2 DESC'))],
    [('How many unique customers since launch?', value('COUNT(DISTINCT customer_id)', LIVE))],
    [('Night orders for each day of the week', split('isodow(order_date)', ORDERS, NIGHT))],
    [('What time do people order most?', split('order_hour', ORDERS, LIVE))],
    [('Are Mumbai night orders going down?', split('week_no', ORDERS, at_night("city = 'Mumbai'")))],
    [('average delivery time during the day', value('MEDIAN(delivered_minutes)', f'{LIVE} AND order_hour >= 4'))],
    [('What fraction of night orders are late?', value(ON_TIME, NIGHT))],
    [('gross sales by city last week', split('city', 'SUM(gmv)', 'week_no = 16', '2 DESC'))],
    [('Which store has the fewest night orders?', split('store_id', ORDERS, NIGHT, '2'))],
    [('how much does a night order make in Mumbai without the store cost', value('AVG(contribution_margin + store_cost_share)', at_night("city = 'Mumbai'")))],
    [('Orders in the first week of October', value(ORDERS, "order_date BETWEEN '2026-10-01' AND '2026-10-07'"))],
    [('Night GMV of store SGUR02', value('SUM(gmv)', at_night("store_id = 'SGUR02'")))],
    [('average night basket for customers with free delivery', value(AOV, at_night("experiment_group = 'free_delivery'")))],
    [('How profitable are day orders?', value(MARGIN, f'{LIVE} AND order_hour >= 4'))],
    [('How many people used NIGHT15?', value('COUNT(DISTINCT customer_id)', f"{LIVE} AND promo_code = 'NIGHT15'"))],
    [('Do weekends sell more at night?', split('isodow(order_date)', ORDERS, NIGHT))],
    [('refund rate for orders above 750 at night', value(REFUND, at_night('gmv > 750')))],
    [('Is Mumbai or Hyderabad busier at night?', split('city', ORDERS, at_night("city IN ('Mumbai', 'Hyderabad')"), '2 DESC'))],
    [('rank the cities by night on time rate', split('city', ON_TIME, NIGHT, '2 DESC'))],
    [('How much did night delivery cost us in total?', value('SUM(contribution_margin)', NIGHT))],
    [('How many orders were placed in total?', value(ORDERS, LIVE))],
    [('total night profit without Gurugram and Hyderabad', value('SUM(contribution_margin)', at_night("city IN ('Bengaluru', 'Mumbai')")))],
    [('What should we do about Hyderabad?', 'decision')], [('How sure are you about the forecast?', 'forecast')], [('Did giving free delivery pay off?', 'experiment')], [('Does night delivery build a daytime habit?', 'habit')],
    [('Why is Bengaluru better than the others at night?', 'why')], [('What is break-even?', 'meaning')], [('Were there duplicates in the data?', 'cleaning')],
    [('How many employees does Zippto have?', 'unknown')], [('What is the profit in Chennai?', 'unknown')], [('Which festival had most orders?', 'unknown')], [('good morning', 'unknown')],
    [('Night margin by city', split('city', MARGIN, NIGHT, '2 DESC')), ('and in October', split('city', MARGIN, at_night('month(order_date) = 10'), '2 DESC')), ('same for order value', split('city', AOV, at_night('month(order_date) = 10'), '2 DESC'))],
]


def connect():
    con, output = duckdb.connect(), (PROJECT / 'Output').as_posix()
    con.execute(f"CREATE TABLE o AS SELECT * FROM read_csv('{output}/orders_clean.csv', header=true)")
    bands = ' '.join(f"WHEN order_hour < {int(name[3:5])} THEN '{name}'" for name in ask.BANDS)
    con.execute(f'CREATE VIEW orders AS SELECT *, CASE {bands} END AS hour_band FROM o')
    con.execute(f"CREATE TABLE users AS SELECT * FROM read_csv('{output}/experiment_users.csv', header=true)")
    for name in ('night_forecast', 'forecast_plans', 'experiment_results', 'experiment_by_week', 'data_quality', 'refund_sensitivity', 'pilot_budget', 'pilot_sensitivity'):
        con.execute(f"CREATE TABLE {name} AS SELECT * FROM read_csv('{output}/{name}.csv', header=true)")
    return con


def same(rows, expected):
    """The same number of rows, and the same values in the same order. The names in a row are compared when both are text."""
    if len(rows) != len(expected) or not rows:
        return False
    for row, other in zip(rows, expected):
        if len(row) != len(other) or row[:-1] != other[:-1]:
            return False
        if abs(float(row[-1]) - float(other[-1])) > 1e-6 * max(1, abs(float(other[-1]))):
            return False
        if any(isinstance(a, str) and isinstance(b, str) and a != b for a, b in zip(row[:-1], other[:-1])):
            return False
    return True


def check(show=True):
    con, passed, total = connect(), 0, 0
    for conversation in CONVERSATIONS:
        before = None
        for question, expected in conversation:
            plan = ask.understand(question, before)
            if expected.startswith('SELECT'):
                ok = plan['kind'] == 'measure' and same(con.execute(ask.to_sql(plan)).fetchall(), con.execute(expected).fetchall())
            else:
                ok = plan['kind'] == expected and (expected in ('meaning', 'unknown') or len(con.execute(ask.to_sql(plan)).fetchall()) > 0)
            before = plan if plan['kind'] != 'unknown' else before
            passed, total = passed + ok, total + 1
            if show or not ok:
                print(f"{'OK  ' if ok else 'DIFF'} {question}" + ('' if ok else f'   {plan}'))
    print(f'\n{passed} of {total} regression checks passed, in {len(CONVERSATIONS)} conversations.')
    return passed, total


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    right, asked = check()
    sys.exit(right != asked)
