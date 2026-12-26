"""Forecast: night orders for the next four weeks, under three plans. The method is chosen and tested in notebook 4."""
import altair as alt
import pandas as pd
import streamlit as st

import look
from data import CITIES, query, saved, week_label
from look import INK, LOSS, MUTED, NIGHT, rupees

ALL, NOW = 'All cities', 'As it is now'
future, plans = saved('night_forecast'), saved('forecast_plans')
title = st.container()

state = st.session_state
state.setdefault('forecast_city', ALL)
state.setdefault('forecast_plan', NOW)
chosen_week = state.setdefault('forecast_week', None)


def choose_city(city):
    state.forecast_city = ALL if state.forecast_city == city else city


def choose_week(mark):
    state.forecast_week = None if state.forecast_week == mark['week_no'] else mark['week_no']


with st.container(key='filters_forecast', horizontal=True, gap='small'):
    plan = st.segmented_control('Plan', list(dict.fromkeys(plans['plan'])), key='forecast_plan', label_visibility='collapsed', required=True)
    chosen = st.segmented_control('City', [ALL] + CITIES, key='forecast_city', label_visibility='collapsed', required=True)
ours = plans[plans['plan'] == plan].set_index('city')
scenarios = saved('store_scenarios')
stores = scenarios[scenarios['plan'] == plan].set_index('city')
# Allocate fractional weekly forecasts in whole orders, preserving the four-week city sums.
weekly = pd.DataFrame({city: [(k+1)*int(ours.at[city,'orders'])//4 - k*int(ours.at[city,'orders'])//4
                              for k in range(4)] for city in CITIES}, index=range(17,21))
weekly[ALL] = weekly.sum(axis=1)
ahead = future[future['city'] == chosen][['week_no', 'forecast_orders', 'low', 'high']].copy()
target = int(weekly[chosen].sum())
scale = target / ahead['forecast_orders'].sum()
ahead[['low','high']] = (ahead[['low','high']]*scale).round().astype(int)
ahead['forecast_orders'] = ahead['week_no'].map(weekly[chosen])
with title:
    look.title(f"{target:,} night orders · {chosen}",
               f"{plan} · Forecast at 22 Nov 2026 for 23 Nov–20 Dec. Historical error range {ahead.low.sum():,} to {ahead.high.sum():,} orders.")

with look.card('forecast'):
    look.head('Night orders per week', 'Orange shows the largest past percentage error applied to this scenario. Click a week to see it by city.')
    past = query(f"SELECT week_no, COUNT(*) AS orders FROM orders WHERE day_part = 'Night' AND {'TRUE' if chosen == ALL else f'city = {chosen!r}'} GROUP BY 1 ORDER BY 1")
    joined = pd.concat([past.assign(kind='Actual'), past.tail(1).assign(kind='Forecast'), ahead.rename(columns={'forecast_orders': 'orders'})[['week_no', 'orders']].assign(kind='Forecast')])
    joined['week'], ahead['week'] = joined['week_no'].map(week_label), ahead['week_no'].map(week_label)
    WEEKS = [week_label(week) for week in range(9, 21)]
    axis = alt.X('week:N', sort=WEEKS, scale=alt.Scale(domain=WEEKS), title=None, axis=alt.Axis(labelOverlap=True))
    joined['on'] = joined['week_no'] == chosen_week
    base = alt.Chart(joined).encode(x=axis, y=alt.Y('orders:Q', title=None, scale=alt.Scale(domain=[0, float(joined['orders'].max()) * 1.15], nice=False), axis=alt.Axis(format=',.0f', tickCount=5)), color=alt.Color('kind:N', scale=alt.Scale(domain=['Actual', 'Forecast'], range=[NIGHT, LOSS])),
                                    tooltip=[alt.Tooltip('week:N', title='Week of'), alt.Tooltip('kind:N', title='Type'), alt.Tooltip('orders:Q', title='Night orders', format=',')])
    ends = joined[((joined['kind'] == 'Actual') & joined['week_no'].isin([9, 16])) | (joined['week_no'] == 20)]
    look.show_clickable(look.style(
        alt.Chart(ahead).mark_area(color=LOSS, opacity=0.2).encode(x=axis, y='low:Q', y2='high:Q')
        + base.mark_line(strokeWidth=2.5) + base.mark_point(filled=True, opacity=1, stroke='#FFFFFF', strokeWidth=2, cursor='pointer').encode(size=look.fade(80, 260)).add_params(look.pick('week_no', nearest=True))
        + alt.Chart(ends).mark_text(dy=-18, color=INK, fontSize=12.5, fontWeight=600).encode(x=axis, y='orders:Q', text=alt.Text('orders:Q', format=',')), 330), 'forecast', choose_week)

