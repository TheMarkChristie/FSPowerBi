"""Generate the Field Service Reports report folder (PBIR) with the Proximo 3 theme and the report pages.

Run:  python build_report.py        (the model is generated separately by build_model.py)
Schema versions are the published Microsoft PBIR schemas: report 3.3.0, page 2.1.0, visualContainer 2.13.0.
"""
import json, os, shutil, sys
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
RP = os.path.join(ROOT, 'FieldServiceReports.Report')
DEFN = os.path.join(RP, 'definition')
SCH = 'https://developer.microsoft.com/json-schemas/fabric/item/report/'
S_VC = SCH + 'definition/visualContainer/2.13.0/schema.json'
S_PAGE = SCH + 'definition/page/2.1.0/schema.json'

RED, CHAR, INK, PINK, LPINK = '#EE163B', '#2D2E35', '#3C3C3C', '#F47389', '#F8A1B1'

# ---- expression helpers -----------------------------------------------------------------------
def lit(v): return {'expr': {'Literal': {'Value': v}}}
def text(t): return lit("'" + t.replace("'", "''") + "'")
def num(n): return lit(f'{n}D')
def boolean(b): return lit('true' if b else 'false')
def solid(hexcol): return {'solid': {'color': lit("'" + hexcol + "'")}}

def col(entity, prop): return {'Column': {'Expression': {'SourceRef': {'Entity': entity}}, 'Property': prop}}
def meas(prop, entity='_Measures'): return {'Measure': {'Expression': {'SourceRef': {'Entity': entity}}, 'Property': prop}}
def proj(field, entity, prop, active=None):
    p = {'field': field, 'queryRef': f'{entity}.{prop}', 'nativeQueryRef': prop}
    if active is not None:
        p['active'] = active
    return p
def pc(entity, prop): return proj(col(entity, prop), entity, prop)
def pm(prop): return proj(meas(prop), '_Measures', prop)

def title(t):
    return {'title': [{'properties': {'show': boolean(True), 'text': text(t)}}]}

_z = [0]
def visual(name, x, y, w, h, vtype, query=None, objects=None, container=None, extra=None, filters=None):
    _z[0] += 1
    v = {'visualType': vtype}
    if query:
        v['query'] = query
    if objects:
        v['objects'] = objects
    if container:
        v['visualContainerObjects'] = container
    v['drillFilterOtherVisuals'] = True
    if extra:
        v.update(extra)
    d = {'$schema': S_VC, 'name': name, 'position': {'x': x, 'y': y, 'z': _z[0] * 100, 'height': h, 'width': w, 'tabOrder': _z[0] * 100}, 'visual': v}
    if filters:
        d['filterConfig'] = {'filters': filters}
    return name, d

def textbox(name, x, y, w, h, t, size='20pt', color=RED, bold=True):
    style = {'fontSize': size, 'color': color}
    if bold:
        style['fontWeight'] = 'bold'
    return visual(name, x, y, w, h, 'textbox', objects={'general': [{'properties': {'paragraphs': [{'textRuns': [{'value': t, 'textStyle': style}]}]}}]})

def flat(**kw):
    """container formatting: no card background and no border (used for the header band and its contents)"""
    d = {'background': [{'properties': {'show': boolean(False)}}], 'border': [{'properties': {'show': boolean(False)}}]}
    d.update(kw)
    return d

def band(name, x, y, w, h, colour=CHAR):
    n, d = visual(name, x, y, w, h, 'textbox',
        objects={'general': [{'properties': {'paragraphs': [{'textRuns': [{'value': ' '}]}]}}]},
        container={'background': [{'properties': {'show': boolean(True), 'color': solid(colour), 'transparency': num(0)}}],
                   'border': [{'properties': {'show': boolean(False)}}]})
    return n, d

def title_on_band(name, x, y, w, h, t):
    n, d = textbox(name, x, y, w, h, t, size='18pt', color='#FFFFFF')
    d['visual']['visualContainerObjects'] = flat()
    return n, d

