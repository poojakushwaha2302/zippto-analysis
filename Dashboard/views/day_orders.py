"""Day orders: do night users order more by day? The first bonus question, looked at in four ways. The tests are explained in notebook 4."""
import altair as alt
import pandas as pd
import streamlit as st

import look
from data import CITIES, monday, query, week_label
from look import DAY, INK, LOSS, MUTED, NIGHT

state = st.session_state
if 'open_page' in state:   # set by a click below. A page can only be opened from here, not from inside the click itself
    st.switch_page(state.pop('open_page'))

NIGHT_LOSS, DAY_MARGIN = (query(sql)['value'][0] for sql in ("SELECT -SUM(contribution_margin) AS value FROM orders WHERE day_part = 'Night'",
                                                             "SELECT AVG(contribution_margin) AS value FROM orders WHERE day_part = 'Day' AND week_no >= 9"))


def open_week(mark):
    state.update(cities=[] if city == 'All cities' else [city], groups=[], bands=[], weeks=(monday(mark['week_no']),) * 2, open_page='views/overview.py')


def signed(value, digits=2):
    return f'{value:+,.{digits}f}'.replace('-', '−')


def gap(a, b):
    """The average of b minus the average of a, with its 95% range."""
    difference, error = b.mean() - a.mean(), 1.96 * (a.var() / len(a) + b.var() / len(b)) ** 0.5
    return difference, difference - error, difference + error


with st.container(horizontal=True, horizontal_alignment='distribute', vertical_alignment='top'):
    look.title('No clear daytime lift among night users', 'Only the fee was randomized. Both groups had night access.', width='content')
    city = st.segmented_control('City', ['All cities'] + CITIES, default='All cities', key='day_city', label_visibility='collapsed', required=True)
here = 'TRUE' if city == 'All cities' else f'home_city = {city!r}'
users = query(f"""SELECT customer_id, experiment_group, orders_before_launch AS before, day_orders_since_launch AS since, day_orders_since_launch - orders_before_launch AS change, night_orders_since_launch AS nights
                  FROM users WHERE {here}""")
night, others = users[users['nights'] > 0], users[users['nights'] == 0]
paying, free = users[users['experiment_group'] == 'control'], users[users['experiment_group'] == 'free_delivery']

# ---------- three ways to read it ----------
against, chance = gap(others['change'], night['change']), gap(paying['since'], free['since'])
words = lambda low, high: 'No clear change' if low < 0 < high else 'A clear rise' if low > 0 else 'A clear fall'
st.html(f"""<div class="zr" style="--n:3">
<article><h3>Before and after</h3><p>{night['before'].mean():.2f} → {night['since'].mean():.2f}</p><small>day orders per night customer, eight weeks before and after the launch. Everyone else: {others['before'].mean():.2f} → {others['since'].mean():.2f}.</small></article>
<article><h3>Night customers against others</h3><p>{signed(against[0])}</p><small>day orders each. {words(*against[1:])}: the 95% range is {signed(against[1])} to {signed(against[2])}.</small></article>
<article><h3>The fair test</h3><p>{signed(chance[0])}</p><small>day orders each for customers given free night delivery at random. {words(*chance[1:])}: {signed(chance[1])} to {signed(chance[2])}.</small></article></div>""")

