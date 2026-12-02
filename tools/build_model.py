"""Generate the Field Service Reports Power BI project (PBIP, TMDL) from model_spec.py + model_measures.py.

Run:  python build_model.py
Writes: ..\\FieldServiceReports.pbip, ..\\FieldServiceReports.SemanticModel\\, ..\\FieldServiceReports.Report\\
Mechanical work is a script; nothing here connects to Dataverse or deploys anything.
"""
import json, os, re, shutil, sys, uuid
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from model_spec import TABLES, CHOICES, REL
from model_measures import MEASURES, CALC_COLUMNS
from odata import odata_name, odata_path

ROOT = os.path.dirname(HERE)
NAME = 'FieldServiceReports'
SM = os.path.join(ROOT, NAME + '.SemanticModel')
RP = os.path.join(ROOT, NAME + '.Report')  # written by build_report.py
DEF = os.path.join(SM, 'definition')
NS = uuid.UUID('7d1c3a52-6f0e-4b8e-9a0b-5d0f4c9e1a11')
T = '\t'

def tag(*parts):
    return str(uuid.uuid5(NS, '|'.join(parts)))

def q(name):
    return name if re.fullmatch(r'[A-Za-z_][A-Za-z0-9_]*', name) else "'" + name.replace("'", "''") + "'"

# ---- type maps --------------------------------------------------------------------------------
DT = dict(guid='string', lookup='string', text='string', int='int64', choice='int64', dec='double',
          money='decimal', dt='dateTime', bool='boolean', date='dateTime')
MT = dict(guid='type text', lookup='type text', text='type text', int='Int64.Type', choice='Int64.Type',
          dec='type number', money='Currency.Type', dt='type datetime', bool='type logical', date='type date')
FMT = dict(money='"£"#,0.00', dt='dd/MM/yyyy HH:mm', date='dd/MM/yyyy')

# ---- columns added in Power Query -------------------------------------------------------------
# table -> [(new column, source column, type)] date keys for the inactive Date relationships
DATE_KEYS = {
 'Work Order': [('Created Date', 'Created On'), ('Completed Date', 'Completed On'), ('Promised Date', 'Time To Promised')],
 'Booking': [('Start Date', 'Start')],
 'Time Off': [('Start Date', 'Start')],
 'Agreement Visit': [('Visit Date Key', 'Visit Date')],
 'Agreement Invoice Date': [('Invoice Date Key', 'Invoice Date')],
 'Opportunity': [('Created Date', 'Created On')],
 'Quote': [('Created Date', 'Created On')],
 'RMA': [('Created Date', 'Created On')],
 'RTV': [('Created Date', 'Created On')],
}
# other extra columns: (name, type, hidden)
EXTRA = {
 'Work Order': [('Arrival KPI Status', 'choice', False), ('Arrival KPI Failure Time', 'dt', False),
                ('Resolution KPI Status', 'choice', False), ('Resolution KPI Failure Time', 'dt', False),
                ('Has Follow Up', 'bool', False), ('Organisational Unit Id', 'lookup', True)],
 'Agreement Invoice Date': [('Invoice Value', 'money', False)],
 'RMA': [('Date Received', 'dt', False)],
 'Booking Timestamp': [('Next Timestamp', 'dt', True), ('Segment Minutes', 'dec', False)],
}

def hidden_col(typ, name):
    return typ in ('guid', 'lookup', 'choice') or name.endswith(' Id') or name.endswith('Date Key')

# ---- M (Power Query) --------------------------------------------------------------------------
def feed(src, cols):
    """OData.Feed over the Dataverse web API, asking for only the listed columns."""
    return f'OData.Feed(ApiBase & "{odata_path(src, cols)}", null, [Implementation = "2.0"])'

def src_tbl(src, cols):
    """A merge source as an M expression: only the listed columns, logical names, typed. cols = [(logical, type)]"""
    sel = ', '.join(f'"{odata_name(c, t)}"' for c, t in cols)
    ren = ', '.join(f'{{"{odata_name(c, t)}", "{c}"}}' for c, t in cols if odata_name(c, t) != c)
    inner = f'Table.SelectColumns({feed(src, [(c, t) for c, t in cols])}, {{{sel}}})'
    if ren:
        inner = f'Table.RenameColumns({inner}, {{{ren}}})'
    return f'Table.TransformColumnTypes({inner}, {{' + ', '.join(f'{{"{c}", {MT[t]}}}' for c, t in cols) + '})'

