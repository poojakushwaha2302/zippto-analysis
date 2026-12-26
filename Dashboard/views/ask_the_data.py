"""Ask the data: a chat. A question becomes a query, and the answer comes with a chart and the SQL behind it.
ask.py works out what was asked. This page writes the answer."""
import re

import altair as alt
import pandas as pd
import streamlit as st

import ask
import look
from data import GROUPS, query, week_label
from look import DAY, INK, LOSS, NIGHT, rupees

state = st.session_state
chat = state.setdefault('chat', [])   # {'question', 'plan', 'number'}, oldest first
KEEP = 10


def last_plan():
    return next((turn['plan'] for turn in reversed(chat) if turn['plan']['kind'] != 'unknown'), None)


def send(question, before=None):
    question = (question or '').strip()[:300]
    if question:
        number = state.chat_count = state.get('chat_count', 0) + 1
        plan = ask.understand(question, before or last_plan())
        asked = plan.get('before') or {}
        if plan['kind'] == 'why' and asked.get('kind') == 'measure':
            matches = query(ask.to_sql(asked)).dropna(subset=['answer'])
            if matches.empty:
                plan = {'kind': 'unknown', 'why': 'No matching orders to explain. Night service began on 28 September 2026. Try a later week or wider filters.'}
            elif not plan['city'] and asked['splits'] == ['City']:
                city = matches['split'].iloc[0]
                plan['city'] = (f'city IN ({city!r})', city)
        state.chat = [*state.chat, {'question': question, 'plan': plan, 'number': number}][-KEEP:]


def clear():
    state.chat = []


def name_of(split, value):
    if split == 'Week':
        return week_label(value)
    if split == 'Hour':
        return f'{int(value):02d}:00'
    if split == 'Weekday':
        return ask.WEEKDAYS[int(value) - 1]
    if split == 'Basket size':
        return value[3:]
    return {**GROUPS, 'NO_PROMO': 'No promo code'}.get(value, str(value).replace('-', '–') if split == 'Hour band' else str(value))


def written(metric, value):
    return ask.METRICS[metric][2].format(value).replace('₹-', '−₹')


def say(text, small=''):
    st.html(f'<p class="zsay">{text}{f"<small>{small}</small>" if small else ""}</p>')


# ---------- answers about the orders ----------
def beside(plan, value):
    """One more number to compare a single answer with: all cities, or the other part of the day."""
    filters = plan['filters']
    if plan['metric'] in ('Share of orders', 'Orders needed to break even') and 'city' not in filters or plan['metric'] == 'Share of orders':
        return ''
    if 'city' in filters or 'store' in filters:
        wider = {name: part for name, part in filters.items() if name not in ('city', 'store')}
        label = 'All cities together'
    elif 'part' in filters and 'hour' not in filters and 'band' not in filters and 'promo' not in filters and plan['metric'] != 'Orders per store per night':
        night = 'Night' in filters['part'][0]
        wider, label = {**filters, 'part': (f"day_part = '{'Day' if night else 'Night'}'", '')}, 'By day' if night else 'At night'
    else:
        return ''
    other = query(ask.to_sql({**plan, 'filters': wider}))['answer'].iloc[0]
    return '' if pd.isna(other) else f" {label}: {written(plan['metric'], other)}."


