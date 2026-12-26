"""Drill-down: city, then store, then hour and single orders, by clicking the charts. Follows the filters."""
import altair as alt
import pandas as pd
import streamlit as st

import look
from data import filter_summary, CITIES, METRICS, filters, query, where
from look import INK, LOSS, MUTED, NIGHT, rupees, short_rupees

MEASURES = {'Margin per order': ('margin', rupees), 'Orders': ('orders', lambda value: f'{value:,.0f}'), 'GMV': ('gmv', lambda value: rupees(value, 0)),
            'Average order value': ('aov', rupees), 'Repeat rate': ('repeat_pct', lambda value: f'{value:.2f}%'), 'On-time rate': ('on_time', lambda value: f'{value:.2f}%')}
city, store, hour = (st.session_state.setdefault(name, None) for name in ('city', 'store', 'hour'))


def go(new_city, new_store, new_hour=None):
    st.session_state.update(city=new_city, store=new_store, hour=new_hour)


with st.container(horizontal=True, horizontal_alignment='distribute', vertical_alignment='center'):
    look.title(f'Store {store}' if store else f'Stores in {city}' if city else 'Cities and stores', above='Drill-down', width='content')
    filters()
look.note(filter_summary())
WHERE = where()

if query(f'SELECT COUNT(*) AS n FROM orders WHERE {WHERE}')['n'][0] == 0:
    st.info('No orders match these filters. Night delivery started on 28 September. Change the filters, or choose **Reset**.')
    st.stop()

with st.container(horizontal=True, horizontal_alignment='distribute', vertical_alignment='center'):
    name = st.segmented_control('Show', list(MEASURES), default='Margin per order', key='measure', label_visibility='collapsed', required=True)
    with st.container(horizontal=True, width='content', gap='xsmall'):
        if city:
            st.button('All cities', on_click=go, args=(None, None), icon=':material/arrow_back:')
        if store:
            st.button(f'Stores in {city}', on_click=go, args=(city, None), icon=':material/arrow_back:')

column, write = MEASURES[name]
level, inside, heading = ('order_hour', f"store_id = '{store}'", 'Hour') if store else ('store_id', f"city = '{city}'", 'Store') if city else ('city', 'TRUE', 'City')
data = query(f"""
    WITH segment AS (
        SELECT *, COUNT(*) OVER (PARTITION BY {level}, customer_id) AS purchases
        FROM orders WHERE {WHERE} AND {inside}
    )
    SELECT {level} AS item, {METRICS},
           100.0 * COUNT(DISTINCT customer_id) FILTER (WHERE purchases >= 2) /
             COUNT(DISTINCT customer_id) AS repeat_pct,
           AVG(contribution_margin) FILTER (WHERE day_part = 'Night') AS night_margin
    FROM segment GROUP BY 1 ORDER BY 1
""")
if data.empty:
    st.info('No orders here with these filters. Go back, or choose **Reset**.')
    st.stop()
if store:
    data['item'] = data['item'].map(lambda value: f'{value:02d}:00')
    hour = hour if hour in set(data['item']) else None   # the filters can take the chosen hour away
    data['on'] = data['item'].eq(hour) if hour else True
data['label'] = data[column].map(write)
tips = [alt.Tooltip('item:N', title=heading), alt.Tooltip('label:N', title=name), alt.Tooltip('orders:Q', title='Orders', format=',')]
order = data['item'].tolist() if store else data.sort_values(column, ascending=False)['item'].tolist()
rows = [[row.item, f'{row.orders:,}', short_rupees(row.gmv), rupees(row.aov), rupees(row.margin)] + ([] if store else ['–' if pd.isna(row.night_margin) else rupees(row.night_margin)]) + [f'{row.repeat_pct:.2f}%', f'{row.on_time:.1f}%'] for row in data.set_index('item').loc[order].reset_index().itertuples()]
HEADINGS = [heading, 'Orders', 'GMV', 'Order value', 'Margin'] + ([] if store else ['Night margin']) + ['Repeat', 'On time']