def logo(name, x, y, w, h, item):
    return visual(name, x, y, w, h, 'image',
        objects={'general': [{'properties': {'imageUrl': {'expr': {'ResourcePackageItem': {'PackageName': 'RegisteredResources', 'PackageType': 1, 'ItemName': item}}}}}],
                 'imageScaling': [{'properties': {'imageScalingType': text('Fit')}}]},
        container=flat())

def slicer(name, x, y, w, h, entity, prop, group, header):
    return visual(name, x, y, w, h, 'slicer',
        query={'queryState': {'Values': {'projections': [proj(col(entity, prop), entity, prop, active=True)]}}},
        objects={'data': [{'properties': {'mode': text('Dropdown')}}],
                 'header': [{'properties': {'show': boolean(True), 'text': text(header)}}]},
        extra={'syncGroup': {'groupName': group, 'fieldChanges': True, 'filterChanges': True}})

def card(name, x, y, w, h, measure_name, fmt_size=24):
    return visual(name, x, y, w, h, 'card',
        query={'queryState': {'Values': {'projections': [pm(measure_name)]}}},
        objects={'labels': [{'properties': {'fontSize': num(fmt_size), 'color': solid(CHAR)}}],
                 'categoryLabels': [{'properties': {'show': boolean(True), 'fontSize': num(10)}}]})

def donut(name, x, y, w, h, t, cat, value):
    return visual(name, x, y, w, h, 'donutChart',
        query={'queryState': {'Category': {'projections': [pc(*cat)]}, 'Y': {'projections': [pm(value)]}}},
        objects={'legend': [{'properties': {'show': boolean(True), 'position': text('Right')}}]},
        container=title(t))

def line(name, x, y, w, h, t, cat, values, sort_cat=True):
    q = {'queryState': {'Category': {'projections': [proj(col(*cat), *cat, active=True)]}, 'Y': {'projections': [pm(v) for v in values]}}}
    if sort_cat:
        q['sortDefinition'] = {'sort': [{'field': col(*cat), 'direction': 'Ascending'}], 'isDefaultSort': False}
    return visual(name, x, y, w, h, 'lineChart', query=q,
        objects={'legend': [{'properties': {'show': boolean(True), 'position': text('Bottom')}}]}, container=title(t))

def bar(name, x, y, w, h, t, cat, values, vtype='clusteredBarChart'):
    return visual(name, x, y, w, h, vtype,
        query={'queryState': {'Category': {'projections': [proj(col(*cat), *cat, active=True)]}, 'Y': {'projections': [pm(v) for v in values]}}},
        objects={'labels': [{'properties': {'show': boolean(True)}}], 'legend': [{'properties': {'show': boolean(False)}}]},
        container=title(t))

def table(name, x, y, w, h, t, columns, filters=None, sort=None):
    """columns: (entity, property) for a column, or a plain string for a measure.  sort: (item, 'Ascending'|'Descending')"""
    projs = [pm(c) if isinstance(c, str) else pc(*c) for c in columns]
    q = {'queryState': {'Values': {'projections': projs}}}
    if sort:
        item, direction = sort
        q['sortDefinition'] = {'sort': [{'field': meas(item) if isinstance(item, str) else col(*item), 'direction': direction}], 'isDefaultSort': False}
    return visual(name, x, y, w, h, 'tableEx', query=q, container=title(t), filters=filters)

def in_filter(fname, entity, prop, values):
    def lit_v(v):
        return {'Literal': {'Value': ('true' if v else 'false') if isinstance(v, bool) else f'{v}L'}}
    return {'name': fname, 'field': col(entity, prop), 'type': 'Categorical',
            'filter': {'Version': 2, 'From': [{'Name': 'w', 'Entity': entity, 'Type': 0}],
                       'Where': [{'Condition': {'In': {'Expressions': [{'Column': {'Expression': {'SourceRef': {'Source': 'w'}}, 'Property': prop}}],
                                                       'Values': [[lit_v(v)] for v in values]}}}]}}