def m_for(t):
    name, src, cols = t['name'], t['src'], t['cols']
    S = []   # (step name, expression)
    S.append(('Raw', feed(src, cols)))
    S.append(('Selected', 'Table.SelectColumns(Raw, {' + ', '.join(f'"{odata_name(c[0], c[2])}"' for c in cols) + '})'))
    ren = [(odata_name(c[0], c[2]), c[1]) for c in cols if odata_name(c[0], c[2]) != c[1]]
    last = 'Selected'
    if ren:
        S.append(('Renamed', 'Table.RenameColumns(Selected, {' + ', '.join(f'{{"{a}", "{b}"}}' for a, b in ren) + '})'))
        last = 'Renamed'
    S.append(('Typed', f'Table.TransformColumnTypes({last}, {{' + ', '.join(f'{{"{c[1]}", {MT[c[2]]}}}' for c in cols) + '})'))
    last = 'Typed'

    def step(n, e):
        nonlocal last
        S.append((n, e)); last = n

    if name == 'Work Order':
        for kind, kid in (('Arrival', 'Arrival KPI Id'), ('Resolution', 'Resolution KPI Id')):
            step(f'{kind}Sla', f'Table.RenameColumns({src_tbl("slakpiinstance", [("slakpiinstanceid", "guid"), ("status", "choice"), ("failuretime", "dt")])}, '
                 f'{{{{"slakpiinstanceid", "{kid}"}}, {{"status", "{kind} KPI Status"}}, {{"failuretime", "{kind} KPI Failure Time"}}}})')
            step(f'{kind}Join', f'Table.NestedJoin({"Typed" if kind == "Arrival" else "ArrivalExpand"}, {{"{kid}"}}, {kind}Sla, {{"{kid}"}}, "k", JoinKind.LeftOuter)')
            step(f'{kind}Expand', f'Table.ExpandTableColumn({kind}Join, "k", {{"{kind} KPI Status", "{kind} KPI Failure Time"}})')
        step('FollowUpParents', 'Table.RenameColumns(Table.Distinct(Table.SelectRows(Table.SelectColumns(Typed, {"Parent Work Order Id"}), each [Parent Work Order Id] <> null)), {{"Parent Work Order Id", "Work Order Id"}})')
        step('FollowUpJoin', 'Table.NestedJoin(ResolutionExpand, {"Work Order Id"}, FollowUpParents, {"Work Order Id"}, "f", JoinKind.LeftOuter)')
        step('FollowUpFlag', 'Table.AddColumn(FollowUpJoin, "Has Follow Up", each Table.RowCount([f]) > 0, type logical)')
        step('FollowUpDone', 'Table.RemoveColumns(FollowUpFlag, {"f"})')
        # organisational unit = that of the resource on the work order's latest booking (done here, not in DAX:
        # a DAX column would loop with Profitability Band through the relationship that uses it)
        step('Bookings', f'Table.SelectRows({src_tbl("bookableresourcebooking", [("msdyn_workorder", "lookup"), ("resource", "lookup"), ("starttime", "dt")])}, each [msdyn_workorder] <> null and [starttime] <> null)')
        step('LatestBooking', 'Table.Group(Bookings, {"msdyn_workorder"}, {{"Last Resource Id", each Table.Max(_, "starttime")[resource], type nullable text}})')
        step('ResourceUnits', f'Table.RenameColumns({src_tbl("bookableresource", [("bookableresourceid", "guid"), ("msdyn_organizationalunit", "lookup")])}, {{{{"bookableresourceid", "Last Resource Id"}}, {{"msdyn_organizationalunit", "Organisational Unit Id"}}}})')
        step('LatestUnit', 'Table.RenameColumns(Table.ExpandTableColumn(Table.NestedJoin(LatestBooking, {"Last Resource Id"}, ResourceUnits, {"Last Resource Id"}, "u", JoinKind.LeftOuter), "u", {"Organisational Unit Id"}), {{"msdyn_workorder", "Work Order Id"}})')
        step('UnitJoin', 'Table.NestedJoin(FollowUpDone, {"Work Order Id"}, Table.SelectColumns(LatestUnit, {"Work Order Id", "Organisational Unit Id"}), {"Work Order Id"}, "o", JoinKind.LeftOuter)')
        step('UnitExpand', 'Table.ExpandTableColumn(UnitJoin, "o", {"Organisational Unit Id"})')
    elif name == 'Agreement Invoice Date':
        inv = src_tbl('msdyn_agreementinvoiceproduct', [('msdyn_agreementinvoicesetup', 'lookup'), ('msdyn_quantity', 'dec'), ('msdyn_unitamount', 'dec')])
        step('InvoiceLines', f'Table.AddColumn({inv}, "Line Value", each (if [msdyn_quantity] = null then 0 else [msdyn_quantity]) * (if [msdyn_unitamount] = null then 0 else [msdyn_unitamount]), type number)')
        step('InvoiceValue', 'Table.RenameColumns(Table.Group(InvoiceLines, {"msdyn_agreementinvoicesetup"}, {{"Invoice Value", each List.Sum([Line Value]), type nullable number}}), {{"msdyn_agreementinvoicesetup", "Invoice Setup Id"}})')
        step('InvoiceJoin', 'Table.NestedJoin(Typed, {"Invoice Setup Id"}, InvoiceValue, {"Invoice Setup Id"}, "i", JoinKind.LeftOuter)')
        step('InvoiceExpand', 'Table.ExpandTableColumn(InvoiceJoin, "i", {"Invoice Value"})')
    elif name == 'RMA':
        rc = src_tbl('msdyn_rmareceipt', [('msdyn_rma', 'lookup'), ('msdyn_datereceived', 'dt')])
        step('Receipts', f'Table.RenameColumns(Table.Group({rc}, {{"msdyn_rma"}}, {{{{"Date Received", each List.Min([msdyn_datereceived]), type nullable datetime}}}}), {{{{"msdyn_rma", "RMA Id"}}}})')
        step('ReceiptJoin', 'Table.NestedJoin(Typed, {"RMA Id"}, Receipts, {"RMA Id"}, "r", JoinKind.LeftOuter)')
        step('ReceiptExpand', 'Table.ExpandTableColumn(ReceiptJoin, "r", {"Date Received"})')
    elif name == 'Booking Timestamp':
        step('Sorted', 'Table.Buffer(Table.Sort(Typed, {{"Booking Id", Order.Ascending}, {"Timestamp", Order.Ascending}}))')
        step('Indexed', 'Table.AddIndexColumn(Sorted, "Seq", 0, 1, Int64.Type)')
        step('NextRows', 'Table.RenameColumns(Table.SelectColumns(Table.TransformColumns(Indexed, {{"Seq", each _ - 1, Int64.Type}}), {"Seq", "Booking Id", "Timestamp"}), {{"Booking Id", "Next Booking Id"}, {"Timestamp", "Next Timestamp"}})')
        step('NextJoin', 'Table.NestedJoin(Indexed, {"Seq"}, NextRows, {"Seq"}, "n", JoinKind.LeftOuter)')
        step('NextExpand', 'Table.ExpandTableColumn(NextJoin, "n", {"Next Booking Id", "Next Timestamp"})')
        step('Segments', 'Table.AddColumn(NextExpand, "Segment Minutes", each if [Next Booking Id] = [Booking Id] and [Next Timestamp] <> null and [Timestamp] <> null then Duration.TotalMinutes([Next Timestamp] - [Timestamp]) else 0, type number)')
        step('Trimmed', 'Table.RemoveColumns(Segments, {"Seq", "Next Booking Id"})')

    if name == 'Time Off':
        # the request's Duration is blank in practice, so work it out: weekdays x a 7.5 hour day (450 minutes),
        # or the elapsed minutes (capped at one day) when it starts and ends on the same day
        step('TimeOffMinutes', f'Table.AddColumn({last}, "Duration Minutes", each if [Start] = null or [End] = null then [Duration] else if Date.From([Start]) = Date.From([End]) then Number.Min(Duration.TotalMinutes([End] - [Start]), 450) else List.Count(List.Select(List.Dates(Date.From([Start]), Duration.Days(Date.From([End]) - Date.From([Start])) + 1, #duration(1, 0, 0, 0)), each Date.DayOfWeek(_, Day.Monday) < 5)) * 450, Int64.Type)')
        step('TimeOffDropOld', 'Table.RemoveColumns(TimeOffMinutes, {"Duration"})')
        step('TimeOffRename', 'Table.RenameColumns(TimeOffDropOld, {{"Duration Minutes", "Duration"}})')
    for newc, srcc in DATE_KEYS.get(name, []):
        step('Key' + newc.replace(' ', ''), f'Table.AddColumn({last}, "{newc}", each Date.From([{srcc}]), type date)')
    for (tn, cn), mp in CHOICES.items():
        if tn == name:
            rec = ', '.join(f'#"{k}" = "{v}"' for k, v in mp.items())
            step('Label' + cn.replace(' ', ''),
                 f'Table.AddColumn({last}, "{cn} Label", each if [{cn}] = null then null else Record.FieldOrDefault([{rec}], Text.From([{cn}]), "Other"), type text)')
    body = ',\n'.join(f'    {n} = {e}' for n, e in S)
    return f'let\n{body}\nin\n    {last}'

