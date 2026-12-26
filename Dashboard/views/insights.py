"""Insights: findings beyond the 12 questions. Worked out in notebooks 2 to 4, eight weeks since launch."""
import altair as alt
import pandas as pd
import streamlit as st

import look
from data import query, saved
from look import DAY, INK, MUTED, NIGHT, rupees

state = st.session_state
if 'open_page' in state:   # set by a click below. A page can only be opened from here, not from inside the click itself
    st.switch_page(state.pop('open_page'))


def open_store(mark):
    state.update(city=mark['city'], store=mark['store_id'], hour=None, open_page='views/drill_down.py')


NIGHTS, STORE_COST = 56, 2300   # eight weeks, and the cost of one store for one night
users = saved('experiment_users')
is_night = users['night_orders_since_launch'] > 0   # a night customer placed at least one night order
look.title('Beyond the 12 questions', 'All cities · Eight weeks since launch unless indicated.')

# ---------- basket size and the promo code ----------
left, right = st.columns(2)
with left, look.card('baskets'):
    look.head('The smallest night baskets lose money on their own', 'What a night order earns before the store cost, by basket size, ₹. Click a bar for its numbers.')
    baskets = query("""SELECT CASE WHEN gmv < 250 THEN 'Under ₹250' WHEN gmv < 500 THEN '₹250 to 499' WHEN gmv < 750 THEN '₹500 to 749' ELSE '₹750 and over' END AS basket, MIN(gmv) AS smallest,
                              COUNT(*) AS orders, AVG(contribution_margin + store_cost_share) AS each, SUM(contribution_margin + store_cost_share) AS total, AVG(contribution_margin) AS after_store
                       FROM orders WHERE day_part = 'Night' GROUP BY 1 ORDER BY 2""")
    picked = state.setdefault('basket', 'Under ₹250')
    baskets['label'], baskets['on'] = baskets['each'].map(rupees), baskets['basket'] == picked
    look.show_clickable(look.bars(baskets, 'each', 'basket', [alt.Tooltip('basket:N', title='Basket'), alt.Tooltip('label:N', title='Before store cost'), alt.Tooltip('orders:Q', title='Night orders', format=',')], sort=list(baskets['basket']), signed=True, click=True, height=210),
                        'baskets', lambda mark: state.update(basket=mark['basket']))
    row = baskets.set_index('basket').loc[picked]
    st.html('<div class="zi">' + ''.join(f'<p>{name}<b>{value}</b></p>' for name, value in [('Night orders', f"{row['orders']:,}"), ('Share', f"{100 * row['orders'] / baskets['orders'].sum():.1f}%"),
                                                                                           ('In eight weeks', rupees(row['total'], 0)), ('Each, after store cost', rupees(row['after_store']))]) + '</div>')
    look.note('Rider and packaging cost ₹65 and Zippto keeps 22% of the basket. Without a promo code, a basket needs about <b>₹295</b> to cover them with free delivery, and about <b>₹182</b> with the ₹25 fee.')
with right, look.card('promo'):
    look.head('Similar observed baskets with and without NIGHT15', 'Night orders with and without NIGHT15')
    promo = query("""SELECT promo_code, COUNT(*) AS orders, AVG(gmv) AS basket, AVG(discount) AS discount, AVG(contribution_margin + store_cost_share) AS each, SUM(0.22 * discount) AS given
                     FROM orders WHERE day_part = 'Night' GROUP BY 1""").set_index('promo_code')
    using, plain = promo.loc['NIGHT15'], promo.loc['NO_PROMO']
    look.table([['Night orders', f"{using['orders']:,.0f}", f"{plain['orders']:,.0f}"], ['Average basket', rupees(using['basket']), rupees(plain['basket'])], ['Average discount', rupees(using['discount']), 'none'],
                ['Earned before the store cost', rupees(using['each']), rupees(plain['each'])]], ['Per night order', 'NIGHT15', 'No code'])
    look.note(f"{100 * using['orders'] / promo['orders'].sum():.1f}% of night orders use the code. The code was self-selected. Its discount accounts for {rupees(using['given'], 0)} of margin in eight weeks. "
              'Customers chose to use it, so the data cannot show how many would have ordered anyway. It is worth a test like the one on free delivery.')

