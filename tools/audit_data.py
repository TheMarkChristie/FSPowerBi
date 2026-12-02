"""Research only (reads): audit the live data behind the model, independently of the model and its DAX.
Reports row counts for every table, and the true figures for each page's headline measures, computed straight
from the Dataverse web API, so they can be compared with what Power BI shows.
Writes ..\\DATA_AUDIT.md.  Usage: python audit_data.py <environment url>  (or set FS_ENV_URL)"""
import collections, json, os, subprocess, sys, urllib.parse, urllib.request
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from model_spec import TABLES
from odata import SETS

import os as _os; sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))
from dv import env_url, token
ENV = env_url()
TOK = token(ENV)

def get(url):
    r = urllib.request.Request(url, headers={'Authorization': 'Bearer ' + TOK, 'Accept': 'application/json', 'Prefer': 'odata.maxpagesize=5000'})
    return json.load(urllib.request.urlopen(r, timeout=120))

def rows(entity, select, flt=None):
    url = f"{ENV}/api/data/v9.2/{SETS.get(entity, entity)}?$select={select}" + (f"&$filter={urllib.parse.quote(flt)}" if flt else '')
    out = []
    while url:
        d = get(url)
        out += d['value']
        url = d.get('@odata.nextLink')
    return out

def money(x): return f'{x:,.2f}'
L = []
def A(s=''): L.append(s)

A(f'# Data audit: {ENV}')
A('')
A('Read straight from the Dataverse web API, independent of the Power BI model. Compare these figures with the report.')
A('')

# ---- 1 row counts ------------------------------------------------------------------------------
A('## Rows per table')
A('')
A('| Model table | Dataverse table | Rows |')
A('| --- | --- | ---: |')
counts = {}
for t in TABLES:
    pk = t['cols'][0][0]
    n = len(rows(t['src'], pk))
    counts[t['name']] = n
    A(f"| {t['name']} | `{t['src']}` | {n:,} |")
A('')
empty = [k for k, v in counts.items() if v == 0]
A('**Empty tables (pages that use them will show nothing):** ' + (', '.join(empty) if empty else 'none'))
A('')

# ---- 2 work orders ----------------------------------------------------------------------------
wo = rows('msdyn_workorder', 'msdyn_workorderid,msdyn_systemstatus,msdyn_totalamount,_msdyn_serviceterritory_value,_msdyn_workordertype_value,_msdyn_serviceaccount_value,_msdyn_priority_value,msdyn_timetopromised,msdyn_completedon,createdon,_msdyn_parentworkorder_value,_msdyn_workorderarrivaltimekpiid_value,_msdyn_workorderresolutionkpiid_value')
names = {690970000: 'Unscheduled', 690970001: 'Scheduled', 690970002: 'In Progress', 690970003: 'Completed', 690970004: 'Posted', 690970005: 'Canceled'}
st = collections.Counter(w['msdyn_systemstatus'] for w in wo)
A('## Page 1: work orders')
A('')
A('| Measure | Expected |')
A('| --- | ---: |')
A(f"| Work orders (all) | {len(wo):,} |")
A(f"| Open Work Orders (Unscheduled + Scheduled + In Progress) | {st[690970000] + st[690970001] + st[690970002]:,} |")
A(f"| Unscheduled Work Orders | {st[690970000]:,} |")
A(f"| Completed Work Orders (Completed + Posted) | {st[690970003] + st[690970004]:,} |")
A('| By status | ' + ', '.join(f'{names.get(k, k)} {v}' for k, v in sorted(st.items())) + ' |')
parents = {w['_msdyn_parentworkorder_value'] for w in wo if w['_msdyn_parentworkorder_value']}
done = [w for w in wo if w['msdyn_systemstatus'] in (690970003, 690970004)]
ftf = sum(1 for w in done if w['msdyn_workorderid'] not in parents)
A(f"| First Time Fix % (completed with no child work order) | {(ftf / len(done) * 100 if done else 0):.1f}% ({ftf} of {len(done)}) |")
A(f"| Work orders with: territory / priority / time to promised | {sum(1 for w in wo if w['_msdyn_serviceterritory_value'])} / {sum(1 for w in wo if w['_msdyn_priority_value'])} / {sum(1 for w in wo if w['msdyn_timetopromised'])} |")
A(f"| Work orders with SLA KPI (arrival / resolution) | {sum(1 for w in wo if w['_msdyn_workorderarrivaltimekpiid_value'])} / {sum(1 for w in wo if w['_msdyn_workorderresolutionkpiid_value'])} |")
A('')

