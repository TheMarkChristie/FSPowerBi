"""Generate ..\\README.md.  Run: python build_docs.py
User-facing only: what it is, the pages, requirements, quick start, known limits, licence.
Screenshots listed in ..\\docs\\images (PNG, named 01-..., 02-...) are added automatically."""
import glob, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
from model_spec import TABLES, MERGE_SOURCES

PAGES = [
    ('Work orders', 'Open, unscheduled and completed work orders, SLA performance, time over or under allocation, and the average engineer day: work, travel and time that is neither.'),
    ('Sales', 'Pipeline, quotes and win rates, plus the revenue field work brings in by customer and by month.'),
    ('Job profitability', 'Revenue, cost and margin per job, by work order type and territory, against the margin on the estimate.'),
    ('Resourcing and skills', 'Utilisation, booked hours, travel share, time off and skills coverage by engineer.'),
    ('Agreements', 'Active agreements, expiries, planned visits against visits generated, and scheduled invoice value.'),
    ('Stock and demand', 'What each warehouse holds, and what future work orders will need.'),
    ('RMA and RTV', 'Returns from customers and to vendors: open value, status and units by product.'),
]

L = []
A = L.append
A('# Field Service Reports for Power BI')
A('')
A('A free Power BI report for Microsoft Dynamics 365 Field Service, built only on the standard (out-of-the-box) tables and columns. It is a starting point for anyone who is asked for Field Service reporting and finds there is nothing to start from.')
A('')

shots = sorted(glob.glob(os.path.join(ROOT, 'docs', 'images', '*.png')))
if shots:
    A('## Screenshots')
    A('')
    for s in shots:
        stem = os.path.splitext(os.path.basename(s))[0]
        label = stem.split('-', 1)[-1].replace('-', ' ').capitalize()
        A(f'![{label}](docs/images/{os.path.basename(s)})')
        A('')

A('## What you get')
A('')
A('- **Seven report pages** in one consistent layout.')
A('- **Slicers that fit each page:** business unit, organisational unit, territory, customer, warehouse, product, year and month.')
A('- **Standard tables only.** Your own customisations will not get in the way, and nothing here needs a custom column.')
A('- **Time from the booking timestamps.** Actual work, travel and break time come from the status timestamps, so time over or under allocation is measured, not estimated.')
A('')
A('## The pages')
A('')
A('| Page | What it shows |')
A('| --- | --- |')
for name, what in PAGES:
    A(f'| {name} | {what} |')
A('')
A('## Requirements')
A('')
A('- Power BI Desktop, with **Power BI Project (.pbip)** save enabled in Options, Preview features.')
A('- A Dynamics 365 Field Service environment, and a user who can read the Field Service tables in it.')
A('- The environment address, for example `yourorg.crm.dynamics.com`.')
A('')
A('## Quick start')
A('')
A('1. Open `FieldServiceReports.pbip` in Power BI Desktop.')
A('2. In **Transform data**, **Edit parameters**, set `EnvironmentUrl` to your environment. A full `https://` address also works.')
A('3. Refresh and sign in with an organisational account.')
A('')
A('The first refresh reads every table, so allow a few minutes on a large environment. It reads through the Dataverse web API, so the SQL (TDS) endpoint does not need to be switched on.')
A('')
A('## Status')
A('')
A('Early version. It has been tested against a Field Service demonstration environment. Some pages need real data to prove them, so expect rough edges and please open an issue when you find one.')
A('')
A('Things to know:')
A('')
A('- **Labour cost needs pay types.** Field Service costs booking journals from Resource Pay Types. If none are set up, journals cost nothing and job profitability will show no labour cost.')
A('- **SLA figures need SLA KPI instances.** If your work orders do not use SLAs, those cards stay blank.')
A('- **Available hours assume a flat 7.5 hour weekday,** less approved time off. They do not read each engineer\'s work hour calendar.')
A('- **Opportunities and quotes** follow the business unit and customer slicers, not territory, because they carry no territory.')
A('- **Time over or under allocation** only counts bookings that have work timestamps, so engineers who never change booking status are left out.')
A('- **Money is in the base currency.**')
A('')
A('## Tables read')
A('')
srcs = sorted({t['src'] for t in TABLES} | {s for s, _ in MERGE_SOURCES})
A('The report reads these Dataverse tables and nothing else: ' + ', '.join(f'`{s}`' for s in srcs) + '.')
A('')
A('## Licence and notice')
A('')
A('MIT. Dynamics 365 and Power BI are Microsoft products. This project is independent and is not affiliated with or endorsed by Microsoft.')

with open(os.path.join(ROOT, 'README.md'), 'w', encoding='utf-8', newline='\n') as f:
    f.write('\n'.join(L) + '\n')
print('README.md written;', len(shots), 'screenshots')
