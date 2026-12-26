"""Experiment: what free night delivery changed, and whether it lasted. The numbers come from notebook 3."""
import altair as alt
import pandas as pd
import streamlit as st

import look
from data import saved, week_label
from look import INK, MUTED, NIGHT

compliance = saved('fee_compliance').set_index('experiment_group')
look.title('Free delivery raised orders but reduced margin',
           '42,000 customers were split at random. 21,098 got free night delivery and 20,902 paid ₹25. Five baseline checks found no clear imbalance.')

results = saved('experiment_results', dtype=str)
CARDS = [('Conversion', 'Placed at least one night order', 'flat', 'No clear change'), ('Frequency', 'Night orders per customer', 'up', 'A real increase'),
         ('Order value', 'GMV per night order', 'flat', 'No clear change'), ('Margin', 'Margin per user before store cost', 'down', 'A real fall')]
html = ''
for (name, what, tone, verdict), row in zip(CARDS, results.itertuples()):
    low, high = (float(part) for part in row.range_95.split(' to '))
    reach = max(abs(low), abs(high)) * 1.15
    place = lambda value: 50 + 50 * value / reach
    html += (f'<article class="{tone}"><h3>{name}</h3><small>{what}</small><p>{row.change_pct.replace("-", "−")}</p><small>{verdict}, p = {row.p_value}</small>'
             f'<div class="range" title="95% range of the difference: {row.range_95}"><s style="left:{place(low):.1f}%;width:{place(high) - place(low):.1f}%"></s><q style="left:50%"></q><u style="left:{place(float(row.difference)):.1f}%"></u></div>'
             f'<small>{"The range crosses zero" if low < 0 < high else "The range stays clear of zero"}</small></article>')
st.html(f'<div class="zr">{html}</div>')

with look.card('lift'):
    look.head('The lift declined over eight weeks', 'Extra night orders per customer with free delivery, % over the paying group, with the 95% range. Click a week to compare the two groups.')
    week = saved('experiment_by_week').assign(week=lambda data: data['week_no'].map(week_label), label=lambda data: data['lift_pct'].map(lambda value: f'{value:+.2f}%'.replace('-', '−')))
    chosen = st.session_state.setdefault('lift_week', 16)
    week['on'] = week['week_no'] == chosen
    base = alt.Chart(week).encode(x=alt.X('week:N', sort=None, title=None), tooltip=[
        alt.Tooltip('week:N', title='Week of'), alt.Tooltip('label:N', title='Lift'), alt.Tooltip('range_low:Q', title='Range from (%)', format='+.2f'), alt.Tooltip('range_high:Q', title='Range to (%)', format='+.2f')])
    look.show_clickable(look.style(
        base.mark_area(color='#DDEFCB', opacity=0.75, interpolate='monotone').encode(y=alt.Y('range_low:Q', title=None, axis=alt.Axis(tickCount=6, format='+.0f')), y2='range_high:Q')
        + alt.Chart(pd.DataFrame({'zero': [0]})).mark_rule(color=MUTED, strokeWidth=1.5).encode(y='zero:Q')
        + base.mark_line(color=NIGHT, strokeWidth=2.5, interpolate='monotone').encode(y='lift_pct:Q')
        + base.mark_point(color=NIGHT, filled=True, opacity=1, stroke='#FFFFFF', strokeWidth=2, cursor='pointer').encode(y='lift_pct:Q', size=look.fade(90, 260)).add_params(look.pick('week_no', nearest=True))
        + base.mark_text(dy=-17, color=INK, fontSize=12.5, fontWeight=600).encode(y='lift_pct:Q', text='label:N'), 380), 'lift', lambda mark: st.session_state.update(lift_week=mark['week_no']))
    row = week.set_index('week_no').loc[chosen]
    signed = lambda value: f'{value:+.2f}%'.replace('-', '−')
    st.html('<div class="zi">' + ''.join(f'<p>{name}<b>{value}</b></p>' for name, value in [
        ('Week of', row['week']), ('Pays ₹25', f"{row['control_per_100']:.2f}"), ('Free delivery', f"{row['free_per_100']:.2f}"),
        ('Lift', row['label']), ('95% range', f"{signed(row['range_low'])} to {signed(row['range_high'])}")]) + '</div>')
    look.note('The two groups are shown as night orders per 100 customers in that week.')

with look.card('results'):
    look.head('The full readout', 'Every assigned customer counts, including those who never ordered. Margin is before the store cost.')
    NAMES = ['Customers with a night order', 'Night orders per customer', 'GMV per night order, ₹', 'Night margin per customer, ₹']
    minus = lambda text: text.replace('-', '−') if 'e-' not in text else text
    look.table([[name, row.control, row.free_delivery, row.difference.replace('-', '−'), row.range_95.replace('-', '−'), minus(row.change_pct), row.p_value, row.p_corrected]
                for name, row in zip(NAMES, results.itertuples())], ['Measure', 'Pays ₹25', 'Free', 'Difference', '95% range', 'Change', 'p-value', 'Corrected p'])
look.note('Holm adjustment covers four outcomes. The intervals show absolute differences. Only the fee was randomized. Both groups had night access.')

look.note(f"Fee check · {compliance.loc['control','night_orders']:,} control orders at ₹25 and {compliance.loc['free_delivery','night_orders']:,} free orders at ₹0. Mismatches · {compliance.mismatches.sum():,}. Both groups shared the same store network.")
