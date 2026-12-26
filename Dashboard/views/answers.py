"""The 12 answers from Output/answer_table.csv, each with its query."""
import csv

import streamlit as st

import look
from data import OUTPUT

look.title('The 12 questions, answered', 'Open a question to see the query behind it.')
with open(OUTPUT / 'answer_table.csv', encoding='utf-8-sig', newline='') as file:
    for item in csv.DictReader(file):
        with st.expander(f"{item['question_no']}. {item['question'].replace('**', '')}  \n**{item['answer'].replace('-₹', '−₹')}**"):
            if item['note']:
                st.markdown(item['note'])
            st.code(item['query'], language='sql')