# ---- page 1: work orders ----------------------------------------------------------------------
def page_work_orders():
    V = []
    # header band: charcoal with the page title
    V.append(band('hdrBand', 0, 0, 1280, 56))
    V.append(title_on_band('hdrTitle', 16, 4, 1000, 48, 'Work orders, SLAs and schedule'))
    # slicers: tall enough for a label and a dropdown
    SY, SH = 66, 74
    V += [slicer('slBU', 16, SY, 240, SH, 'Business Unit', 'Business Unit', 'BusinessUnit', 'Business unit'),
          slicer('slOU', 268, SY, 240, SH, 'Organisational Unit', 'Organisational Unit', 'OrgUnit', 'Organisational unit'),
          slicer('slTerr', 520, SY, 240, SH, 'Territory', 'Territory', 'Territory', 'Territory'),
          slicer('slYear', 772, SY, 220, SH, 'Date', 'Year', 'DateYear', 'Year'),
          slicer('slMonth', 1004, SY, 260, SH, 'Date', 'Year Month', 'DateYearMonth', 'Month')]
    # KPI row 1: six cards
    kpis = ['Open Work Orders', 'Unscheduled Work Orders', 'SLA Resolution Met %', 'SLA Resolution Breached',
            'Avg Hours To First Arrival', 'First Time Fix %']
    for i, k in enumerate(kpis):
        V.append(card(f'kpi{i + 1}', 16 + i * 210, 150, 198, 84, k))
    # KPI row 2: time against allocation and the per-engineer day
    kpis2 = ['Time v Allocation %', 'Avg Travel Per Engineer Per Day', 'Avg Work Per Engineer Per Day', 'Avg Non-Working Per Engineer Per Day']
    for i, k in enumerate(kpis2):
        V.append(card(f'kpiB{i + 1}', 16 + i * 316, 244, 300, 84, k))
    # charts row 1
    V.append(donut('chStatus', 16, 338, 408, 200, 'Work orders by status', ('Work Order', 'System Status Label'), 'Work Orders'))
    V.append(line('chMonthly', 436, 338, 408, 200, 'Created and completed by month', ('Date', 'Year Month'), ['Work Orders', 'Completed Work Orders']))
    V.append(bar('chType', 856, 338, 408, 200, 'Work orders by type', ('Work Order Type', 'Work Order Type'), ['Work Orders']))
    # charts row 2
    V.append(line('chSla', 16, 548, 618, 200, 'SLA resolution met by month', ('Date', 'Year Month'), ['SLA Resolution Met %', 'SLA Arrival Met %']))
    V.append(bar('chAlloc', 646, 548, 618, 200, 'Time over or under allocation, by work order type', ('Work Order Type', 'Work Order Type'), ['Time v Allocation %']))
    # list
    V.append(table('tblAttention', 16, 758, 1248, 190, 'Work orders needing attention (unscheduled, scheduled or in progress)',
        [('Work Order', 'Work Order'), ('Account', 'Account'), ('Work Order Type', 'Work Order Type'), ('Territory', 'Territory'),
         ('Priority', 'Priority'), ('Work Order', 'System Status Label'), ('Work Order', 'Time To Promised'),
         ('Work Order', 'Resolution KPI Status Label')],
        filters=[in_filter('openOnly', 'Work Order', 'System Status', [690970000, 690970001, 690970002])]))
    return 'WorkOrders', 'Work orders', 964, V


# ---- shared layout ------------------------------------------------------------------------------
PAGE_H = 964
SLICERS = {  # key: (entity, property, sync group, header)
    'bu': ('Business Unit', 'Business Unit', 'BusinessUnit', 'Business unit'),
    'ou': ('Organisational Unit', 'Organisational Unit', 'OrgUnit', 'Organisational unit'),
    'terr': ('Territory', 'Territory', 'Territory', 'Territory'),
    'acc': ('Account', 'Account', 'Account', 'Customer'),
    'wh': ('Warehouse', 'Warehouse', 'Warehouse', 'Warehouse'),
    'prod': ('Product', 'Product', 'Product', 'Product'),
    'year': ('Date', 'Year', 'DateYear', 'Year'),
    'month': ('Date', 'Year Month', 'DateYearMonth', 'Month')}