def measure(plan, turn):
    metric, rows, scope = plan['metric'], query(ask.to_sql(plan)), ask.scope(plan)
    if rows.empty or rows['answer'].isna().all():
        say(f'No orders match: {scope}.')
        return
    write = lambda value: written(metric, value)
    if metric.startswith('GMV') and re.search(r'\brevenue\b', turn['question'], re.I):
        look.note('The historical revenue shortcut means gross merchandise value. Ask for “net revenue” for Zippto’s 22% share after discounts plus fees.')
    if metric.startswith('Margin after') or metric == 'Margin before store cost':
        scope += ', per order'
    if not plan['splits']:
        value = rows['answer'].iloc[0]
        say(f'{metric}: <b>{write(value)}</b>.{beside(plan, value)}', f'{scope[0].upper()}{scope[1:]}.')
        return
    split = plan['splits'][0]
    rows = rows.dropna(subset=['answer'])
    rows['name'], rows['label'] = [name_of(split, value) for value in rows['split']], rows['answer'].map(write)
    if len(plan['splits']) == 2:
        both(plan, rows, scope, write)
        return
    high, low = rows.loc[rows['answer'].idxmax()], rows.loc[rows['answer'].idxmin()]
    if len(rows) == 1:
        text = f"{high['name']}: <b>{high['label']}</b>."
    elif high['label'] == low['label']:
        text = f"It is the same for all of them: <b>{high['label']}</b>."
    elif len(rows) == 2:
        text = f"{high['name']} <b>{high['label']}</b>, {low['name'][0].lower() + low['name'][1:] if split in ('Day or night', 'Before and after launch') else low['name']} <b>{low['label']}</b>. The gap is {write(high['answer'] - low['answer'])}."
    else:
        first, second = (low, high) if plan['low'] else (high, low)
        top, bottom = ('Best', 'Worst') if metric in ask.RUPEES else ('Highest', 'Lowest')
        text = f"{bottom if plan['low'] else top}: <b>{first['name']}, {first['label']}</b>. {top if plan['low'] else bottom}: {second['name']}, {second['label']}."
        if plan['top']:
            text = f"The {len(rows)} {(bottom if plan['low'] else top).lower()}, starting with <b>{first['name']}, {first['label']}</b>."
    losing = int((rows['answer'] < 0).sum())
    if metric in ask.RUPEES and losing:
        text += f" {'All of them lose' if losing == len(rows) and losing > 1 else f'{losing} of {len(rows)} lose{chr(115) if losing == 1 else str()}'} money." if len(rows) > 1 else ''
    if metric == 'Total margin' and plan['splits'] == ['City'] and plan['low'] and losing:
        unit = query(ask.to_sql({**plan, 'metric': 'Margin per order', 'top': None})).iloc[0]
        text += f" The lowest margin per order is in {unit['split']} at {rupees(unit['answer'])}."
    say(text, f"{metric} by {split[0].lower()}{split[1:]}: {scope}.")

    rows['next'] = [ask.inside(plan, split, value) for value in rows['split']]
    click, tips = rows['next'].ne('').all(), [alt.Tooltip('name:N', title=split), alt.Tooltip('label:N', title=metric)]
    go = lambda mark, follow=dict(zip(rows['name'], rows['next'])), plan=plan: send(follow[mark['name']], plan)
    data = rows[['name', 'answer', 'label']]
    if ask.SPLITS[split][2] and not plan['top'] and split != 'Basket size':
        chart = columns(data, tips, click)
    else:
        chart = look.bars(data, 'answer', 'name', tips, sort=list(data['name']), signed=bool((data['answer'] < 0).any()), click=click, height=max(96, 38 * len(data)))
    if click:
        look.show_clickable(chart, f"chat_{turn['number']}", go)
    else:
        look.show(chart, key=f"chart_{turn['number']}")


def columns(data, tips, click):
    """Upright bars for things that have their own order, such as weeks and hours."""
    low, high = min(float(data['answer'].min()), 0), max(float(data['answer'].max()), 0)
    room = (high - low or 1) * 0.14
    base = alt.Chart(data).encode(x=alt.X('name:N', sort=list(data['name']), title=None, axis=alt.Axis(labelOverlap=True)),
                                  y=alt.Y('answer:Q', axis=None, scale=alt.Scale(domain=[low - room * (low < 0), high + room * (high > 0)], nice=False)), tooltip=tips)
    marks = base.mark_bar(cornerRadiusEnd=5, width={'band': 0.62}, cursor='pointer' if click else 'default').encode(color=alt.condition(alt.datum.answer < 0, alt.value(LOSS), alt.value(NIGHT)))
    text = dict(color=INK, fontSize=12 if len(data) <= 10 else 10, fontWeight=600)
    return look.style((marks.add_params(look.pick('name')) if click else marks) + base.transform_filter(alt.datum.answer >= 0).mark_text(dy=-9, **text).encode(text='label:N')
                      + base.transform_filter(alt.datum.answer < 0).mark_text(dy=11, **text).encode(text='label:N'), 250)


