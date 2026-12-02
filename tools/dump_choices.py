"""Research only (reads): print the live option values and labels for choice columns the Field Service
schema reference does not cover.  Usage: python dump_choices.py <environment url>  (or set FS_ENV_URL)"""
import json, subprocess, sys, urllib.request

import os as _os; sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))
from dv import env_url, token
ENV = env_url()
tok = token(ENV)

WANT = [('slakpiinstance', 'status', 'Picklist'), ('opportunity', 'salesstagecode', 'Picklist'),
        ('opportunity', 'statecode', 'State'), ('opportunity', 'statuscode', 'Status'),
        ('quote', 'statecode', 'State'), ('quote', 'statuscode', 'Status'),
        ('bookableresource', 'resourcetype', 'Picklist')]

for table, col, kind in WANT:
    url = (f"{ENV}/api/data/v9.2/EntityDefinitions(LogicalName='{table}')/Attributes(LogicalName='{col}')"
           f"/Microsoft.Dynamics.CRM.{kind}AttributeMetadata?$select=LogicalName&$expand=OptionSet($select=Options)")
    try:
        r = json.load(urllib.request.urlopen(urllib.request.Request(url, headers={'Authorization': 'Bearer ' + tok}), timeout=60))
        opts = {o['Value']: (o['Label']['UserLocalizedLabel'] or {}).get('Label') for o in r['OptionSet']['Options']}
        print(f"{table}.{col}: {opts}")
    except Exception as e:
        print(f"{table}.{col}: FAILED {e}")