def head(title_text, keys=('bu', 'ou', 'terr', 'year', 'month')):
    """charcoal band with the page title, then the slicers that actually filter this page's data"""
    V = [band('hdrBand', 0, 0, 1280, 56), title_on_band('hdrTitle', 16, 4, 1000, 48, title_text)]
    SY, SH, gap = 66, 74, 12
    w = round((1248 - gap * (len(keys) - 1)) / len(keys))
    for i, k in enumerate(keys):
        ent, prop, grp, hdr = SLICERS[k]
        V.append(slicer('sl_' + k, 16 + i * (w + gap), SY, w, SH, ent, prop, grp, hdr))
    return V

def kpis_row(names, y, n=None, h=84):
    """a row of n equal cards across the page"""
    n = n or len(names)
    gap = 12
    w = (1248 - gap * (n - 1)) / n
    return [card(f'k{y}_{i}', round(16 + i * (w + gap)), y, round(w), h, m) for i, m in enumerate(names)]

def stacked(name, x, y, w, h, t, cat, values):
    return bar(name, x, y, w, h, t, cat, values, vtype='stackedColumnChart')

def column(name, x, y, w, h, t, cat, values):
    return bar(name, x, y, w, h, t, cat, values, vtype='clusteredColumnChart')

R1, R2, C1, C2, TB = 150, 244, 338, 548, 758
THIRD = [(16, 408), (436, 408), (856, 408)]
HALF = [(16, 618), (646, 618)]

def page_sales():
    V = head('Sales and revenue from field work', ('bu', 'acc', 'year', 'month'))
    V += kpis_row(['Open Opportunities', 'Open Pipeline', 'Won Value', 'Opportunity Win Rate', 'Quotes', 'Quoted Value'], R1)
    V += kpis_row(['Quote Win Rate', 'Revenue', 'Avg Work Order Value', 'Completed Work Orders'], R2, n=4)
    V.append(bar('chStage', THIRD[0][0], C1, THIRD[0][1], 200, 'Open pipeline by sales stage', ('Opportunity', 'Sales Stage'), ['Open Pipeline']))
    V.append(line('chQuotes', THIRD[1][0], C1, THIRD[1][1], 200, 'Quoted value by month', ('Date', 'Year Month'), ['Quoted Value']))
    V.append(donut('chOppState', THIRD[2][0], C1, THIRD[2][1], 200, 'Opportunities by state', ('Opportunity', 'State Label'), 'Opportunities'))
    V.append(bar('chCust', HALF[0][0], C2, HALF[0][1], 200, 'Work order revenue by customer', ('Account', 'Account'), ['Revenue']))
    V.append(line('chRev', HALF[1][0], C2, HALF[1][1], 200, 'Work order revenue by month', ('Date', 'Year Month'), ['Revenue']))
    V.append(table('tblOpps', 16, TB, 1248, 190, 'Open opportunities',
        [('Opportunity', 'Opportunity'), ('Account', 'Account'), ('Opportunity', 'Estimated Value'), ('Opportunity', 'Estimated Close Date'),
         ('Opportunity', 'Status Reason Label'), ('Opportunity', 'Sales Stage')],
        filters=[in_filter('openOpps', 'Opportunity', 'State', [0])], sort=(('Opportunity', 'Estimated Value'), 'Descending')))
    return 'Sales', 'Sales', PAGE_H, V

