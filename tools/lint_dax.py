"""Research only: lint the DAX in model_measures.py against the model.
Checks every 'Table'[Column] exists, every [Measure] reference exists, and brackets balance.
Usage: python lint_dax.py"""
import re, sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from model_spec import TABLES, CHOICES
from model_measures import MEASURES, CALC_COLUMNS
import build_model as B

cols = {t['name']: {c[1] for c in t['cols']} for t in TABLES}
for tn, lst in B.DATE_KEYS.items():
    cols[tn] |= {n for n, _ in lst}
for tn, lst in B.EXTRA.items():
    cols[tn] |= {n for n, _, _ in lst}
for (tn, cn) in CHOICES:
    cols[tn].add(cn + ' Label')
for tn, cn, *_ in CALC_COLUMNS:
    cols[tn].add(cn)
cols['Date'] = {'Date', 'Year', 'Quarter', 'Month Number', 'Month', 'Year Month', 'Day Name', 'Is Weekday', 'Is Future'}
measures = {m[1] for m in MEASURES}

problems = 0
def lint(label, expr):
    global problems
    if expr.count('(') != expr.count(')') or expr.count('{') != expr.count('}'):
        print(f'UNBALANCED  {label}'); problems += 1
    for tbl, col in re.findall(r"'([^']+)'\[([^\]]+)\]", expr):
        if tbl not in cols or col not in cols[tbl]:
            print(f'UNKNOWN COLUMN  {label}: {tbl}[{col}]'); problems += 1
    stripped = re.sub(r"'[^']+'\[[^\]]+\]", '', expr)
    for ref in re.findall(r'\[([^\]]+)\]', stripped):
        if ref not in measures and ref not in ('Date',):
            print(f'UNKNOWN MEASURE  {label}: [{ref}]'); problems += 1

for folder, name, expr, fmt in MEASURES:
    lint(name, expr)
for tn, cn, dt, expr in CALC_COLUMNS:
    lint(f'{tn}.{cn}', expr)
print('measures', len(MEASURES), 'problems', problems)
