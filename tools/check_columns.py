"""Research only (reads, no writes): check every table and column in model_spec.py against a live
Field Service environment's metadata.  Reports:
  MISSING  - the column is not in the environment (spec wrong, or older Field Service version)
  NOT OOB  - the column or table carries a publisher prefix other than msdyn_: must NOT be in the model
Usage: python check_columns.py <environment url>  (or set FS_ENV_URL)
"""
import json, subprocess, sys, urllib.request, urllib.error
sys.path.insert(0, __file__.rsplit('\\', 1)[0].rsplit('/', 1)[0])
from model_spec import TABLES, MERGE_SOURCES

import os as _os; sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))
from dv import env_url, token
ENV = env_url()

TOK = token(ENV)

def is_oob(logical):
    """Out of the box = a base Dataverse name (no prefix) or Microsoft's msdyn_ Field Service schema.
    Any other publisher prefix (prx3_, new_, cr..._) is custom.  The IsCustom* metadata flags are
    not used: Field Service ships as a managed solution, so they are true for msdyn_ as well."""
    return '_' not in logical or logical.startswith('msdyn_')

def get(path):
    req = urllib.request.Request(f'{ENV}/api/data/v9.2/{path}', headers={'Authorization': 'Bearer ' + TOK, 'Accept': 'application/json'})
    try:
        return json.load(urllib.request.urlopen(req, timeout=60))
    except urllib.error.HTTPError as e:
        return {'error': e.code, 'body': e.read().decode()[:200]}

seen = {}
problems = 0
ALL = list(TABLES) + [dict(name='(merge) ' + src, src=src, cols=[(c, c, 'x') for c in cols]) for src, cols in MERGE_SOURCES]
for t in ALL:
    src = t['src']
    if src not in seen:
        ent = get(f"EntityDefinitions(LogicalName='{src}')?$select=LogicalName,IsCustomEntity")
        attrs = get(f"EntityDefinitions(LogicalName='{src}')/Attributes?$select=LogicalName,AttributeType,IsCustomAttribute,AttributeOf")
        seen[src] = (ent, attrs)
    ent, attrs = seen[src]
    if 'error' in ent:
        print(f"[TABLE MISSING] {t['name']} ({src}): {ent}")
        problems += 1
        continue
    flag = '' if is_oob(src) else ' NOT OOB TABLE'
    by = {a['LogicalName']: a for a in attrs['value']}
    bad = []
    for logical, disp, typ in t['cols']:
        a = by.get(logical)
        if a is None:
            bad.append(f'MISSING {logical}')
        elif not is_oob(logical):
            bad.append(f'NOT OOB {logical}')
    print(f"{t['name']:28s} {src:34s} {len(t['cols']):2d} cols{flag}  {'OK' if not bad else ''}")
    for b in bad:
        print('      ' + b)
        problems += 1
print('\nPROBLEMS:', problems)
