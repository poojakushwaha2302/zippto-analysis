"""Runs the query behind each of the 12 answers and compares its result with the saved answer.

Usage, from the project folder:  py check_answers.py
Needs only duckdb. Reads Output/ and Data/, writes nothing, and exits with 1 if any answer differs.
"""
import csv
import os
import re
import sys
from pathlib import Path

import duckdb

PROJECT = Path(__file__).resolve().parent
# The output format is part of the contract. Select by column, rank and group
# so an unrelated numeric cell can never stand in for the requested answer.
def formatted(number, rows):
    def money(x):
        return f"{'-' if x < 0 else ''}₹{abs(x):,.2f}"

    if number in (1, 10, 11):
        key = {1:'delivered_orders', 10:'duplicate_rows_removed', 11:'utc_stamped_rows'}[number]
        return f"{rows[0][key]:,}"
    if number == 2:
        assert [r['city_rank'] for r in rows] == [1,2,3,4]
        assert [r['net_gmv'] for r in rows] == sorted((r['net_gmv'] for r in rows), reverse=True)
        assert all(abs(r['net_gmv'] - r['gmv'] + r['refunds']) < .01 for r in rows)
        return '; '.join(f"{r['city_rank']}. {r['city']} {money(r['net_gmv'])}" for r in rows)
    if number in (3, 8):
        key = 'night_share_pct' if number == 3 else 'night_repeat_rate_pct'
        return f"{rows[0][key]:.2f}%"
    if number in (4, 5, 6, 9):
        key = {4:'average_order_value', 5:'on_time_pct', 6:'margin_per_order', 9:'refund_rate_pct'}[number]
        values = {r['day_part']: r[key] for r in rows}
        show = money if number in (4,6) else lambda x: f'{x:.2f}%'
        return f"Night {show(values['Night'])}, day {show(values['Day'])}"
    if number == 7:
        worst = min(rows, key=lambda r: r['margin_per_night_order'])
        assert worst == rows[0]
        return f"{worst['city']} ({money(worst['margin_per_night_order'])} per night order)"
    groups = {r['experiment_group']: r for r in rows}
    assert sum(r['assigned_users'] for r in rows) == 42000
    assert all(abs(float(r['night_orders_per_user']) - r['night_orders']/r['assigned_users']) < .000051 for r in rows)
    free, control = groups['free_delivery'], groups['control']
    return (f"Free delivery {free['night_orders_per_user']}, control {control['night_orders_per_user']}"
            f"; lift {free['lift_over_control_pct']:.2f}%")


def main():
    sys.stdout.reconfigure(encoding='utf-8')
    os.chdir(PROJECT / 'Notebooks')  # queries 10 and 11 read ../Data/orders.csv, as they do in the notebook
    con = duckdb.connect()
    for table in ('orders_clean', 'experiment_users', 'data_quality'):
        con.execute(f"CREATE TABLE {table} AS SELECT * FROM read_csv('../Output/{table}.csv')")

    with open('../Output/answer_table.csv', encoding='utf-8-sig', newline='') as file:
        answers = list(csv.DictReader(file))

    official = dict(re.findall(r'^(\d+)\. (.+)$', (PROJECT/'questions.md').read_text(encoding='utf-8').replace('**',''), re.M))
    assert [r['question_no'] for r in answers] == [str(i) for i in range(1,13)]
    failed = 0
    for item in answers:
        number = int(item['question_no'])
        cursor = con.execute(item['query'])
        columns = [c[0] for c in cursor.description]
        rows = [dict(zip(columns, r)) for r in cursor.fetchall()]
        expected_count = {2:4, 4:2, 5:2, 6:2, 7:4, 9:2, 12:2}.get(number, 1)
        ok = (len(rows) == expected_count and official[str(number)].strip() == item['question']
              and formatted(number, rows) == item['answer'])
        failed += not ok
        print(f"{'OK  ' if ok else 'DIFF'} {item['question_no']:>2}. {item['answer']}")

    print(f'\n{len(answers) - failed} of {len(answers)} answers match their query.')
    return 1 if failed or len(answers) != 12 else 0


if __name__ == '__main__':
    sys.exit(main())