# ---------- punctuality and store volume ----------
left, right = st.columns(2)
with left, look.card('promise'):
    look.head('Night only looks more punctual', 'Orders delivered within a number of minutes, %. Click the chart or move the slider.')
    minutes = query("""SELECT m.minute, day_part, 100.0 * AVG((delivered_minutes <= m.minute)::INT) AS share
                       FROM orders, (SELECT UNNEST(range(4, 28)) AS minute) m WHERE week_no >= 9 GROUP BY ALL ORDER BY ALL""")
    promise = state.setdefault('promise', 10)
    within = minutes[minutes['minute'] == promise].set_index('day_part')['share']
    colour = alt.Color('day_part:N', scale=alt.Scale(domain=['Day', 'Night'], range=[DAY, NIGHT]))
    across = alt.X('minute:Q', title='Minutes', scale=alt.Scale(domain=[4, 27], nice=False, zero=False), axis=alt.Axis(tickCount=8))
    base = alt.Chart(minutes).encode(x=across, y=alt.Y('share:Q', title=None, axis=alt.Axis(tickCount=5)), color=colour,
                                     tooltip=[alt.Tooltip('minute:Q', title='Minutes'), alt.Tooltip('day_part:N', title='Time'), alt.Tooltip('share:Q', title='Delivered within, %', format='.2f')])
    chosen = base.transform_filter(alt.datum.minute == promise)
    look.show_clickable(look.style(alt.Chart(pd.DataFrame({'minute': [promise]})).mark_rule(color=MUTED, strokeDash=[4, 4]).encode(x=across) + base.mark_line(strokeWidth=2.5)
                                   + base.mark_point(size=40, filled=True, opacity=0, cursor='pointer').add_params(look.pick('minute', nearest=True))
                                   + chosen.mark_point(size=130, filled=True, opacity=1, stroke='#FFFFFF', strokeWidth=2), 260), 'promise', lambda mark: state.update(promise=int(mark['minute'])))
    st.slider('If the promise were, minutes', 4, 27, key='promise')
    look.note(f"Within {promise} minutes: <b>{within['Night']:.2f}%</b> of night orders and <b>{within['Day']:.2f}%</b> of day orders. Night is promised 15 minutes and day 10, which is why the night on-time rate is higher.")
with right, look.card('volume'):
    stores = query(f"""SELECT store_id, city, COUNT(*) / {NIGHTS}.0 AS each_night, AVG(contribution_margin) AS margin, AVG(contribution_margin + store_cost_share) AS before_store
                       FROM orders WHERE day_part = 'Night' GROUP BY ALL""")
    needed = STORE_COST / query("SELECT AVG(contribution_margin + store_cost_share) AS value FROM orders WHERE day_part = 'Night'")['value'][0]
    look.head('Volume decides which stores lose money', 'Each dot is a store. Click one to open it in Drill-down.')
    stores['label'] = stores['margin'].map(rupees)
    nightly = lambda field: alt.X(f'{field}:Q', title='Night orders per night', scale=alt.Scale(domain=[18, 50], nice=False, zero=False), axis=alt.Axis(tickCount=8))
    names = alt.Chart(stores.groupby('city', as_index=False)[['each_night', 'margin']].mean()).encode(x=nightly('each_night'), y='margin:Q', text='city:N')
    look.show_clickable(look.style(
        alt.Chart(pd.DataFrame({'needed': [needed]})).mark_rule(color=MUTED, strokeDash=[4, 4]).encode(x=nightly('needed'))
        + alt.Chart(pd.DataFrame({'zero': [0]})).mark_rule(color=MUTED).encode(y='zero:Q')
        + alt.Chart(stores).mark_point(size=170, filled=True, opacity=0.9, color=NIGHT, stroke='#FFFFFF', strokeWidth=2, cursor='pointer').encode(
            x=nightly('each_night'), y=alt.Y('margin:Q', title=None, scale=alt.Scale(domain=[-65, 10], nice=False), axis=alt.Axis(tickCount=6, format=',.0f')),
            tooltip=[alt.Tooltip('store_id:N', title='Store'), alt.Tooltip('city:N', title='City'), alt.Tooltip('each_night:Q', title='Orders per night', format='.1f'), alt.Tooltip('label:N', title='Margin per night order')]).add_params(look.pick('city', 'store_id'))
        + names.transform_filter(alt.datum.city != 'Hyderabad').mark_text(dy=-26, color=INK, fontSize=12, fontWeight=500)
        + names.transform_filter(alt.datum.city == 'Hyderabad').mark_text(dy=24, color=INK, fontSize=12, fontWeight=500), 320), 'volume', open_store)
    look.note(f"Before the store cost, a night order earns {rupees(stores['before_store'].min())} to {rupees(stores['before_store'].max())} in every store, so what differs is how many orders share the ₹2,300. "
              f'On average a store needs about {needed:.0f} a night (dashed line). Only {(stores["margin"] > 0).sum()} of the {len(stores)} earns money at night, and only just.')