# ---- TMDL writers -----------------------------------------------------------------------------
def col_block(tbl, name, typ, hidden, extra_lines=()):
    L = [f'{T}column {q(name)}', f'{T*2}dataType: {DT[typ]}']
    if typ in FMT:
        L.append(f'{T*2}formatString: {FMT[typ]}')
    if hidden:
        L.append(f'{T*2}isHidden')
    L += [f'{T*2}lineageTag: {tag(tbl, name)}', f'{T*2}summarizeBy: none', f'{T*2}sourceColumn: {name}']
    L += list(extra_lines)
    return L

def measure_block(tbl, folder, name, expr, fmt):
    lines = [f'{T}measure {q(name)} ='] if '\n' in expr else [f'{T}measure {q(name)} = {expr}']
    if '\n' in expr:
        lines += [f'{T*3}{x}' for x in expr.split('\n')]
    lines += [f'{T*2}formatString: {fmt}', f'{T*2}displayFolder: {folder}', f'{T*2}lineageTag: {tag(tbl, "m", name)}']
    return lines

def write_table(t):
    name = t['name']
    L = [f'table {q(name)}', f'{T}lineageTag: {tag(name)}']
    if t['kind'] == 'd' and name != 'Date':
        pass
    L.append('')
    for src, disp, typ in t['cols']:
        L += col_block(name, disp, typ, hidden_col(typ, disp)) + ['']
    for newc, _ in DATE_KEYS.get(name, []):
        L += col_block(name, newc, 'date', True) + ['']
    for cname, ctype, hid in EXTRA.get(name, []):
        L += col_block(name, cname, ctype, hid or hidden_col(ctype, cname)) + ['']
    for (tn, cn), mp in CHOICES.items():
        if tn == name:
            L += col_block(name, cn + ' Label', 'text', False) + ['']
    for tn, cn, dtp, expr in CALC_COLUMNS:
        if tn == name:
            ex = expr.split('\n')
            if len(ex) == 1:
                L.append(f'{T}column {q(cn)} = {expr}')
            else:
                L.append(f'{T}column {q(cn)} =')
                L += [f'{T*3}{x}' for x in ex]
            L += [f'{T*2}dataType: {dtp}', f'{T*2}isDataTypeInferred', f'{T*2}lineageTag: {tag(name, cn)}', f'{T*2}summarizeBy: none']
            L.append('')
    m = m_for(t)
    L += [f'{T}partition {q(name)} = m', f'{T*2}mode: import', f'{T*2}source =']
    L += [f'{T*3}{x}' for x in m.split('\n')]
    L.append('')
    return '\n'.join(L)