# ---- 3 resourcing / bookings ------------------------------------------------------------------
res = rows('bookableresource', 'bookableresourceid,name,resourcetype,msdyn_displayonscheduleboard,_msdyn_organizationalunit_value')
eng = [r for r in res if r['msdyn_displayonscheduleboard'] and r['resourcetype'] in (2, 3)]
bk = rows('bookableresourcebooking', 'bookableresourcebookingid,starttime,endtime,duration,_resource_value,_msdyn_workorder_value')
ts = rows('msdyn_bookingtimestamp', 'msdyn_bookingtimestampid,_msdyn_booking_value,msdyn_systemstatus,msdyn_timestamptime')
by_b = collections.defaultdict(list)
for t in ts:
    by_b[t['_msdyn_booking_value']].append(t)
seg = collections.Counter()
for b, lst in by_b.items():
    lst.sort(key=lambda x: x['msdyn_timestamptime'])
    for a, c in zip(lst, lst[1:]):
        from datetime import datetime
        f = lambda s: datetime.fromisoformat(s.replace('Z', '+00:00'))
        seg[a['msdyn_systemstatus']] += (f(c['msdyn_timestamptime']) - f(a['msdyn_timestamptime'])).total_seconds() / 60
A('## Page 4: resourcing')
A('')
A('| Measure | Expected |')
A('| --- | ---: |')
A(f"| Bookable resources / engineers (on schedule board, type contact or user) | {len(res)} / {len(eng)} |")
A(f"| Bookings | {len(bk)} |")
A(f"| Booked Hours (sum of duration) | {sum(b['duration'] or 0 for b in bk) / 60:,.1f} |")
A(f"| Bookings that have timestamps | {len(by_b)} |")
A(f"| Work Order Hours (In Progress segments) | {seg[690970003] / 60:,.1f} |")
A(f"| Travel Hours (Traveling segments) | {seg[690970001] / 60:,.1f} |")
A(f"| Break Hours (On Break segments) | {seg[690970002] / 60:,.1f} |")
A(f"| Bookings with an In Progress segment | {sum(1 for b, l in by_b.items() if any(t['msdyn_systemstatus'] == 690970003 for t in l))} |")
A(f"| First and last booking | {min(b['starttime'] for b in bk if b['starttime'])[:10]} to {max(b['starttime'] for b in bk if b['starttime'])[:10]} |")
sk = rows('bookableresourcecharacteristic', 'bookableresourcecharacteristicid')
A(f"| Resource skills (resource and characteristic pairs) | {len(sk)} |")
A('')

# ---- 4 profitability --------------------------------------------------------------------------
wop = rows('msdyn_workorderproduct', 'msdyn_workorderproductid,msdyn_linestatus,msdyn_totalamount,msdyn_totalcost,msdyn_estimatequantity,msdyn_estimatetotalamount,msdyn_estimatetotalcost')
wos = rows('msdyn_workorderservice', 'msdyn_workorderserviceid,msdyn_linestatus,msdyn_totalamount,msdyn_totalcost,msdyn_estimatetotalamount,msdyn_estimatetotalcost')
bj = rows('msdyn_bookingjournal', 'msdyn_bookingjournalid,msdyn_journaltype,msdyn_totalcost')
def s(lst, k, status=None):
    return sum((x[k] or 0) for x in lst if status is None or x['msdyn_linestatus'] == status)
A('## Page 3: job profitability')
A('')
A('| Measure | Expected |')
A('| --- | ---: |')
A(f"| Used product lines: count / amount / cost | {sum(1 for x in wop if x['msdyn_linestatus'] == 690970001)} / {money(s(wop, 'msdyn_totalamount', 690970001))} / {money(s(wop, 'msdyn_totalcost', 690970001))} |")
A(f"| Used service lines: count / amount / cost | {sum(1 for x in wos if x['msdyn_linestatus'] == 690970001)} / {money(s(wos, 'msdyn_totalamount', 690970001))} / {money(s(wos, 'msdyn_totalcost', 690970001))} |")
A(f"| Revenue (used product + service amounts, all dates) | {money(s(wop, 'msdyn_totalamount', 690970001) + s(wos, 'msdyn_totalamount', 690970001))} |")
jt = collections.Counter(); jc = collections.Counter()
for j in bj:
    jt[j['msdyn_journaltype']] += 1; jc[j['msdyn_journaltype']] += j['msdyn_totalcost'] or 0
jn = {690970000: 'Working Hours', 690970001: 'Break', 690970002: 'Travel', 690970003: 'Overtime', 690970004: 'Business Closure'}
A('| Booking journals by type (count: cost) | ' + ', '.join(f'{jn.get(k, k)} {jt[k]}: {money(jc[k])}' for k in sorted(jt)) + ' |')
A(f"| Labour Cost (working hours + overtime journals) | {money(jc[690970000] + jc[690970003])} |")
A(f"| Travel Cost (travel journals) | {money(jc[690970002])} |")
A(f"| Estimate lines: product / service | {sum(1 for x in wop if x['msdyn_linestatus'] == 690970000)} / {sum(1 for x in wos if x['msdyn_linestatus'] == 690970000)} |")
A('')

