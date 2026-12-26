"""Decision: the recommendation, what the ₹25 fee changes in each city, and a store calculator. Notebook 3 supplies the history and notebook 4 budgets the pilot."""
import altair as alt
import pandas as pd
import streamlit as st

import look
from data import CITIES, saved
from look import INK, MUTED, NIGHT, SOFT, rupees

NIGHTS, STORE_COST = 56, 2300   # eight weeks, and the cost of one store for one night
fee = saved('fee_by_city').set_index('city').loc[CITIES].reset_index()
state = st.session_state
focus = state.setdefault('focus', None)   # the city clicked in a chart, or None
state.setdefault('what_if_city', 'Gurugram')
fee['on'] = fee['city'].eq(focus) if focus else True


def choose(mark):
    """A click on a city highlights it in both charts and moves the store calculator to it."""
    state.focus = None if mark['city'] == focus else mark['city']
    state.what_if_city = mark['city']


def follow():
    state.focus = state.focus and state.what_if_city


look.title('Charge the ₹25 fee, then decide city by city', 'Eight-week simulation · 28 Sep–22 Nov 2026. The estimate assumes all customers would behave like the randomized paying group.')
st.html("""<div class="zr" style="--n:3">
<article class="dark"><h3>Everywhere</h3><p>₹25 fee</p><small>End free night delivery. Every customer pays the night fee.</small></article>
<article><h3>Bengaluru and Mumbai</h3><p>Keep going</p><small>Bengaluru projects a profit. Review Mumbai after four weeks and pause if its margin stays negative.</small></article>
<article><h3>Gurugram and Hyderabad</h3><p>Two vs four stores</p><small>Alternate for four weeks. On two-store nights require 38+ orders per store, positive margin, improvement and stable service.</small></article></div>""")

left, right = st.columns([3, 2])
with left, look.card('fee'):
    look.head('What the fee does to night margin', 'Total over the first eight weeks, ₹. Click a city to try its stores below.')
    points = pd.concat([fee.assign(case='As it was', total=fee['total_now']), fee.assign(case='₹25 fee for everyone', total=fee['total_with_fee'])])
    points['label'] = points['total'].map(lambda value: rupees(value, 0))
    y = alt.Y('city:N', sort=CITIES, title=None, axis=alt.Axis(labelFontSize=12.5, labelFontWeight=500, labelColor=INK, minExtent=78))
    x = lambda field: alt.X(f'{field}:Q', title=None, axis=alt.Axis(format='~s', grid=True, tickCount=6), scale=alt.Scale(domain=[-365000, 150000], nice=False))
    base = alt.Chart(points).encode(y=y, x=x('total'), tooltip=[alt.Tooltip('city:N', title='City'), alt.Tooltip('case:N', title='Case'), alt.Tooltip('label:N', title='Night margin')], opacity=look.fade())
    look.show_clickable(look.style(
        alt.Chart(pd.DataFrame({'zero': [0]})).mark_rule(color=INK, strokeWidth=1.5).encode(x='zero:Q')
        + alt.Chart(fee).mark_bar(height=8, color='#DDEFCB', cornerRadius=4).encode(y=y, opacity=look.fade(), x=x('total_now'), x2='total_with_fee:Q')
        + base.mark_point(size=260, filled=True, cursor='pointer').encode(color=alt.Color('case:N', scale=alt.Scale(domain=['As it was', '₹25 fee for everyone'], range=[SOFT, NIGHT]))).add_params(look.pick('city'))
        + base.transform_filter(alt.datum.case == 'As it was').mark_text(align='right', dx=-14, color=MUTED, fontSize=11.5, fontWeight=500).encode(text='label:N')
        + base.transform_filter(alt.datum.case != 'As it was').mark_text(align='left', dx=14, color=INK, fontSize=12.5, fontWeight=600).encode(text='label:N'), 330), 'fee', choose)
with right, look.card('risk'):
    look.head('The main risk is refunds', 'With the fee, if Zippto pays every refund in full, ₹')
    refunds = fee.assign(label=fee['total_with_fee_after_refunds'].map(lambda value: rupees(value, 0)))
    look.show_clickable(look.bars(refunds, 'total_with_fee_after_refunds', 'city', [alt.Tooltip('city:N', title='City'), alt.Tooltip('label:N', title='Night margin')], sort=CITIES, signed=True, click=True, height=250, space=0.5), 'refunds', choose)
    look.note('The cost sheet leaves refunds in revenue. Full liability leaves every city negative with four stores each. Confirm the actual share before committing.')