def page_profit():
    V = head('Job profitability')
    V += kpis_row(['Revenue', 'Total Cost', 'Gross Profit', 'Gross Margin %', 'Avg Job Profitability %', 'Loss Making Jobs %'], R1)
    V += kpis_row(['Jobs On Target %', 'Revenue Per Engineer Hour', 'Labour Cost', 'Parts Cost'], R2, n=4)
    V.append(donut('chBand', THIRD[0][0], C1, THIRD[0][1], 200, 'Jobs by profitability band', ('Work Order', 'Profitability Band'), 'Jobs With Revenue'))
    V.append(stacked('chPL', THIRD[1][0], C1, THIRD[1][1], 200, 'Revenue, cost and profit by month', ('Date', 'Year Month'), ['Labour Cost', 'Travel Cost', 'Parts Cost', 'Gross Profit']))
    V.append(bar('chMType', THIRD[2][0], C1, THIRD[2][1], 200, 'Gross margin by work order type', ('Work Order Type', 'Work Order Type'), ['Gross Margin %']))
    V.append(bar('chMTerr', HALF[0][0], C2, HALF[0][1], 200, 'Gross margin by territory', ('Territory', 'Territory'), ['Gross Margin %']))
    V.append(bar('chMEst', HALF[1][0], C2, HALF[1][1], 200, 'Margin against estimate (percentage points), by work order type', ('Work Order Type', 'Work Order Type'), ['Margin v Estimate (pts)']))
    V.append(table('tblJobs', 16, TB, 1248, 190, 'Job profitability by work order (highest revenue first)',
        [('Work Order', 'Work Order'), ('Account', 'Account'), ('Work Order Type', 'Work Order Type'), 'Revenue', 'Labour Cost', 'Travel Cost',
         'Parts Cost', 'Gross Profit', 'Job Profitability %'], sort=('Revenue', 'Descending')))
    return 'Profitability', 'Job profitability', PAGE_H, V

def page_resourcing():
    V = head('Resourcing, utilisation and skills')
    V += kpis_row(['Engineers', 'Bookings', 'Booked Hours', 'Work Order Hours', 'Travel Hours', 'Utilisation %'], R1)
    V += kpis_row(['Avg Utilisation Per Engineer', 'Travel Share %', 'Time Off Hours', 'Available Hours'], R2, n=4)
    V.append(bar('chUtil', THIRD[0][0], C1, THIRD[0][1], 200, 'Utilisation by engineer', ('Resource', 'Resource'), ['Utilisation %']))
    V.append(stacked('chHours', THIRD[1][0], C1, THIRD[1][1], 200, 'Hours by month', ('Date', 'Year Month'), ['Work Order Hours', 'Travel Hours', 'Break Hours']))
    V.append(bar('chCap', THIRD[2][0], C1, THIRD[2][1], 200, 'Engineers by territory', ('Territory', 'Territory'), ['Engineers']))
    V.append(bar('chSkill', HALF[0][0], C2, HALF[0][1], 200, 'Resources holding each skill', ('Characteristic', 'Characteristic'), ['Resources With Skill']))
    V.append(bar('chProf', HALF[1][0], C2, HALF[1][1], 200, 'Average proficiency by skill', ('Characteristic', 'Characteristic'), ['Avg Proficiency']))
    V.append(table('tblRes', 16, TB, 1248, 190, 'Engineers',
        [('Resource', 'Resource'), ('Organisational Unit', 'Organisational Unit'), ('Resource', 'Hourly Rate'), 'Bookings', 'Booked Hours',
         'Work Order Hours', 'Travel Hours', 'Utilisation %'],
        filters=[in_filter('engOnly', 'Resource', 'Is Engineer', [True])], sort=('Booked Hours', 'Descending')))
    return 'Resourcing', 'Resourcing and skills', PAGE_H, V