# ---- 5 sales ----------------------------------------------------------------------------------
op = rows('opportunity', 'opportunityid,statecode,estimatedvalue,actualvalue')
qt = rows('quote', 'quoteid,statecode,statuscode,totalamount')
A('## Page 2: sales')
A('')
A('| Measure | Expected |')
A('| --- | ---: |')
A(f"| Opportunities (open / won / lost) | {sum(1 for o in op if o['statecode'] == 0)} / {sum(1 for o in op if o['statecode'] == 1)} / {sum(1 for o in op if o['statecode'] == 2)} |")
A(f"| Open Pipeline (estimated value, open) | {money(sum(o['estimatedvalue'] or 0 for o in op if o['statecode'] == 0))} |")
A(f"| Won Value (actual value, won) | {money(sum(o['actualvalue'] or 0 for o in op if o['statecode'] == 1))} |")
A(f"| Quotes (count / total value) | {len(qt)} / {money(sum(q['totalamount'] or 0 for q in qt))} |")
A('')

# ---- 6 agreements -----------------------------------------------------------------------------
ag = rows('msdyn_agreement', 'msdyn_agreementid,msdyn_systemstatus,msdyn_enddate')
av = rows('msdyn_agreementbookingdate', 'msdyn_agreementbookingdateid,msdyn_status,msdyn_bookingdate')
ai = rows('msdyn_agreementinvoicedate', 'msdyn_agreementinvoicedateid,_msdyn_invoicesetup_value,msdyn_invoicedate')
ap = rows('msdyn_agreementinvoiceproduct', 'msdyn_agreementinvoiceproductid,_msdyn_agreementinvoicesetup_value,msdyn_quantity,msdyn_unitamount')
sa = collections.Counter(a['msdyn_systemstatus'] for a in ag)
sv = collections.Counter(v['msdyn_status'] for v in av)
A('## Page 5: agreements')
A('')
A('| Measure | Expected |')
A('| --- | ---: |')
A(f"| Agreements by status | {', '.join(f'{ {690970000:'Estimate',690970001:'Active',690970002:'Expired',690970003:'Canceled'}.get(k,k)} {v}' for k, v in sorted(sa.items()))} |")
A(f"| Agreement visits by status (Active / Processed / Canceled) | {sv[690970000]} / {sv[690970001]} / {sv[690970002]} |")
A(f"| Invoice dates / invoice product lines | {len(ai)} / {len(ap)} |")
per = collections.defaultdict(float)
for p in ap:
    per[p['_msdyn_agreementinvoicesetup_value']] += (p['msdyn_quantity'] or 0) * (p['msdyn_unitamount'] or 0)
A(f"| Scheduled Invoice Value (every invoice date x its setup value) | {money(sum(per.get(i['_msdyn_invoicesetup_value'], 0) for i in ai))} |")
A('')

# ---- 7 stock ----------------------------------------------------------------------------------
sk2 = rows('msdyn_productinventory', 'msdyn_productinventoryid,_msdyn_warehouse_value,msdyn_qtyonhand,msdyn_qtyallocated,msdyn_qtyavailable,msdyn_qtyonorder')
wh = {w['msdyn_warehouseid']: w['msdyn_name'] for w in rows('msdyn_warehouse', 'msdyn_warehouseid,msdyn_name')}
A('## Page 6: stock')
A('')
A('| Measure | Expected |')
A('| --- | ---: |')
A(f"| Units On Hand / Allocated / Available / On Order | {sum(x['msdyn_qtyonhand'] or 0 for x in sk2):,.0f} / {sum(x['msdyn_qtyallocated'] or 0 for x in sk2):,.0f} / {sum(x['msdyn_qtyavailable'] or 0 for x in sk2):,.0f} / {sum(x['msdyn_qtyonorder'] or 0 for x in sk2):,.0f} |")
byw = collections.Counter()
for x in sk2:
    byw[wh.get(x['_msdyn_warehouse_value'], '(none)')] += x['msdyn_qtyonhand'] or 0
A('| On hand by warehouse | ' + ', '.join(f'{k} {v:,.0f}' for k, v in byw.most_common()) + ' |')
need = sum(x['msdyn_estimatequantity'] or 0 for x in wop if x['msdyn_linestatus'] == 690970000)
A(f"| Estimated product quantity on lines (all work orders) | {need:,.0f} |")
A('')

# ---- 8 returns --------------------------------------------------------------------------------
A('## Page 7: returns')
A('')
A(f"| RMA / RMA lines / RTV / RTV lines | {counts['RMA']} / {counts['RMA Line']} / {counts['RTV']} / {counts['RTV Line']} |")
A('')
with open(os.path.join(os.path.dirname(HERE), 'DATA_AUDIT.md'), 'w', encoding='utf-8', newline='\n') as f:
    f.write('\n'.join(L) + '\n')
print('\n'.join(L))
