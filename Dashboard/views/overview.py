"""Overview: what each hour of the day earns, the main numbers and where the money goes. Follows the filters,
and a click in a chart sets them."""
import altair as alt
import pandas as pd
import streamlit as st

import look
from data import filter_summary, BANDS, CITIES, METRICS, band_of, chosen_weeks, click, filters, monday, query, week_label, where
from look import DAY, INK, NIGHT, big_rupees, rupees, short_rupees

with st.container(horizontal=True, horizontal_alignment='distribute', vertical_alignment='center'):
    look.title('Overview', above='Zippto Night Owl', width='content')
    filters()

look.note(filter_summary())
WHERE = where()
total = query(f'SELECT {METRICS} FROM orders WHERE {WHERE}').iloc[0]
if total['orders'] == 0:
    st.info('No orders match these filters. Night delivery started on 28 September. Change the filters, or choose **Reset**.')
    st.stop()

parts = query(f"""SELECT day_part, {METRICS}, AVG(net_revenue) AS revenue, AVG(rider_cost) AS rider, AVG(packaging_cost) AS packaging, AVG(store_cost_share) AS store
                  FROM orders WHERE {WHERE} GROUP BY 1""").set_index('day_part')
night, day = (parts.loc[name] if name in parts.index else None for name in ('Night', 'Day'))


def split(column, write):
    """The night value in bold with the day value under it."""
    if night is None or day is None:
        return ('Day' if night is None else 'Night') + ' orders only', 'in this selection'
    return f'{write(night[column])} at night', f'{write(day[column])} by day'


# ---------- the 24 hours of a day ----------
says = [f"{name} {'loses' if row['margin'] < 0 else 'earns'} {rupees(abs(row['margin']))} an order" for name, row in (('Night', night), ('Day', day)) if row is not None]
chosen_bands, chosen_cities = st.session_state.bands or BANDS, st.session_state.cities or CITIES
hours = query(f"SELECT order_hour AS hour, SUM(contribution_margin) AS total, {METRICS} FROM orders WHERE {where(skip=['bands'])} GROUP BY 1").set_index('hour')
top, bottom = max(hours['total'].max(), 0), min(hours['total'].min(), 0)
span = (top - bottom) or 1
zero = 100 * top / span   # how far down the zero line sits, in % of the height
bars = ''
for hour in range(24):
    if hour not in hours.index:
        bars += '<div></div>'
        continue
    row = hours.loc[hour]
    size = max(100 * abs(row['total']) / span, 1)
    place = f'top:{zero:.2f}%' if row['total'] < 0 else f'top:{zero - size:.2f}%'
    band = band_of(hour)
    bars += (f"<div class=\"{'' if band in chosen_bands else 'faded'}\" data-pick=\"{band}\" role=\"button\" tabindex=\"0\"><s class=\"{'minus' if row['total'] < 0 else ''}\" style=\"{place};height:{size:.2f}%\"></s><span class=\"tip\"><b>{rupees(row['total'], 0)}</b>"
             f"{hour:02d}:00 to {hour + 1:02d}:00<br>{int(row['orders']):,} orders, {rupees(row['margin'])} each</span></div>")
scale = ''.join(f"<span>{f'{hour:02d}' if hour % 3 == 0 else ''}</span>" for hour in range(24))
with st.container(key='day'):
    with st.container(horizontal=True, horizontal_alignment='distribute'):
        st.html(f'<div class="zd"><h2>{", ".join(says).replace(", Day", ", day")}</h2><p>What each hour earns after all costs. Click a bar to filter the page.</p></div>', width='content')
        st.page_link('views/decision.py', label='What to do about it', icon=':material/arrow_forward:', icon_position='right')
    look.clickable_html(f'<div class="zh24">{bars}<div class="line" style="position:absolute;top:{zero:.2f}%"></div><div class="owl" style="position:absolute;top:{zero:.2f}%" title="No orders from 04:00 to 06:00"></div></div><div class="zhs">{scale}</div>', 'hours', lambda band: click(bands=[band]))

# ---------- six numbers ----------
repeat = query(f"""SELECT 100.0 * COUNT(*) FILTER (WHERE n >= 2) / COUNT(*) AS rate, COUNT(*) AS customers
                   FROM (SELECT customer_id, COUNT(*) AS n FROM orders WHERE {WHERE} GROUP BY 1)""").iloc[0]