def both(plan, rows, scope, write):
    """Two splits at once: two lines over time, or a table."""
    first, second = plan['splits']
    rows['other'] = [name_of(second, value) for value in rows['second']]
    high, low = rows.loc[rows['answer'].idxmax()], rows.loc[rows['answer'].idxmin()]
    top, bottom = ('Best', 'Worst') if plan['metric'] in ask.RUPEES else ('Highest', 'Lowest')
    say(f"{top}: <b>{high['name']}, {high['other']}, {high['label']}</b>. {bottom}: {low['name']}, {low['other']}, {low['label']}.", f'{plan["metric"]} by {first.lower()} and {second.lower()}: {scope}.')
    time, group = ('name', 'other') if first in ('Week', 'Hour') else ('other', 'name')
    if {first, second} & {'Week', 'Hour'} and rows[group].nunique() == 2:
        base = alt.Chart(rows[['name', 'other', 'answer', 'label']]).encode(
            x=alt.X(f'{time}:N', sort=list(dict.fromkeys(rows.sort_values('split' if time == 'name' else 'second')[time])), title=None), y=alt.Y('answer:Q', title=None, axis=alt.Axis(tickCount=4, format='~s')),
            color=alt.Color(f'{group}:N', scale=alt.Scale(range=[NIGHT, DAY])), tooltip=[alt.Tooltip(f'{time}:N', title='When'), alt.Tooltip(f'{group}:N', title='Which'), alt.Tooltip('label:N', title=plan['metric'])])
        look.show(look.style(base.mark_line(strokeWidth=2.5) + base.mark_point(size=60, filled=True, opacity=1, stroke='#FFFFFF', strokeWidth=2), 250))
        return
    across, down = ('name', 'other') if rows['name'].nunique() < rows['other'].nunique() else ('other', 'name')
    table = rows.pivot(index=down, columns=across, values='label').reindex(index=list(dict.fromkeys(rows[down])), columns=list(dict.fromkeys(rows[across]))).fillna('')
    look.table([[index, *row] for index, row in zip(table.index, table.to_numpy())], [first if down == 'name' else second, *table.columns], tall=len(table) > 14)


# ---------- answers saved by the notebooks ----------
def why(plan, _):
    rows = query(ask.to_sql(plan)).set_index('orders_are')
    if not {'Night', 'Compared with'}.issubset(rows.index):
        say('This selection has no comparison group. Choose one city or all cities.')
        return
    night, other = rows.loc['Night'], rows.loc['Compared with']
    place = plan['city'][1] if plan['city'] else ''
    lines = {'Net revenue': 'net_revenue', 'Rider': 'rider', 'Packaging': 'packaging', 'Night store': 'night_store', 'Margin': 'margin'}
    gap = {label: night[column] - other[column] for label, column in lines.items()}
    better = gap['Margin'] > 0
    cause = (max if better else min)([label for label in lines if label != 'Margin'], key=gap.get)
    reasons = {'Night store': f"a store costs ₹2,300 a night, and {'more' if better else 'only'} {night['orders_per_store']:.1f} orders share it", 'Rider': 'riders cost more at night',
               'Net revenue': f"each order brings in {'more' if better else 'less'}", 'Packaging': 'packaging costs differ'}
    if place:
        text = (f"In {place}, a night order earns <b>{rupees(night['margin'])}</b>, against {rupees(other['margin'])} in the other cities. The main reason is that {reasons[cause].replace('and more', 'and')}"
                + (f", against {other['orders_per_store']:.1f} elsewhere" if cause == 'Night store' else '') + '.')
    else:
        text = f"The main reason is that {reasons[cause]}. A night order earns <b>{rupees(night['margin'])}</b>, against {rupees(other['margin'])} by day."
    size, whole = abs(gap[cause]), abs(gap['Margin'])
    text += f' That explains {rupees(size)} of the {rupees(whole)} gap.' if size < whole else f' That alone {"adds" if better else "takes"} {rupees(size)} {"to" if better else "off"} each order.'
    say(text, 'Per order over all eight weeks since launch. Total loss also depends on order volume.')
    look.table([[label, rupees(night[column]), rupees(other[column]) if round(other[column], 2) else 'none', rupees(gap[label])] for label, column in lines.items()],
               ['Per order', f'{place} at night' if place else 'Night', 'Other cities at night' if place else 'Day', 'Difference'])