# ---------- six shorter findings ----------
shape = query("""SELECT day_part, 100.0 * AVG((gmv < 500)::INT) AS small, 100.0 * AVG((refund_amount > 0)::INT) AS refunded,
                        AVG(gmv) FILTER (WHERE experiment_group = 'free_delivery') AS free, AVG(gmv) FILTER (WHERE experiment_group = 'control') AS paying
                 FROM orders WHERE week_no >= 9 GROUP BY 1""").set_index('day_part')
tried = 100 * is_night.groupby(users['experiment_group']).mean()
often = users[is_night].groupby('experiment_group')['night_orders_since_launch'].mean()
first = query("""WITH numbered AS (SELECT is_on_time, week_no, ROW_NUMBER() OVER (PARTITION BY customer_id ORDER BY created_at_ist, order_id) AS place, COUNT(*) OVER (PARTITION BY customer_id) AS orders
                                   FROM orders WHERE day_part = 'Night')
                 SELECT is_on_time, 100.0 * AVG((orders >= 2)::INT) AS again FROM numbered WHERE place = 1 AND week_no <= 12 GROUP BY 1""").set_index('is_on_time')['again']
hours = query("SELECT 100.0 * AVG((order_hour = 0)::INT) AS first, 100.0 * AVG((order_hour < 2)::INT) AS two FROM orders WHERE day_part = 'Night'").iloc[0]
day_orders = query("SELECT COUNT(*) AS orders FROM orders WHERE day_part = 'Day' GROUP BY week_no")['orders']
st.html(f"""<div class="zr" style="--n:3">
<article><h3>Night baskets are smaller</h3><p>{shape.small['Night']:.1f}%</p><small>of night orders are under ₹500, against {shape.small['Day']:.1f}% by day. Observed averages were similar. the average night order is {rupees(shape.free['Night'])} with it and {rupees(shape.paying['Night'])} without.</small></article>
<article><h3>Night orders are refunded more</h3><p>{shape.refunded['Night']:.2f}%</p><small>of night orders, against {shape.refunded['Day']:.2f}% by day. Late orders are refunded no more than on-time ones, and the cause remains unknown.</small></article>
<article><h3>Free delivery won few new customers</h3><p>{tried['free_delivery']:.2f}%</p><small>tried night ordering, against {tried['control']:.2f}% of those who pay. Among buyers, observed frequency was {often['free_delivery']:.2f} times against {often['control']:.2f}.</small></article>
<article><h3>Similar repeat rates after late and on-time orders</h3><p>{first[0]:.1f}%</p><small>ordered at night again after a late first night order, against {first[1]:.1f}% after an on-time one. Customers whose first night order came in the first four weeks.</small></article>
<article><h3>Night is mostly the first two hours</h3><p>{hours['two']:.1f}%</p><small>of night orders come before 02:00, and {hours['first']:.1f}% in the first hour. The store is paid for the whole night, so closing early saves nothing by itself.</small></article>
<article><h3>Day volume stayed stable</h3><p>{day_orders.min():,} to {day_orders.max():,}</p><small>day orders a week in all 16 weeks. Night delivery does not appear to have taken orders from the day.</small></article></div>""")