cards = ''
actual = query(f"SELECT city, COUNT(*) AS orders FROM orders WHERE day_part = 'Night' AND week_no = {chosen_week} GROUP BY 1").set_index('city')['orders'] if chosen_week and chosen_week <= 16 else None
for city in CITIES:
    row = ours.loc[city]
    if actual is not None:
        number, small = f'{actual[city]:,}', f'orders in the week of {week_label(chosen_week)}<br>{actual[city] / 28:.1f} per store each night'
    else:
        when = 'orders in the four-week forecast' if chosen_week is None else f'orders expected in the week of {week_label(chosen_week)}'
        number, small = f"{row['orders'] if chosen_week is None else weekly.at[chosen_week, city]:,.0f}", f"{when}<br>{row['orders_per_store_night']:.1f} per store each night, {row['needed_to_break_even']:.1f} needed"
        if chosen_week is None:
            small += f"<br><b style='color:{'#C4560C' if row['margin'] < 0 else '#34613B'};font-weight:600'>{rupees(row['margin'], 0)}</b> night margin"
    cards += f'<article class="{"chosen" if city == chosen else ""}" data-pick="{city}" role="button" tabindex="0" title="Show {city} in the chart"><h3>{city}</h3><p>{number}</p><small>{small}</small></article>'
look.clickable_html(f'<div class="zr">{cards}</div>', 'forecast_cities', choose_city)
margin = plans.groupby('plan', sort=False)['margin'].sum()
look.note(f'<b>{plan}:</b> {rupees(margin[plan], 0)} night margin in four weeks across the four cities, against {rupees(margin[NOW], 0)} if nothing changes. It assumes that customers who lose free delivery will order like those who always paid.' if plan != NOW else
          f'<b>If nothing changes,</b> night delivery loses about {rupees(-margin[NOW], 0)} in the four weeks after the cutoff. Choose another plan above to see what it would change.')
if plan == '₹25 fee and fewer stores':
    trial = saved('pilot_sensitivity').set_index('retained_pct')
    look.note(f'This plan keeps two stores each in Gurugram and Hyderabad throughout. At full retention the separate alternating pilot projects {rupees(trial.at[100, "pilot_margin"], 0)} across all cities. The pilot runs each store count for 14 nights per test city.')

    sensitivity = saved('retention_sensitivity')
    with st.expander('What if the remaining stores lose orders?'):
        look.table([[f'{r.retained_pct}%', *(rupees(x, 0) for x in (r.Gurugram, r.Hyderabad, r.total_margin, trial.at[r.retained_pct, 'pilot_margin']))]
                    for r in sensitivity.itertuples()], ['Orders kept', 'Gurugram rollout', 'Hyderabad rollout', 'All cities rollout', 'All cities pilot'])
        look.note('Four-week contribution at fixed earnings per retained order. Only two-store nights lose demand. Bengaluru and Mumbai keep four stores. At 90% both test cities miss the 38-order buffer. See Decision for the service limits.')