def write_date():
    cols = [('Date', 'dateTime', 'dd/MM/yyyy', False), ('Year', 'int64', None, False), ('Quarter', 'string', None, False),
            ('Month Number', 'int64', None, True), ('Month', 'string', None, False), ('Year Month', 'string', None, False),
            ('Day Name', 'string', None, False), ('Is Weekday', 'boolean', None, False), ('Is Future', 'boolean', None, False)]
    L = ['table Date', f'{T}lineageTag: {tag("Date")}', f'{T}dataCategory: Time', '']
    for c, dt, fmt, hid in cols:
        L.append(f'{T}column {q(c)}')
        L.append(f'{T*2}dataType: {dt}')
        if fmt: L.append(f'{T*2}formatString: {fmt}')
        if c == 'Date': L.append(f'{T*2}isKey')
        if hid: L.append(f'{T*2}isHidden')
        L += [f'{T*2}lineageTag: {tag("Date", c)}', f'{T*2}summarizeBy: none', f'{T*2}isNameInferred', f'{T*2}sourceColumn: [{c}]']
        if c == 'Month': L.append(f'{T*2}sortByColumn: \'Month Number\'')
        L.append('')
    src = ('ADDCOLUMNS(CALENDAR(DATE(YEAR(TODAY()) - 3, 1, 1), DATE(YEAR(TODAY()) + 2, 12, 31)), '
           '"Year", YEAR([Date]), "Quarter", "Q" & ROUNDUP(MONTH([Date]) / 3, 0), "Month Number", MONTH([Date]), '
           '"Month", FORMAT([Date], "MMM"), "Year Month", FORMAT([Date], "yyyy-MM"), "Day Name", FORMAT([Date], "ddd"), '
           '"Is Weekday", WEEKDAY([Date], 2) <= 5, "Is Future", [Date] > TODAY())')
    L += [f'{T}partition Date = calculated', f'{T*2}mode: import', f'{T*2}source = {src}', '']
    return '\n'.join(L)

