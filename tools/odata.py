"""Web API (OData) naming for the model's queries.  Shared by build_model.py and check_odata.py so the report
and the check can never disagree about the request.

A Dataverse lookup column is returned by the web API as  _<name>_value  (a GUID); everything else keeps its
logical name.  Entity set names come from entity_sets.json (fetch_entity_sets.py reads them from metadata).
"""
import json, os
HERE = os.path.dirname(os.path.abspath(__file__))
with open(os.path.join(HERE, 'entity_sets.json'), encoding='utf-8') as f:
    SETS = json.load(f)

def odata_name(logical, typ):
    return f'_{logical}_value' if typ == 'lookup' else logical

def odata_path(src, cols):
    """cols: [(logical, ..., type)] with type last -> relative request path with only those columns"""
    sel = ','.join(odata_name(c[0], c[-1]) for c in cols)
    return f'{SETS[src]}?$select={sel}'