left, right = st.columns(2)
with left, look.card('first_night'):
    look.head('Day orders around the first night purchase', 'Day orders per night customer, by week around their first night order. Click a week for its numbers.')
    around = query(f"""
        WITH first_night AS (SELECT customer_id, MIN(week_no) AS first_week FROM orders WHERE day_part = 'Night' GROUP BY 1),
             weekly AS (SELECT customer_id, week_no, COUNT(*) AS day_orders FROM orders WHERE day_part = 'Day' GROUP BY ALL)
        SELECT w.week_no - f.first_week AS week, COUNT(*) AS customers, AVG(COALESCE(d.day_orders, 0)) AS each, 1.96 * STDDEV(COALESCE(d.day_orders, 0)) / SQRT(COUNT(*)) AS error
        FROM first_night f JOIN users u USING (customer_id) CROSS JOIN (SELECT UNNEST(range(1, 17)) AS week_no) w
        LEFT JOIN weekly d ON d.customer_id = f.customer_id AND d.week_no = w.week_no
        WHERE {here} AND w.week_no - f.first_week BETWEEN -8 AND 6 GROUP BY 1 ORDER BY 1""")
    around['low'], around['high'] = around['each'] - around['error'], around['each'] + around['error']
    chosen = state.setdefault('around_week', 0)
    around['on'] = around['week'] == chosen
    x = alt.X('week:Q', title='Weeks from the first night order', scale=alt.Scale(domain=[-8.4, 6.4], nice=False), axis=alt.Axis(values=list(range(-8, 7, 2)), labelExpr="datum.value == 0 ? '0' : format(datum.value, '+d')"))
    base = alt.Chart(around).encode(x=x, tooltip=[alt.Tooltip('week:Q', title='Weeks from first night order', format='+d'), alt.Tooltip('each:Q', title='Day orders each', format='.3f'), alt.Tooltip('customers:Q', title='Customers', format=',')])
    look.show_clickable(look.style(
        alt.Chart(pd.DataFrame({'week': [0]})).mark_rule(color=MUTED, strokeDash=[4, 4]).encode(x=x)
        + base.mark_area(color='#DDEFCB', opacity=0.75).encode(y=alt.Y('low:Q', title=None, scale=alt.Scale(domain=[0, 0.6], clamp=True), axis=alt.Axis(format='.1f', tickCount=4)), y2='high:Q')
        + base.mark_line(color=NIGHT, strokeWidth=2.5).encode(y='each:Q')
        + base.mark_point(color=NIGHT, filled=True, opacity=1, stroke='#FFFFFF', strokeWidth=2, cursor='pointer').encode(y='each:Q', size=look.fade(70, 240)).add_params(look.pick('week', nearest=True)), 270),
        'around', lambda mark: state.update(around_week=int(mark['week'])))
    row = around.set_index('week').loc[chosen]
    when = 'First night order' if chosen == 0 else f"{abs(chosen)} week{'' if abs(chosen) == 1 else 's'} {'before' if chosen < 0 else 'after'}"
    st.html('<div class="zi">' + ''.join(f'<p>{name}<b>{value}</b></p>' for name, value in [('When', when), ('Day orders each', f"{row['each']:.3f}"), ('95% range', f"{row['low']:.3f} to {row['high']:.3f}"), ('Customers', f"{row['customers']:,.0f}")]) + '</div>')
with right, look.card('how_often'):
    look.head('Day orders by night order frequency', 'Change in day orders per customer, before to after the launch, with the 95% range')
    edges, names = [-1, 0, 1, 3, 5, 99], ['No night order', '1 night order', '2 to 3', '4 to 5', '6 or more']
    often = users.groupby(pd.cut(users['nights'], edges, labels=names), observed=True)['change'].agg(['mean', 'sem', 'size']).reset_index()
    often['low'], often['high'], often['label'] = often['mean'] - 1.96 * often['sem'], often['mean'] + 1.96 * often['sem'], often['mean'].map(signed)
    often['nights'] = often['nights'].astype(str)
    y = alt.Y('nights:N', sort=names, title=None, axis=alt.Axis(labelFontSize=12.5, labelFontWeight=500, labelColor=INK, minExtent=92))
    reach = max(0.35, float(often[['low', 'high']].abs().max().max()) * 1.15)
    x = lambda field: alt.X(f'{field}:Q', title=None, scale=alt.Scale(domain=[-reach, reach], nice=False), axis=alt.Axis(labelExpr="abs(datum.value) < 0.001 ? '0' : format(datum.value, '+.1f')", grid=True, tickCount=5))
    base = alt.Chart(often).encode(y=y, tooltip=[alt.Tooltip('nights:N', title='Night orders'), alt.Tooltip('label:N', title='Change'), alt.Tooltip('low:Q', title='Range from', format='+.2f'), alt.Tooltip('high:Q', title='Range to', format='+.2f'), alt.Tooltip('size:Q', title='Customers', format=',')])
    look.show(look.style(alt.Chart(pd.DataFrame({'zero': [0]})).mark_rule(color=INK, strokeWidth=1.5).encode(x='zero:Q') + base.mark_bar(height=8, cornerRadius=4, color='#DDEFCB').encode(x=x('low'), x2='high:Q')
                         + base.mark_point(size=190, filled=True, opacity=1, color=NIGHT, stroke='#FFFFFF', strokeWidth=2).encode(x=x('mean')) + base.mark_text(dy=-17, color='#FFFFFF', stroke='#FFFFFF', strokeWidth=5, fontSize=12, fontWeight=600).encode(x=x('mean'), text='label:N')
                         + base.mark_text(dy=-17, color=INK, fontSize=12, fontWeight=600).encode(x=x('mean'), text='label:N'), 330))
    clear = [name for name, low, high in zip(often['nights'], often['low'], often['high']) if (low > 0 or high < 0) and name != 'No night order']
    look.note('If night ordering built a habit, the points would climb from top to bottom. They do not.' if not clear else f"Only {' and '.join(clear)} moved clearly away from zero in this city, so read it with care.")

