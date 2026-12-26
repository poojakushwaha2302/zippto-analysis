"""Loads the clean files from Output/, draws the filters and turns them into SQL."""
from datetime import date, timedelta
from pathlib import Path

import duckdb
import pandas as pd
import streamlit as st

ROOT = Path(__file__).resolve().parent.parent
OUTPUT = ROOT / 'Output'
CITIES = ['Bengaluru', 'Mumbai', 'Gurugram', 'Hyderabad']
BANDS = ['00-04 Night', '06-10 Morning', '10-14 Midday', '14-18 Afternoon', '18-22 Evening', '22-24 Late']
GROUPS = {'free_delivery': 'Free delivery', 'control': 'Pays ₹25'}
WEEK_1, LAUNCH, WEEK_16 = date(2026, 8, 3), date(2026, 9, 28), date(2026, 11, 16)   # Mondays. Night delivery launched in week 9
FILTERS = {'cities': [], 'bands': [], 'groups': [], 'weeks': (LAUNCH, WEEK_16)}

SAVED = {'users': 'experiment_users', **{name: name for name in ('night_forecast', 'forecast_plans', 'experiment_results', 'experiment_by_week', 'data_quality', 'refund_sensitivity', 'pilot_budget', 'pilot_sensitivity')}}   # tables Ask the data can also use

METRICS = """COUNT(*)                  AS orders,
             SUM(gmv)                  AS gmv,
             AVG(gmv)                  AS aov,
             AVG(contribution_margin)  AS margin,
             100.0 * AVG(is_on_time)   AS on_time"""


def week_label(week):
    """The Monday a week starts on, such as 28 Sep for week 9."""
    start = monday(week)
    return f'{start.day} {start:%b}'


@st.cache_resource(show_spinner='Loading 316,981 orders…')
def database():
    con = duckdb.connect()
    con.execute(f"""
        CREATE TABLE orders AS
        SELECT order_id, customer_id, store_id, rider_id, city, created_at_ist, order_date, week_start, week_no, order_hour, day_part, period,
               experiment_group, promo_code, delivered_minutes, promised_minutes, is_on_time, gmv, net_gmv, refund_amount, discount, delivery_fee, net_revenue,
               rider_cost, packaging_cost, store_cost_share, contribution_margin,
               CASE WHEN order_hour < 4  THEN '00-04 Night'     WHEN order_hour < 10 THEN '06-10 Morning'
                    WHEN order_hour < 14 THEN '10-14 Midday'    WHEN order_hour < 18 THEN '14-18 Afternoon'
                    WHEN order_hour < 22 THEN '18-22 Evening'   ELSE '22-24 Late' END AS hour_band
        FROM read_csv('{(OUTPUT / 'orders_clean.csv').as_posix()}', header=true)
    """)
    for table, file in SAVED.items():
        con.execute(f"CREATE TABLE {table} AS SELECT * FROM read_csv('{(OUTPUT / f'{file}.csv').as_posix()}', header=true)")
    return con


def query(sql):
    return database().cursor().execute(sql).df()


@st.cache_data
def saved(name, **options):
    return pd.read_csv(OUTPUT / f'{name}.csv', **options)


def _in_list(column, chosen, every):
    if not chosen or len(chosen) == len(every):
        return 'TRUE'
    return f"{column} IN ({', '.join(repr(value) for value in chosen)})"


def monday(week):
    return WEEK_1 + timedelta(weeks=int(week) - 1)


def band_of(hour):
    return next(band for band in BANDS if int(band[:2]) <= hour < int(band[3:5]))


def _reset():
    st.session_state.update(FILTERS)


def filters():
    """The four filter buttons at the top right of Overview and Drill-down. Each one shows what is chosen."""
    for name, default in FILTERS.items():
        st.session_state.setdefault(name, default)
    state, keep = st.session_state, {'persist_state': 'session', 'label_visibility': 'collapsed'}
    short = lambda band: band.split(' ')[0].replace('-', '–')
    day = lambda date: f'{date.day} {date:%b}'
    label = lambda chosen, everything, many, write=str: everything if not chosen else write(chosen[0]) if len(chosen) == 1 else f'{len(chosen)} {many}'
    with st.container(key='filters', horizontal=True, width='content', gap='xsmall'):
        if any(state[name] != default for name, default in FILTERS.items()):
            st.button('Reset', on_click=_reset, type='tertiary', key='reset')
        with st.popover(label(state.cities, 'All cities', 'cities'), icon=':material/location_on:', key='open_cities'):
            st.pills('City', CITIES, selection_mode='multi', key='cities', **keep)
        with st.popover(label(state.bands, 'All hours', 'time slots', short), icon=':material/schedule:', key='open_bands'):
            st.pills('Hours', BANDS, selection_mode='multi', key='bands', format_func=short, **keep)
        with st.popover(label(state.groups, 'All customers', 'groups', GROUPS.get), icon=':material/group:', key='open_groups'):
            st.caption('Experiment group')
            st.pills('Experiment group', list(GROUPS), selection_mode='multi', key='groups', format_func=GROUPS.get, **keep)
        with st.popover(' to '.join(day(date) for date in state.weeks), icon=':material/calendar_month:', key='open_weeks'):
            st.caption('Weeks starting. Night delivery launched on 28 September 2026.')
            st.slider('Weeks starting', WEEK_1, WEEK_16, step=timedelta(weeks=1), format='D MMM', key='weeks', **keep)


def click(**values):
    """A click in a chart filters the page to what was clicked. A second click on the same thing clears it."""
    again = all(st.session_state[name] == value for name, value in values.items())
    st.session_state.update({name: FILTERS[name] for name in values} if again else values)


def chosen_weeks():
    """The first and last week number in the week filter."""
    return tuple((day - WEEK_1).days // 7 + 1 for day in st.session_state.get('weeks') or FILTERS['weeks'])


def where(skip=()):
    """The filters as a SQL condition. An empty filter means everything is included.
    A chart that sets a filter skips that filter itself, so it can still show what was not chosen, faded."""
    chosen = {name: [] if name in skip else st.session_state.get(name) for name in ('cities', 'bands', 'groups')}
    first, last = chosen_weeks()
    if 'weeks' in skip:
        first, last = (1 if first < 9 else 9), 16
    return ' AND '.join([_in_list('city', chosen['cities'], CITIES), _in_list('hour_band', chosen['bands'], BANDS),
                         _in_list('experiment_group', chosen['groups'], GROUPS), f'week_no BETWEEN {first} AND {last}'])


def filter_summary():
    state = st.session_state
    start, end = chosen_weeks()
    return ' · '.join([', '.join(state.cities) or 'All cities', ', '.join(state.bands) or 'All hours',
                       ', '.join(GROUPS[g] for g in state.groups) or 'Both groups', f'Weeks {start}–{end}'])
