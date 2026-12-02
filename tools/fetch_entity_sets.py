"""Research only (reads): write entity_sets.json (logical name -> web API entity set name) for every table the
model reads, from a live environment's metadata.  Usage: python fetch_entity_sets.py <environment url>  (or set FS_ENV_URL)"""
import json, os, subprocess, sys, urllib.request
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from model_spec import TABLES, MERGE_SOURCES

import os as _os; sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))
from dv import env_url, token
ENV = env_url()
tok = token(ENV)
names = sorted({t['src'] for t in TABLES} | {s for s, _ in MERGE_SOURCES})
out = {}
for n in names:
    url = f"{ENV}/api/data/v9.2/EntityDefinitions(LogicalName='{n}')?$select=EntitySetName"
    r = json.load(urllib.request.urlopen(urllib.request.Request(url, headers={'Authorization': 'Bearer ' + tok}), timeout=60))
    out[n] = r['EntitySetName']
with open(os.path.join(HERE, 'entity_sets.json'), 'w', encoding='utf-8') as f:
    json.dump(out, f, indent=1)
print(len(out), 'entity sets written')
for k, v in out.items():
    if k != v and k + 's' != v:
        print('  irregular:', k, '->', v)