def write_measures():
    L = ['table _Measures', f'{T}lineageTag: {tag("_Measures")}', '']
    for folder, name, expr, fmt in MEASURES:
        L += measure_block('_Measures', folder, name, expr, fmt) + ['']
    L += [f'{T}column Placeholder', f'{T*2}dataType: int64', f'{T*2}isHidden', f'{T*2}lineageTag: {tag("_Measures", "Placeholder")}',
          f'{T*2}summarizeBy: none', f'{T*2}sourceColumn: Placeholder', '',
          f'{T}partition _Measures = m', f'{T*2}mode: import',
          f'{T*2}source = #table(type table [Placeholder = Int64.Type], {{}})', '']
    return '\n'.join(L)

def write_relationships():
    L = []
    for ft, fc, tt, tc, active, flow in REL:
        L += [f'relationship {tag("rel", ft, fc, tt, tc)}', f'{T}fromColumn: {q(ft)}.{q(fc)}', f'{T}toColumn: {q(tt)}.{q(tc)}']
        if not active:
            L.append(f'{T}isActive: false')
        if flow == 'both':
            L.append(f'{T}crossFilteringBehavior: bothDirections')
        L.append('')
    return '\n'.join(L)

def w(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'w', encoding='utf-8', newline='\n') as f:
        f.write(text)

def main():
    # clear generated files but keep the folders: an open Power BI Desktop session can lock a folder
    for d in (SM,):
        for dirpath, _, files in os.walk(d):
            for fn in files:
                os.remove(os.path.join(dirpath, fn))
    names = [t['name'] for t in TABLES] + ['Date', '_Measures']
    for t in TABLES:
        w(os.path.join(DEF, 'tables', t['name'] + '.tmdl'), write_table(t))
    w(os.path.join(DEF, 'tables', 'Date.tmdl'), write_date())
    w(os.path.join(DEF, 'tables', '_Measures.tmdl'), write_measures())
    w(os.path.join(DEF, 'relationships.tmdl'), write_relationships())
    w(os.path.join(DEF, 'expressions.tmdl'),
      'expression EnvironmentUrl = "https://yourorg.crm.dynamics.com" meta [IsParameterQuery = true, IsParameterQueryRequired = true, Type = "Text"]\n'
      f'{T}lineageTag: {tag("EnvironmentUrl")}\n\n'
      # the Dataverse connector wants the bare domain: accept a full URL too, strip scheme and trailing slash
      'expression EnvironmentHost = Text.BeforeDelimiter(Text.Replace(Text.Replace(Text.Trim(EnvironmentUrl), "https://", ""), "http://", "") & "/", "/")\n'
      f'{T}lineageTag: {tag("EnvironmentHost")}\n\n'
      # every query reads the Dataverse web API, so no SQL (TDS) endpoint is needed
      'expression ApiBase = "https://" & EnvironmentHost & "/api/data/v9.2/"\n'
      f'{T}lineageTag: {tag("ApiBase")}\n')
    w(os.path.join(DEF, 'database.tmdl'), 'database\n\tcompatibilityLevel: 1600\n')
    w(os.path.join(DEF, 'model.tmdl'),
      'model Model\n\tculture: en-GB\n\tdefaultPowerBIDataSourceVersion: powerBI_V3\n\tdiscourageImplicitMeasures\n\n'
      + '\n'.join(f'ref table {q(n)}' for n in names) + '\n\nref expression EnvironmentUrl\nref expression EnvironmentHost\nref expression ApiBase\n')
    w(os.path.join(SM, 'definition.pbism'), json.dumps({'version': '4.2', 'settings': {}}, indent=2))
    # the report folder is generated by build_report.py
    w(os.path.join(ROOT, NAME + '.pbip'), json.dumps({'version': '1.0', 'artifacts': [{'report': {'path': NAME + '.Report'}}],
        'settings': {'enableAutoRecovery': True}}, indent=2))
    print(f'tables {len(TABLES) + 2}  relationships {len(REL)}  measures {len(MEASURES)}  calculated columns {len(CALC_COLUMNS)}')

if __name__ == '__main__':
    main()
