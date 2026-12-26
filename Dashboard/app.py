"""Zippto Night Owl dashboard. Run from the project folder:  py -m streamlit run Dashboard/app.py

data.py   loads the clean files and applies the filters
look.py   colours, cards, tables and chart styles
ask.py    turns a typed question into a query
images/   the logo and the owl
views/    one file per page
"""
import streamlit as st

import look
from data import ROOT

st.set_page_config(page_title='Zippto Night Owl', page_icon='🦉', layout='wide', initial_sidebar_state='locked')
look.apply()
st.logo(str(ROOT / 'Dashboard' / 'images' / 'logo.svg'), size='large')

page = st.navigation({
    'Report': [
        st.Page('views/overview.py', title='Overview', default=True),
        st.Page('views/drill_down.py', title='Drill-down', url_path='drill-down'),
        st.Page('views/experiment.py', title='Experiment', url_path='experiment'),
        st.Page('views/decision.py', title='Decision', url_path='decision')],
    'Bonus': [
        st.Page('views/day_orders.py', title='Day orders', url_path='day-orders'),
        st.Page('views/forecast.py', title='Forecast', url_path='forecast'),
        st.Page('views/ask_the_data.py', title='Ask the data', url_path='ask')],
    'More': [
        st.Page('views/insights.py', title='Insights', url_path='insights'),
        st.Page('views/answers.py', title='The 12 answers', url_path='answers')],
}, expanded=True)

page.run()