percent = lambda value: f'{value:.2f}%'
look.number_cards([
    ('Orders', f"{int(total['orders']):,}", *split('orders', lambda value: f'{int(value):,}'), 'bag', ''),
    ('GMV', big_rupees(total['gmv']), *split('gmv', short_rupees), 'coin', ''),
    ('Order value', big_rupees(total['aov']), *split('aov', rupees), 'receipt', ''),
    ('Margin per order', big_rupees(total['margin']), *split('margin', rupees), *(('falling', 'loss') if total['margin'] < 0 else ('rising', ''))),
    ('Repeat rate', percent(repeat['rate']), '2 or more orders', f"of {int(repeat['customers']):,} people", 'repeat', ''),
    ('On-time rate', percent(total['on_time']), *split('on_time', percent), 'clock', ''),
])

# ---------- the bills and the heat map ----------
left, right = st.columns([5, 6])
with left, look.card('bills'):
    look.head('Where the money goes', 'The average order, from basket to margin')
    bills = ''
    for name, open_hours, row in (('Night', '00:00 to 04:00', night), ('Day', '04:00 to 24:00', day)):
        if row is None:
            continue
        lines = [('Basket', row['aov'], False), ('Net revenue', row['revenue'], False), ('Rider', row['rider'], True), ('Packaging', row['packaging'], True), ('Night store', row['store'], True)]
        bills += (f'<section class="{name.lower()}"><h3>{name} order<small>{open_hours}</small></h3>'
                  + ''.join(f'<p class="{"off" if cost and not value else ""}">{label}<u></u><b>{"none" if cost and not value else ("−" if cost else "") + rupees(value)}</b></p>' for label, value, cost in lines)
                  + f'<p class="total {name.lower()} {"minus" if row["margin"] < 0 else ""}">Margin<u></u><b>{rupees(row["margin"])}</b></p></section>')
    st.html(f'<div class="zb" style="--n:{bills.count("<section")}">{bills}</div>')

with right, look.card('heat'):
    look.head('Margin by city and time of day', 'Average per order, ₹. Click a square to filter the page.')
    grid = query(f"SELECT city, hour_band, {METRICS} FROM orders WHERE {where(skip=['cities', 'bands'])} GROUP BY ALL")
    grid['on'] = grid['city'].isin(chosen_cities) & grid['hour_band'].isin(chosen_bands)
    base = alt.Chart(grid).encode(
        x=alt.X('hour_band:O', scale=alt.Scale(domain=BANDS), title=None, axis=alt.Axis(labelExpr="width < 380 ? replace(split(datum.label, ' ')[0], '-', '–') : [split(datum.label, ' ')[1], replace(split(datum.label, ' ')[0], '-', '–')]", labelLineHeight=15)),
        y=alt.Y('city:N', scale=alt.Scale(domain=CITIES), title=None, axis=alt.Axis(labelFontSize=12.5, labelFontWeight=500, labelColor=INK, minExtent=78)), opacity=look.fade())
    look.show_clickable(look.style(
        base.mark_rect(cornerRadius=8, stroke='#FFFFFF', strokeWidth=5, cursor='pointer').encode(
            color=alt.Color('margin:Q', legend=None, scale=alt.Scale(domain=[-60, 0, 100], range=['#FCAD48', '#F6F5EF', '#A3CC6E'], interpolate='rgb')),
            tooltip=[alt.Tooltip('city:N', title='City'), alt.Tooltip('hour_band:N', title='Hours'), alt.Tooltip('margin:Q', title='Margin per order (₹)', format=',.2f'), alt.Tooltip('orders:Q', title='Orders', format=',')]).add_params(look.pick('city', 'hour_band'))
        + base.mark_text(color=INK, fontSize=12.5, fontWeight=500, cursor='pointer').encode(text=alt.Text('margin:Q', format=',.0f')), 330), 'heat', lambda mark: click(cities=[mark['city']], bands=[mark['hour_band']]))

# ---------- week by week ----------
by_week = query(f"SELECT week_no, day_part, {METRICS} FROM orders WHERE {where(skip=['weeks'])} GROUP BY ALL ORDER BY ALL")
by_week['on'] = by_week['week_no'].between(*chosen_weeks())
one_week = lambda mark: click(weeks=(monday(mark['week_no']),) * 2)
by_week['week'] = by_week['week_no'].map(week_label)
WEEKS = list(dict.fromkeys(by_week['week']))
PARTS = alt.Color('day_part:N', scale=alt.Scale(domain=['Day', 'Night'], range=[DAY, NIGHT]))
week_axis = alt.X('week:N', sort=WEEKS, title=None, axis=alt.Axis(labelOverlap=True))