def why_late(plan, _):
    rows = query(ask.to_sql(plan)).set_index('day_part')
    night, day = rows.loc['Night'], rows.loc['Day']
    say(f"Because night is promised more time: <b>{night['promised_minutes']:.0f} minutes</b> against {day['promised_minutes']:.0f} by day. Within 10 minutes, only {night['within_10_minutes_pct']:.2f}% of night orders arrive, against {day['within_10_minutes_pct']:.2f}% of day orders.", 'All orders since the launch.')


def forecast(plan, _):
    rows = query(ask.to_sql(plan))
    if rows.empty:
        say('This plan has no results for that selection.')
        return
    place = f" in {plan['city'][1]}" if plan['city'] else ' across all four cities'
    scenario = plan.get('scenario', ask.BASELINE)
    week = plan.get('next_week')
    period = '23–29 November 2026' if week else '23 November–20 December 2026'
    answer = f"About <b>{rows.orders.sum():,.0f} night orders</b>{place} for {period}."
    if not week:
        answer += f" Night contribution <b>{rupees(rows.margin.sum(), 0)}</b>."
    if scenario == ask.BASELINE:
        if not plan['city']:
            limits = query("SELECT SUM(low) AS low, SUM(high) AS high FROM night_forecast WHERE city = 'All cities'" +
                           (" AND week_no = 17" if week else "")).iloc[0]
        elif len(rows) == 1:
            limits = rows.iloc[0]
        else:
            limits = None
        if limits is not None:
            answer += f" Historical error range {limits.low:,.0f} to {limits.high:,.0f} orders."
        note = 'Baseline at 22 November. Half of users keep free delivery. Historical ranges have no guaranteed coverage.'
        rows['label'] = [f'{row.orders:,.0f}  ({row.low:,.0f} to {row.high:,.0f})' for row in rows.itertuples()]
    else:
        note = {ask.FEE: 'All 16 stores stay open.',
                ask.ROLLOUT: 'Continuous 12-store rollout. Gurugram and Hyderabad keep two stores each, the other cities four.',
                ask.PILOT: 'Alternating pilot. Each test city runs two stores on 14 nights and four on 14 nights.'}[scenario]
        note += ' Assumes ₹25 for everyone, full retention and no extra refund or switching costs.'
        rows['label'] = rows.orders.map('{:,.0f}'.format)
    say(answer, note)
    if len(rows) > 1:
        look.show(look.bars(rows, 'orders', 'city', [alt.Tooltip('city:N', title='City'), alt.Tooltip('label:N', title='Night orders')], sort=list(rows['city']), height=38 * len(rows), space=0.55))
        if not week:
            look.table([[r.city, f'{r.orders:,.0f}', rupees(r.margin,0)] for r in rows.itertuples()], ['City','Orders','Margin'])


def liability(plan, _):
    rows = query(ask.to_sql(plan))
    row = rows.iloc[0]
    summary = f'Break-even at <b>{row.break_even_pct:.2f}%</b> of refund value.'
    if plan['share'] is not None:
        summary = f"At {plan['share']:g}% refund liability, contribution is <b>{rupees(row.margin)}</b>. " + summary
    say(summary, 'Historical eight-week simulation across all cities, 28 Sep–22 Nov. Assumes ₹25, 12 stores and full retention. Each additional rupee of liability costs ₹1 of contribution.')
    if len(rows) > 1:
        look.table([[f'{r.liability_pct:g}%', rupees(r.margin)] for r in rows.itertuples()], ['Liability','Margin'])


def retention(plan, _):
    row = query(ask.to_sql(plan)).iloc[0]
    amount = row.pilot_margin if plan['scenario'] == ask.PILOT else row.rollout_margin
    say(f"{plan['scenario']} at {plan['share']}% retention gives <b>{rupees(amount,0)}</b> network contribution.",
        'Four weeks from 23 November at ₹25. Demand changes only on two-store nights in Gurugram and Hyderabad.')
    look.table([['16 stores', rupees(row.fee_margin,0)], ['Alternating pilot', rupees(row.pilot_margin,0)],
                ['Continuous rollout', rupees(row.rollout_margin,0)]], ['Schedule','Four-week contribution'])


