"""Research only (reads): send the exact web API request each model query makes (one row, $top=1) to a live
environment, as the signed-in user, and report any request that fails.  This is the same request Power BI sends.
Usage: python check_odata.py <environment url>  (or set FS_ENV_URL)"""
import json, os, subprocess, sys, urllib.error, urllib.request
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from model_spec import TABLES, MERGE_SOURCES
from odata import odata_path

import os as _os; sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))
from dv import env_url, token
ENV = env_url()
tok = token(ENV)

jobs = [(t['name'], t['src'], [(c[0], c[2]) for c in t['cols']]) for t in TABLES]
# merge sources are requested by the model with these types (lookups matter: they are _x_value)
MERGE_TYPES = {'slakpiinstance': {'slakpiinstanceid': 'guid', 'status': 'choice', 'failuretime': 'dt'},
               'msdyn_agreementinvoiceproduct': {'msdyn_agreementinvoicesetup': 'lookup', 'msdyn_quantity': 'dec', 'msdyn_unitamount': 'dec'},
               'msdyn_rmareceipt': {'msdyn_rma': 'lookup', 'msdyn_datereceived': 'dt'},
               'bookableresourcebooking': {'msdyn_workorder': 'lookup', 'resource': 'lookup', 'starttime': 'dt'},
               'bookableresource': {'bookableresourceid': 'guid', 'msdyn_organizationalunit': 'lookup'}}
for src, cols in MERGE_SOURCES:
    jobs.append(('(merge) ' + src, src, [(c, MERGE_TYPES[src][c]) for c in cols]))

bad = 0
for name, src, cols in jobs:
    url = f"{ENV}/api/data/v9.2/{odata_path(src, cols)}&$top=1"
    try:
        r = json.load(urllib.request.urlopen(urllib.request.Request(url, headers={'Authorization': 'Bearer ' + tok, 'Accept': 'application/json'}), timeout=90))
        row = r['value'][0] if r['value'] else None
        print(f"{name:30s} OK   {'(no rows)' if row is None else str(len(row)) + ' properties'}")
    except urllib.error.HTTPError as e:
        bad += 1
        print(f"{name:30s} FAIL {e.code} {e.read().decode()[:230]}")
    except Exception as e:
        bad += 1
        print(f"{name:30s} FAIL {e}")
print('\nFAILED REQUESTS:', bad)