left, right = st.columns([3, 2])
with left, look.card('store_night'):
    place = CITIES[0] if chosen == ALL else chosen
    row = stores.loc[place]
    look.head(f'One night in a {place} store', f"{int(row['stores'])} stores · {row['expected']:.1f} orders per store, between {row['quiet_night']:.0f} on a quiet night and {row['busy_night']:.0f} on a busy one. Click an hour to compare the cities.")
    hours = pd.DataFrame([{'city': city, 'hour': hour, 'orders': stores.loc[city, f'hour_{hour:02d}']} for city in CITIES for hour in range(4)])
    hours['name'], hours['label'] = hours['hour'].map('{:02d}:00'.format), hours['orders'].map('{:.1f}'.format)
    picked = state.setdefault('store_hour', 0)
    mine = hours[hours['city'] == place].assign(on=lambda data: data['hour'] == picked)
    base = alt.Chart(mine).encode(x=alt.X('name:N', title=None), y=alt.Y('orders:Q', axis=None, scale=alt.Scale(domain=[0, float(mine['orders'].max()) * 1.18], nice=False)),
                                  tooltip=[alt.Tooltip('name:N', title='From'), alt.Tooltip('label:N', title='Orders in the hour')])
    look.show_clickable(look.style(base.mark_bar(color=NIGHT, cornerRadiusEnd=5, width={'band': 0.6}, cursor='pointer').encode(opacity=look.fade(0.45)).add_params(look.pick('hour')) + base.mark_text(dy=-10, color=INK, fontSize=12.5, fontWeight=600).encode(text='label:N'), 200),
                        'store_hour', lambda mark: state.update(store_hour=int(mark['hour'])))
    st.html('<div class="zi">' + f'<p>Orders per store<b>{picked:02d}:00 to {picked + 1:02d}:00</b></p>' + ''.join(f"<p>{city}<b>{hours[(hours['city'] == city) & (hours['hour'] == picked)]['label'].iloc[0]}</b></p>" for city in CITIES) + '</div>')
    look.note('Seven in ten orders came before 02:00. The hourly mix stays fixed. The Poisson range covered 91.7% of past checks on the original footprint. Coverage under new plans is unknown.')
with right, look.card('methods'):
    look.head('Why this method', 'Average error when forecasting weeks already known, %')
    methods = saved('forecast_methods')
    methods['label'] = methods['average_error_pct'].map('{:.2f}%'.format)
    look.show(look.bars(methods.assign(on=methods.index == 0), 'average_error_pct', 'method', [alt.Tooltip('method:N', title='Method'), alt.Tooltip('label:N', title='Average error'), alt.Tooltip('largest_error_pct:Q', title='Largest error, %', format='.2f')], sort=list(methods['method']), height=230))
    errors = saved('forecast_horizons')
    best = errors[errors.method == methods.method.iloc[0]]
    look.note('The last week gave the smallest overall error. Mean absolute percentage errors by horizon are ' +
              ', '.join(f'{r.weeks_ahead} wk {r.mape_pct:.2f}% ({r.origins} tests)' for r in best.itertuples()) +
              '. The windows overlap. Past errors do not guarantee future coverage.')
    ranges = future[future.week_no == 17]
    look.note('Approximate stress ranges by city, using rounded weekly limits · ' +
              ' · '.join(f'{r.city} ±{100*(r.high-r.forecast_orders)/r.forecast_orders:.1f}%' for r in ranges.itertuples() if r.city != ALL))

with st.expander('How accurate were complete four-week totals?'):
    totals = saved('forecast_totals')
    results = totals[totals.city == chosen]
    look.head(f'Last-week baseline · {chosen}', 'Two historical windows with three weeks in common. Both informed model selection.')
    look.table([[f'Weeks {r.first_week}–{r.last_week}', f'{r.forecast:,}', f'{r.actual:,}', f'{r.error:+,}', f'{r.absolute_error_pct:.2f}%']
                for r in results.itertuples()], ['Period', 'Forecast', 'Actual', 'Forecast − actual', 'Absolute error'])
    look.note('The chart above scores individual weeks. This table checks each four-week sum. Neither historical check validates a change in fees or store coverage.')