def decision(plan, _):
    rows = query(ask.to_sql(plan))
    if plan['city'] and rows['city'].nunique() == 1:
        margin, place = rows.set_index('plan')['margin'], plan['city'][1]
        fee, fewer = margin['₹25 fee for everyone'], margin['₹25 fee and fewer stores']
        advice = f'Keep night delivery in {place} and charge everyone the ₹25 fee.' if place in ('Bengaluru', 'Mumbai') else f'Charge the ₹25 fee and alternate two and four stores on matched weekdays in {place}. Require 38+ orders per store on two-store nights, positive incremental and actual margin, and stable service.'
        if place == 'Mumbai':
            advice += ' Pause after four weeks if margin remains negative.'
        say(f"<b>{advice}</b> In the 23 Nov–20 Dec forecast, {place} would make {rupees(margin['As it is now'], 0)} as it is now and {rupees(fee, 0)} with the fee" + (f', or {rupees(fewer, 0)} under continuous two-store operation at full retention.' if fewer != fee else '.'), 'The main risk is refunds, which the cost sheet leaves in revenue.')
    else:
        say('<b>Charge every customer the ₹25 night fee, keep Bengaluru and Mumbai, and test two versus four stores on matched weekdays in Gurugram and Hyderabad.</b>',
            'Night margin forecast for 23 Nov–20 Dec using data to 22 Nov. The fewer-stores bar assumes continuous consolidation at full retention. Ask for the alternating pilot separately. The main risk is refunds, which the cost sheet leaves in revenue.')
    total = rows.groupby('plan', sort=False, as_index=False)['margin'].sum()
    total['label'] = total['margin'].map(lambda value: rupees(value, 0))
    look.show(look.bars(total, 'margin', 'plan', [alt.Tooltip('plan:N', title='Plan'), alt.Tooltip('label:N', title='Night margin')], sort=list(total['plan']), signed=True, height=120))


def experiment(plan, _):
    rows = query(ask.to_sql(plan))
    frequency, margin = rows['change_pct'].iloc[[1, 3]]
    orders = rows.iloc[1]
    say(f"<b>More orders, less margin.</b> Night orders per assigned customer were {orders.free_delivery:.4f} with free delivery versus {orders.control:.4f} in control ({frequency}). Night margin per assigned customer changed by {margin}. Conversion and order value showed no clear change.",
        'Randomized fee test across all cities. Margin excludes shared store costs. See Experiment for adjusted p-values.')
    names = ['Customers with a night order', 'Night orders per customer', 'GMV per night order, ₹', 'Night margin per customer, ₹']
    look.table([[name, f'{row.control:,.4f}' if row.control < 1 else f'{row.control:,.2f}', f'{row.free_delivery:,.4f}' if row.free_delivery < 1 else f'{row.free_delivery:,.2f}', row.change_pct.replace('-', '−'), row.p_value] for name, row in zip(names, rows.itertuples())],
               ['Measure', 'Pays ₹25', 'Free delivery', 'Change', 'p-value'])


def novelty(plan, _):
    rows = query(ask.to_sql(plan))
    say(f"<b>The lift declined.</b> Free delivery brought {rows['lift_pct'].iloc[0]:.2f}% more night orders in the first week and an inconclusive {rows['lift_pct'].iloc[-1]:.2f}% in the last week.".replace('-', '−'), 'Extra night orders per customer, free delivery against the paying group.')
    data = pd.DataFrame({'name': rows['week_no'].map(week_label), 'answer': rows['lift_pct'], 'label': rows['lift_pct'].map(lambda value: f'{value:+.2f}%'.replace('-', '−'))})
    look.show(columns(data, [alt.Tooltip('name:N', title='Week of'), alt.Tooltip('label:N', title='Lift')], False))


