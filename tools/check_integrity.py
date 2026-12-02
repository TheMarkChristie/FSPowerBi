"""Research only (reads): referential integrity of every relationship in the model, against live data.
For each relationship: rows whose key is blank, rows whose key matches nothing in the 'one' side, and duplicate
keys on the 'one' side (a many-to-one relationship needs unique keys).  Usage: python check_integrity.py"""
import json, os, subprocess, sys, urllib.request, collections
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from model_spec import TABLES, REL
from odata import SETS, odata_name

import os as _os; sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))
from dv import env_url, token
ENV = env_url()
TOK = token(ENV)
def get(url):
    r = urllib.request.Request(url, headers={'Authorization': 'Bearer ' + TOK, 'Accept': 'application/json', 'Prefer': 'odata.maxpagesize=5000'})
    return json.load(urllib.request.urlopen(r, timeout=120))
cache = {}
def column_values(table_name, model_col):
    key = (table_name, model_col)
    if key in cache: return cache[key]
    t = next(t for t in TABLES if t['name'] == table_name)
    logical, _, typ = next(c for c in t['cols'] if c[1] == model_col)
    prop = odata_name(logical, typ)
    url = f"{ENV}/api/data/v9.2/{SETS[t['src']]}?$select={prop}"
    vals = []
    while url:
        d = get(url); vals += [r[prop] for r in d['value']]; url = d.get('@odata.nextLink')
    cache[key] = vals
    return vals

DERIVED = {'Created Date', 'Completed Date', 'Promised Date', 'Start Date', 'Visit Date Key', 'Invoice Date Key', 'Organisational Unit Id'}
print(f"{'from':44s} {'to':34s} {'rows':>6s} {'blank':>6s} {'orphan':>7s} {'dup keys':>9s}")
issues = 0
for ft, fc, tt, tc, active, flow in REL:
    if fc in DERIVED or tt == 'Date':
        continue
    fk = column_values(ft, fc); pk = column_values(tt, tc)
    keys = set(pk)
    blank = sum(1 for v in fk if not v)
    orphan = sum(1 for v in fk if v and v not in keys)
    dup = len(pk) - len(keys)
    flag = '' if orphan == 0 and dup == 0 else '  <-- CHECK'
    if orphan or dup: issues += 1
    print(f"{ft + '[' + fc + ']':44s} {tt + ('' if active else ' (inactive)'):34s} {len(fk):6d} {blank:6d} {orphan:7d} {dup:9d}{flag}")
print('\nrelationships with orphans or duplicate keys:', issues)