def page_agreements():
    V = head('Agreements and planned maintenance', ('bu', 'terr', 'acc', 'year', 'month'))
    V += kpis_row(['Agreements', 'Active Agreements', 'Expiring In 90 Days', 'Annual Contract Value', 'Visits On Time %', 'Visits Next 30 Days'], R1)
    V += kpis_row(['Cancelled %', 'Scheduled Invoice Value', 'Visits Due To Date', 'Visits Processed'], R2, n=4)
    V.append(donut('chAgStatus', THIRD[0][0], C1, THIRD[0][1], 200, 'Agreements by status', ('Agreement', 'System Status Label'), 'Agreements'))
    V.append(line('chVisits', THIRD[1][0], C1, THIRD[1][1], 200, 'Visits due and processed by month', ('Date', 'Year Month'), ['Visits Due To Date', 'Visits Processed']))
    V.append(bar('chAgTerr', THIRD[2][0], C1, THIRD[2][1], 200, 'Agreements by territory', ('Territory', 'Territory'), ['Agreements']))
    V.append(line('chInv', HALF[0][0], C2, HALF[0][1], 200, 'Scheduled invoice value by month', ('Date', 'Year Month'), ['Scheduled Invoice Value']))
    V.append(bar('chAgAcc', HALF[1][0], C2, HALF[1][1], 200, 'Agreements by customer', ('Account', 'Account'), ['Agreements']))
    V.append(table('tblAgr', 16, TB, 1248, 190, 'Agreements (soonest expiry first)',
        [('Agreement', 'Agreement'), ('Account', 'Account'), ('Territory', 'Territory'), ('Agreement', 'System Status Label'),
         ('Agreement', 'Start Date'), ('Agreement', 'End Date')], sort=(('Agreement', 'End Date'), 'Ascending')))
    return 'Agreements', 'Agreements', PAGE_H, V

def page_stock():
    V = head('Stock by warehouse and what future work orders need', ('wh', 'prod', 'year', 'month'))
    V += kpis_row(['Units On Hand', 'Units Available', 'Units On Order', 'Stock Value', 'Units Needed', 'Work Orders Needing Parts'], R1)
    V += kpis_row(['Stock Cover', 'Units Allocated', 'Units Pending Delivery'], R2, n=3)
    V.append(bar('chHold', THIRD[0][0], C1, THIRD[0][1], 200, 'What we hold: units on hand by warehouse', ('Warehouse', 'Warehouse'), ['Units On Hand']))
    V.append(line('chNeed', THIRD[1][0], C1, THIRD[1][1], 200, 'What work orders need: units by month due', ('Date', 'Year Month'), ['Units Needed']))
    V.append(bar('chNeedP', THIRD[2][0], C1, THIRD[2][1], 200, 'Units needed by product', ('Product', 'Product'), ['Units Needed']))
    V.append(table('tblStockP', 16, C2, 618, 200, 'By product: held against needed',
        [('Product', 'Product'), 'Units On Hand', 'Units Available', 'Units On Order', 'Units Needed', 'Stock Cover'], sort=('Units Needed', 'Descending')))
    V.append(table('tblStockW', 646, C2, 618, 200, 'By warehouse',
        [('Warehouse', 'Warehouse'), 'Units On Hand', 'Units Allocated', 'Units Available', 'Units On Order', 'Units Needed'], sort=('Units Needed', 'Descending')))
    V.append(table('tblNeed', 16, TB, 1248, 190, 'Future work orders using parts',
        [('Work Order', 'Work Order'), ('Account', 'Account'), ('Work Order', 'System Status Label'), ('Work Order', 'Time To Promised'),
         ('Product', 'Product'), ('Warehouse', 'Warehouse'), ('Work Order Product', 'Estimate Quantity')],
        filters=[in_filter('futureOnly', 'Work Order', 'System Status', [690970000, 690970001, 690970002]),
                 in_filter('estLines', 'Work Order Product', 'Line Status', [690970000])]))
    return 'Stock', 'Stock and demand', PAGE_H, V