def habit(plan, _):
    rows = query(ask.to_sql(plan)).set_index('night_customer')
    night, others = rows.loc[True], rows.loc[False]
    say(f"<b>No clear daytime increase.</b> Night customers placed {night['day_orders_before']:.2f} day orders each in the eight weeks before the launch and {night['day_orders_since']:.2f} in the eight weeks after. Everyone else went from {others['day_orders_before']:.2f} to {others['day_orders_since']:.2f}.", 'Only the fee was randomized. See Day orders for three more comparisons.')


def cleaning(plan, _):
    rows = query(ask.to_sql(plan))
    say('340,249 raw rows became <b>316,981 delivered orders</b>. 3,702 repeated rows were removed, and 102,224 rows stamped in UTC were moved to IST.', 'Each fix, in the order it was made. Notebook 1 shows the evidence.')
    look.table([[row.fix, f'{row.rows_before:,}', f'{row.rows_removed:,}', f'{row.values_changed:,}', f'{row.rows_after:,}'] for row in rows.itertuples()], ['Fix', 'Rows before', 'Removed', 'Values changed', 'Rows after'])


def meaning(plan, _):
    say(f"<b>{plan['term']}.</b> {ask.MEANINGS[plan['term']][1]}")


def unknown(plan, _):
    say(plan['why'])


ANSWERS = {'liability': liability, 'retention': retention, 'measure': measure, 'why': why, 'why late': why_late, 'forecast': forecast, 'decision': decision, 'experiment': experiment, 'novelty': novelty, 'habit': habit,
           'cleaning': cleaning, 'meaning': meaning, 'unknown': unknown}

# ---------- the page ----------
with st.container(horizontal=True, horizontal_alignment='distribute', vertical_alignment='top'):
    look.title('Ask the data', 'Ask in your own words, then follow up with “and in Mumbai?”, “by week” or “why?”. Open the SQL behind each data result.', width='content')
    if chat:
        st.button('Clear chat', on_click=clear, type='tertiary')

if not chat:
    with look.card('start'):
        look.head('Try one of these', 'Or type your own question below.')
        with st.container(horizontal=True, gap='small'):
            for example in ask.EXAMPLES:
                st.button(example, on_click=send, args=(example,))
    look.note('It knows orders, customers, GMV, order value, margin, repeat rate, delivery time, refunds, discounts, riders and stores, as an average, a total or a share, by city, store, hour, weekday, week, basket size, promo code or experiment group. '
              'Ask for net revenue, GMV after refunds, a two-store forecast, pilot margin or a share of refunds borne by Zippto. It also covers the experiment and recommendation.')

for turn in chat:
    with st.container(key=f"asked_{turn['number']}"):
        st.html(f"<p class='zme'>{turn['question'].replace('&', '&amp;').replace('<', '&lt;')}</p>", width='content')
    with st.container(key=f"reply_{turn['number']}", horizontal=True, gap='small', vertical_alignment='top'):
        st.html('<div class="zowl" aria-hidden="true"></div>', width='content')
        with st.container(key=f"card_reply_{turn['number']}"):
            ANSWERS[turn['plan']['kind']](turn['plan'], turn)
            unused = ask.left_out(turn['question'], turn['plan']) if turn['plan']['kind'] == 'measure' else []
            if unused:
                look.note(f"I did not use {' or '.join(f'“{word}”' for word in unused[:4])}, so check that this is the answer you wanted.")
            elif turn['plan']['kind'] in ('experiment', 'novelty', 'habit', 'cleaning') and turn['plan'].get('city'):
                look.note('This covers all four cities together.')
            if turn['plan']['kind'] not in ('meaning', 'unknown'):
                with st.expander('See the query'):
                    st.code(ask.to_sql(turn['plan']), language='sql')

if chat:
    with st.container(horizontal=True, gap='small', key='next'):
        for idea in ask.follow_ups(chat[-1]['plan']):
            st.button(idea, on_click=send, args=(idea,), key=f"next_{chat[-1]['number']}_{idea}")
    look.note('Answers come from matching words to a query, not from an AI model, so the same wording and context give the same result. If a wording is not understood, try a simpler one. Answers cover the weeks since the launch unless you say otherwise.')

typed = st.chat_input('For example: margin per order in Gurugram at night')
if typed:
    send(typed)
    st.rerun()