if store:
    with look.card('hours'):
        look.head(f'{name} by hour', f'{store}, {city}. Click an hour to see its orders below.')
        base = alt.Chart(data).encode(x=alt.X('item:N', sort=order, title=None, axis=alt.Axis(labelOverlap=True)), y=alt.Y(f'{column}:Q', title=None, axis=alt.Axis(format='~s', tickCount=5)))
        look.show_clickable(look.style(base.mark_bar(cornerRadiusEnd=6, width={'band': 0.68}, cursor='pointer').encode(opacity=look.fade(),
            color=alt.condition(alt.datum[column] < 0, alt.value(LOSS), alt.value(NIGHT)), tooltip=tips).add_params(look.pick('item')), 300),
            'hour_bars', lambda mark: go(city, store, None if mark['item'] == hour else mark['item']))
    left, right = st.columns(2)
    with left, look.card('table'):
        look.head('Every hour')
        look.table(rows, HEADINGS)
    with right, look.card('latest'):
        look.head(f'Latest orders at {hour}' if hour else 'Latest orders', 'Newest first, up to 100. Minutes are actual of promised.')
        latest = query(f"""SELECT order_id, created_at_ist, gmv, contribution_margin AS margin, delivered_minutes, promised_minutes
                           FROM orders WHERE {WHERE} AND {inside} AND {f'order_hour = {int(hour[:2])}' if hour else 'TRUE'} ORDER BY created_at_ist DESC, order_id LIMIT 100""")
        look.table([[row.order_id, f'{row.created_at_ist.day} {row.created_at_ist:%b, %H:%M}', rupees(row.gmv, 0), rupees(row.margin), f'{row.delivered_minutes:.0f} of {row.promised_minutes:.0f}']
                    for row in latest.itertuples()], ['Order', 'Ordered', 'GMV', 'Margin', 'Minutes'], tall=True)
else:
    left, right = st.columns([4, 5])
    with left, look.card('bars'):
        look.head(name, f'Click a {heading.lower()} to open it')
        look.show_clickable(look.bars(data, column, 'item', tips, sort=order, signed=column == 'margin', click=True, height=max(300, 54 * len(data))),
                            f'bars_{city}_{column}', lambda mark: go(city, mark['item']) if city else go(mark['item'], None))
    with right, look.card('table'):
        look.head('All measures', 'The same places, side by side')
        look.table(rows, HEADINGS)

    stores = query(f"SELECT store_id, city, COUNT(*) AS orders, AVG(contribution_margin) AS margin FROM orders WHERE {WHERE} AND day_part = 'Night' GROUP BY ALL")
    if not stores.empty:
        with look.card('stores'):
            look.head('Night margin, store by store', 'Average per night order, ₹. Each dot is a store, and a bigger dot has more night orders. Busier stores lose less. Click a dot to open the store.')
            stores['label'], stores['on'] = stores['margin'].map(rupees), stores['city'].eq(city) if city else True
            dots = alt.Chart(stores).mark_point(filled=True, color=NIGHT, stroke='#FFFFFF', strokeWidth=2, cursor='pointer').encode(
                x=alt.X('margin:Q', title=None, axis=alt.Axis(grid=True, format=',.0f', tickCount=8), scale=alt.Scale(padding=30)),
                y=alt.Y('city:N', sort=CITIES, title=None, axis=alt.Axis(labelFontSize=12.5, labelFontWeight=500, labelColor=INK, minExtent=78)),
                size=alt.Size('orders:Q', legend=None, scale=alt.Scale(range=[180, 1100])),
                opacity=look.fade(high=0.9),
                tooltip=[alt.Tooltip('store_id:N', title='Store'), alt.Tooltip('city:N', title='City'), alt.Tooltip('label:N', title='Night margin per order'), alt.Tooltip('orders:Q', title='Night orders', format=',')]
            ).add_params(look.pick('city', 'store_id'))
            zero = alt.Chart(pd.DataFrame({'zero': [0]})).mark_rule(color=MUTED, strokeWidth=1.5).encode(x='zero:Q')
            look.show_clickable(look.style(zero + dots, 290), 'dots', lambda mark: go(mark['city'], mark['store_id']))

look.note('Repeat counts customers with two or more orders within each displayed city, store or hour and the active filters.')