left, right = st.columns(2)
with left, look.card('weeks'):
    look.head('Orders per week', 'Click a week to filter the page')
    totals = by_week.groupby(['week', 'week_no', 'on'], as_index=False, sort=False)['orders'].sum()
    room = alt.Scale(domain=[0, float(totals['orders'].max()) * 1.12], nice=False)   # space for the labels above the bars
    look.show_clickable(look.style(
        alt.Chart(by_week).mark_bar(cornerRadius=4, stroke='#FFFFFF', strokeWidth=2, width={'band': 0.62}, cursor='pointer').encode(
            x=week_axis, y=alt.Y('orders:Q', title=None, scale=room, axis=alt.Axis(format='~s', tickCount=4)), color=PARTS, order=alt.Order('day_part:N'), opacity=look.fade(),
            tooltip=[alt.Tooltip('week:N', title='Week of'), alt.Tooltip('day_part:N', title='Time'), alt.Tooltip('orders:Q', title='Orders', format=','), alt.Tooltip('gmv:Q', title='GMV (₹)', format=',.0f')]).add_params(look.pick('week_no'))
        + alt.Chart(totals).mark_text(dy=-9, color=INK, fontSize=11.5, fontWeight=500).encode(x=week_axis, y='orders:Q', text=alt.Text('orders:Q', format='.3s'), opacity=look.fade()), 290), 'week_bars', one_week)

with right, look.card('trend'):
    CHOICES = {'Margin': ('margin', 'Margin per order by week, ₹'), 'Order value': ('aov', 'GMV per order by week, ₹'), 'On-time': ('on_time', 'Delivered within the promise, %')}
    with st.container(horizontal=True, horizontal_alignment='distribute', vertical_alignment='center'):
        look.head('Night against day', 'Click a week to filter the page', width='content')
        choice = st.segmented_control('Weekly trend', list(CHOICES), default='Margin', key='trend', label_visibility='collapsed', required=True)
    column, below = CHOICES[choice]
    base = alt.Chart(by_week).encode(x=week_axis, y=alt.Y(f'{column}:Q', title=None, axis=alt.Axis(format=',.0f', tickCount=5), scale=alt.Scale(zero=column == 'margin', nice=True)), color=PARTS,
                                     tooltip=[alt.Tooltip('week:N', title='Week of'), alt.Tooltip('day_part:N', title='Time'), alt.Tooltip(f'{column}:Q', title=below, format=',.2f'), alt.Tooltip('orders:Q', title='Orders', format=',')])
    look.show_clickable(look.style(base.mark_line(strokeWidth=2.5, interpolate='monotone', opacity=1 if by_week['on'].all() else 0.35)
                                   + base.mark_point(size=75, filled=True, stroke='#FFFFFF', strokeWidth=2, cursor='pointer').encode(opacity=look.fade()).add_params(look.pick('week_no', nearest=True)), 290), 'week_lines', one_week)

look.note('<b>Net revenue</b> is 22% of GMV after discounts, plus the delivery fee. <b>Margin</b> is net revenue minus rider, packaging and night store costs. Refunds are not taken off. '
          '<b>On-time</b> means within the promise: 15 minutes at night, 10 by day.')

with st.expander('Cost build-up by city and hour band'):
    look.note('Rupees per delivered order. Zippto earns 22% of the discounted basket plus the delivery fee. Rider, packaging and fixed store allocations are deductions. No delivered orders occurred from 04:00 to 06:00.')
    detail = query(f"""
        SELECT city, hour_band, COUNT(*) AS orders, AVG(gmv) AS basket, AVG(discount) AS discount,
               AVG(gmv-discount) AS after_discount, AVG(delivery_fee) AS fee, AVG(net_revenue) AS revenue,
               AVG(rider_cost) AS rider, AVG(packaging_cost) AS packaging,
               AVG(store_cost_share) AS store, AVG(contribution_margin) AS margin
        FROM orders WHERE {WHERE} GROUP BY 1,2 ORDER BY 1,2
    """)
    look.table([[r[0], r[1], f'{r[2]:,}', *[rupees(v) for v in r[3:]]] for r in detail.itertuples(index=False)],
               ['City','Band','Orders','Basket','Discount','After discount','Fee','Revenue','Rider','Pack','Store','Margin'], tall=True)