def page_returns():
    V = head('Returns: RMA from customers and RTV to vendors')
    V += kpis_row(['Open RMAs', 'Open RMA Value', 'Open RTVs', 'Open RTV Value', 'Avg Days RMA To Receipt', 'RTVs Shipped Over 14 Days'], R1)
    V += kpis_row(['RMAs', 'RTVs', 'RMA Units To Return', 'RTV Units'], R2, n=4)
    V.append(donut('chRma', THIRD[0][0], C1, THIRD[0][1], 200, 'RMAs by status', ('RMA', 'System Status Label'), 'RMAs'))
    V.append(donut('chRtv', THIRD[1][0], C1, THIRD[1][1], 200, 'RTVs by status', ('RTV', 'System Status Label'), 'RTVs'))
    V.append(bar('chRetP', THIRD[2][0], C1, THIRD[2][1], 200, 'Units to return by product (RMA)', ('Product', 'Product'), ['RMA Units To Return']))
    V.append(line('chRetM', HALF[0][0], C2, HALF[0][1], 200, 'RMAs and RTVs by month', ('Date', 'Year Month'), ['RMAs', 'RTVs']))
    V.append(bar('chRetW', HALF[1][0], C2, HALF[1][1], 200, 'Units returned to vendor by warehouse (RTV)', ('Warehouse', 'Warehouse'), ['RTV Units']))
    V.append(table('tblRma', 16, TB, 618, 190, 'RMAs',
        [('RMA', 'RMA'), ('Account', 'Account'), ('RMA', 'System Status Label'), ('RMA', 'Total Amount'), ('RMA', 'Date Requested')]))
    V.append(table('tblRtv', 646, TB, 618, 190, 'RTVs',
        [('RTV', 'RTV'), ('Vendor', 'Vendor'), ('RTV', 'System Status Label'), ('RTV', 'Total Amount'), ('RTV', 'Return Date')]))
    return 'Returns', 'RMA and RTV', PAGE_H, V

PAGES = [page_work_orders, page_sales, page_profit, page_resourcing, page_agreements, page_stock, page_returns]

# ---- theme --------------------------------------------------------------------------------------
THEME = {
 'name': 'Proximo 3',
 'dataColors': [CHAR, RED, PINK, LPINK, '#727272', '#D2D2D2', '#505050', '#F1F3F2'],
 'background': '#FFFFFF', 'foreground': INK, 'tableAccent': RED,
 'good': CHAR, 'neutral': PINK, 'bad': RED, 'maximum': RED, 'center': LPINK, 'minimum': '#F1F3F2',
 'textClasses': {
   'callout': {'fontSize': 26, 'fontFace': 'Montserrat', 'color': CHAR},
   'title': {'fontSize': 11, 'fontFace': 'Montserrat', 'color': '#505050'},
   'header': {'fontSize': 11, 'fontFace': 'Montserrat', 'color': CHAR},
   'label': {'fontSize': 10, 'fontFace': 'Montserrat', 'color': INK}},
 'visualStyles': {
   'page': {'*': {'background': [{'color': {'solid': {'color': '#F1F3F2'}}, 'transparency': 0}]}},
   '*': {'*': {
       'background': [{'show': True, 'color': {'solid': {'color': '#FFFFFF'}}, 'transparency': 0}],
       'border': [{'show': True, 'color': {'solid': {'color': '#E6E6E6'}}, 'radius': 8}],
       'title': [{'show': True, 'fontColor': {'solid': {'color': '#505050'}}, 'fontFamily': 'Montserrat', 'fontSize': 11, 'bold': True}]}}}
}