left, right = st.columns(2)
with left, look.card('day_habit'):
    look.head('The two groups move together', 'Day orders per customer each week. Click a week to open it in Overview.')
    labels, sizes = {True: 'Night customers', False: 'Everyone else'}, {True: len(night), False: len(others)}
    habit = query(f"""SELECT week_no, night_orders_since_launch > 0 AS is_night, COUNT(*) AS orders FROM orders JOIN users USING (customer_id) WHERE day_part = 'Day' AND {here} GROUP BY ALL ORDER BY ALL""")
    habit['week'], habit['who'], habit['each'] = habit['week_no'].map(week_label), habit['is_night'].map(labels), habit['orders'] / habit['is_night'].map(sizes)
    axis = alt.X('week:N', sort=[week_label(week) for week in range(1, 17)], title=None, axis=alt.Axis(labelOverlap=True))
    base = alt.Chart(habit).encode(x=axis, y=alt.Y('each:Q', title=None, scale=alt.Scale(domain=[0, 0.6]), axis=alt.Axis(format='.1f', tickCount=4)), color=alt.Color('who:N', scale=alt.Scale(domain=list(labels.values()), range=[NIGHT, DAY])),
                                   tooltip=[alt.Tooltip('week:N', title='Week of'), alt.Tooltip('who:N', title='Who'), alt.Tooltip('each:Q', title='Day orders each', format='.3f')])
    rule = alt.Chart(pd.DataFrame({'week': [week_label(9)]})).mark_rule(color=MUTED, strokeDash=[4, 4]).encode(x=axis)
    look.show_clickable(look.style(rule + base.mark_line(strokeWidth=2.5) + base.mark_point(size=60, filled=True, opacity=1, stroke='#FFFFFF', strokeWidth=2, cursor='pointer').add_params(look.pick('week_no', nearest=True)), 260), 'habit', open_week)
    look.note('The dashed line is the launch of night delivery. Customers chose for themselves whether to order at night, so this comparison shows a pattern. The randomized comparison estimates the fee effect.')
with right, look.card('pay_back'):
    look.head('Could more day orders cover the loss?', 'All cities · Eight-week change per night customer for service and per assigned user for the waiver')
    all_users = query('SELECT day_orders_since_launch - orders_before_launch AS change, day_orders_since_launch AS since, night_orders_since_launch AS nights, night_margin_before_store_cost AS margin, experiment_group FROM users')
    crowd, rest, pay, given = all_users[all_users['nights'] > 0], all_users[all_users['nights'] == 0], all_users[all_users['experiment_group'] == 'control'], all_users[all_users['experiment_group'] == 'free_delivery']
    need, need_free = NIGHT_LOSS / len(crowd) / DAY_MARGIN, (pay['margin'].mean() - given['margin'].mean()) / DAY_MARGIN
    most, most_free = gap(rest['change'], crowd['change'])[2], gap(pay['since'], given['since'])[2]
    bars = pd.DataFrame([['Night delivery', 'Needed', need], ['Night delivery', 'Upper 95% limit', most], ['Free delivery', 'Needed', need_free], ['Free delivery', 'Upper 95% limit', most_free]], columns=['what', 'kind', 'orders'])
    bars['label'] = bars['orders'].map('{:.2f}'.format)
    look.show(look.style(alt.layer(
        alt.Chart(bars).mark_bar(cornerRadiusEnd=5, height={'band': 0.7}).encode(color=alt.Color('kind:N', scale=alt.Scale(domain=['Needed', 'Upper 95% limit'], range=[LOSS, NIGHT]))),
        alt.Chart(bars).mark_text(align='left', dx=8, color=INK, fontSize=12.5, fontWeight=600).encode(text='label:N')).encode(
            y=alt.Y('what:N', sort=['Night delivery', 'Free delivery'], title=None, scale=alt.Scale(paddingInner=0.35), axis=alt.Axis(labelFontSize=12.5, labelFontWeight=500, labelColor=INK, minExtent=92)),
            yOffset=alt.YOffset('kind:N', sort=['Needed', 'Upper 95% limit']), x=alt.X('orders:Q', axis=None, scale=alt.Scale(domain=[0, need * 1.2], nice=False)),
            tooltip=[alt.Tooltip('what:N', title='To pay for'), alt.Tooltip('kind:N', title='What'), alt.Tooltip('label:N', title='Day orders each')]), 220))
    look.note(f'Night lost ₹{NIGHT_LOSS:,.0f} in eight weeks, and a day order earns ₹{DAY_MARGIN:,.2f}. Each night customer would need {need:.2f} more day orders to cover it, versus an upper 95% limit of {most:.2f}. '
              f'The waiver needs {need_free:.2f} per assigned user versus an upper limit of {most_free:.2f}. This card covers all cities.')