with look.card('try'):
    look.head('How many stores can each city support?', 'With the ₹25 fee for everyone, over eight weeks')
    left, right = st.columns([2, 3], gap='large', vertical_alignment='center')
    with left:
        where = st.segmented_control('City', CITIES, key='what_if_city', on_change=follow, required=True)
        stores = st.slider('Night stores open', 1, 4, 2, key='what_if_stores')
        kept = st.slider('Orders kept, %', 50, 100, 100, step=5, key='what_if_kept')
    row = fee.set_index('city').loc[where]
    per_order = (row['total_with_fee'] + 4 * NIGHTS * STORE_COST) / row['orders_with_fee']   # margin per order before the store cost
    kept_orders = row['orders_with_fee'] * kept / 100
    result = kept_orders * per_order - stores * NIGHTS * STORE_COST
    look_tone = 'loss' if result < 0 else ''
    with right:
        look.number_cards([
            ('Night margin', f"{'−' if result < 0 else ''}<i>₹</i>{abs(result):,.0f}", 'Over eight weeks', f"with {stores} night store{'' if stores == 1 else 's'}", 'falling' if result < 0 else 'rising', look_tone),
            ('Orders per store', f'{kept_orders / stores / NIGHTS:.1f}', 'Each night', 'with these choices', 'bag', ''),
            ('Needed', f'{STORE_COST / per_order:.1f}', 'Each night', 'to break even', 'coin', '')])
look.note('Nobody has tested closing stores, so the share of orders kept is a guess for you to try, not a prediction.')

risk = saved('refund_sensitivity')
with st.expander('Refund exposure and pilot rules'):
    look.head('Eight-week simulation with 12 stores', f"Full demand retention · break-even at {risk.break_even_pct.iloc[0]:.1f}% of refund value borne by Zippto")
    look.table([[f'{r.liability_pct}%', rupees(r.margin, 0)] for r in risk.itertuples()], ['Share of refunds borne', 'All-city margin'])
    look.note('Confirm refund liability first. In each test city randomly assign two of each weekday’s four occurrences to each store count. Charge ₹25 in both arms. Compare contribution after agreed refunds within city and weekday.')
    look.head('Proposed weekly service limits', 'Operations must confirm these tolerances. Compare cumulative matched weekdays within each city.')
    look.table([['On-time share', 'Down more than 2 percentage points'],
                ['Cancellation share of attempts', 'Up more than 1 percentage point'],
                ['Refunded GMV share', 'Up more than 0.5 percentage points'],
                ['Rider cost per delivery', 'Up more than ₹3']], ['Two stores vs four', 'Restore coverage and review'])
    look.note('Use the full operations log for cancellations. Require positive realized contribution and an improvement over four stores. Decide separately for each test city. Pause Mumbai if its four-week result is negative.')

budget = saved('pilot_budget')
with look.card('pilot_budget'):
    look.head('What the four-week test would cost', '23 Nov–20 Dec 2026 · ₹25 for everyone · full demand retention · no additional refund or switching costs')
    look.table([[r.city, *(rupees(x, 0) for x in (r.fee_margin, r.pilot_margin, r.rollout_margin))] for r in budget.itertuples()]
               + [['All cities', *(rupees(budget[k].sum(), 0) for k in ('fee_margin', 'pilot_margin', 'rollout_margin'))]],
               ['Night margin', '16 stores', 'Alternating pilot', '12 stores throughout'])
    look.note(f'The pilot saves {rupees(budget.pilot_margin.sum() - budget.fee_margin.sum(), 0)} versus keeping 16 stores. Gurugram and Hyderabad each run two stores on 14 nights and four on 14 nights. Bengaluru and Mumbai keep four. The pilot still loses money overall.')
    with st.expander('When to keep two stores'):
        gates = saved('pilot_thresholds')
        look.table([[r.city, f'{r.break_even_pct:.1f}%', f'{r.floor_pct:.1f}%', f'{r.orders_per_store_at_90:.1f}'] for r in gates.itertuples()],
                   ['Demand retained', 'Break-even', 'For 38 orders', 'Orders per store at 90%'])
        look.note('Count only the 14 two-store nights. Each city needs at least 1,064 deliveries across 28 store-nights. The 38-order buffer exceeds financial break-even. At 90% retention neither city clears it, even though Hyderabad would earn a profit. Also apply the margin and service checks above.')