def check_refs(all_visuals):
    """every Column and Measure a visual or filter refers to must exist in the model (spec, derived columns, measures)"""
    sys.path.insert(0, HERE)
    from model_spec import TABLES, CHOICES
    from model_measures import MEASURES, CALC_COLUMNS
    import build_model as B
    cols = {t['name']: {c[1] for c in t['cols']} for t in TABLES}
    for tn, lst in B.DATE_KEYS.items(): cols[tn] |= {n for n, _ in lst}
    for tn, lst in B.EXTRA.items(): cols[tn] |= {n for n, _, _ in lst}
    for (tn, cn) in CHOICES: cols[tn].add(cn + ' Label')
    for tn, cn, *_ in CALC_COLUMNS: cols[tn].add(cn)
    cols['Date'] = {'Date', 'Year', 'Quarter', 'Month Number', 'Month', 'Year Month', 'Day Name', 'Is Weekday', 'Is Future'}
    measures = {m[1] for m in MEASURES}
    bad = []
    def walk(o, where):
        if isinstance(o, dict):
            for k in ('Column', 'Measure'):
                if k in o and isinstance(o[k], dict) and 'Property' in o[k]:
                    ent = o[k]['Expression']['SourceRef'].get('Entity')
                    if ent:
                        ok = (o[k]['Property'] in measures) if k == 'Measure' else (ent in cols and o[k]['Property'] in cols[ent])
                        if not ok:
                            bad.append(f"{where}: {k} {ent}[{o[k]['Property']}]")
            for v in o.values():
                walk(v, where)
        elif isinstance(o, list):
            for v in o:
                walk(v, where)
    for pname, vname, doc in all_visuals:
        walk(doc, f'{pname}/{vname}')
    return bad

def w(path, obj):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'w', encoding='utf-8', newline='\n') as f:
        json.dump(obj, f, indent=2, ensure_ascii=False)

def main():
    if os.path.isdir(RP):
        for dirpath, _, files in os.walk(RP):
            for fn in files:
                os.remove(os.path.join(dirpath, fn))
    w(os.path.join(RP, 'definition.pbir'), {'$schema': SCH + 'definitionProperties/2.0.0/schema.json', 'version': '4.0',
                                            'datasetReference': {'byPath': {'path': '../FieldServiceReports.SemanticModel'}}})
    w(os.path.join(DEFN, 'version.json'), {'$schema': SCH + 'definition/versionMetadata/1.0.0/schema.json', 'version': '2.0.0'})
    w(os.path.join(DEFN, 'report.json'), {
        '$schema': SCH + 'definition/report/3.3.0/schema.json',
        'themeCollection': {
            'baseTheme': {'name': 'CY24SU10', 'type': 'SharedResources', 'reportVersionAtImport': {'visual': '1.8.50', 'report': '2.0.50', 'page': '1.3.50'}},
            'customTheme': {'name': 'Proximo3Theme.json', 'type': 'RegisteredResources', 'reportVersionAtImport': {'visual': '2.13.0', 'report': '3.3.0', 'page': '2.1.0'}}},
        'objects': {'outspacePane': [{'properties': {'visible': boolean(False)}}]},
        'resourcePackages': [{'name': 'RegisteredResources', 'type': 'RegisteredResources',
                              'items': [{'name': 'Proximo3Theme.json', 'path': 'Proximo3Theme.json', 'type': 'CustomTheme'}]}]})
    w(os.path.join(RP, 'StaticResources', 'RegisteredResources', 'Proximo3Theme.json'), THEME)
    names = []
    seen = []
    for build in PAGES:
        pname, display, height, visuals = build()
        names.append(pname)
        w(os.path.join(DEFN, 'pages', pname, 'page.json'),
          {'$schema': S_PAGE, 'name': pname, 'displayName': display, 'displayOption': 'FitToPage', 'height': height, 'width': 1280})
        for vname, vdoc in visuals:
            seen.append((pname, vname, vdoc))
            w(os.path.join(DEFN, 'pages', pname, 'visuals', vname, 'visual.json'), vdoc)
    problems = check_refs(seen)
    if problems:
        print('UNKNOWN REFERENCES:'); [print('  ' + x) for x in problems]; sys.exit(1)
    # drop folders left empty by earlier builds (a visual folder without visual.json is invalid)
    for dirpath, dirs, files in os.walk(RP, topdown=False):
        if not dirs and not files:
            try:
                os.rmdir(dirpath)
            except OSError:
                pass
    w(os.path.join(DEFN, 'pages', 'pages.json'),
      {'$schema': SCH + 'definition/pagesMetadata/1.1.0/schema.json', 'pageOrder': names, 'activePageName': names[0]})
    print('pages', len(names), 'visuals', sum(len(b()[3]) for b in PAGES))

if __name__ == '__main__':
    main()
