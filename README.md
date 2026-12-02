# Field Service Reports for Power BI

A free Power BI report for Microsoft Dynamics 365 Field Service, built only on the standard (out-of-the-box) tables and columns. It is a starting point for anyone who is asked for Field Service reporting and finds there is nothing to start from.

## Screenshots

![Work orders](docs/images/01-work-orders.png)

## What you get

- **Seven report pages** in one consistent layout.
- **Slicers that fit each page:** business unit, organisational unit, territory, customer, warehouse, product, year and month.
- **Standard tables only.** Your own customisations will not get in the way, and nothing here needs a custom column.
- **Time from the booking timestamps.** Actual work, travel and break time come from the status timestamps, so time over or under allocation is measured, not estimated.

## The pages

| Page | What it shows |
| --- | --- |
| Work orders | Open, unscheduled and completed work orders, SLA performance, time over or under allocation, and the average engineer day: work, travel and time that is neither. |
| Sales | Pipeline, quotes and win rates, plus the revenue field work brings in by customer and by month. |
| Job profitability | Revenue, cost and margin per job, by work order type and territory, against the margin on the estimate. |
| Resourcing and skills | Utilisation, booked hours, travel share, time off and skills coverage by engineer. |
| Agreements | Active agreements, expiries, planned visits against visits generated, and scheduled invoice value. |
| Stock and demand | What each warehouse holds, and what future work orders will need. |
| RMA and RTV | Returns from customers and to vendors: open value, status and units by product. |

## Requirements

- Power BI Desktop, with **Power BI Project (.pbip)** save enabled in Options, Preview features.
- A Dynamics 365 Field Service environment, and a user who can read the Field Service tables in it.
- The environment address, for example `yourorg.crm.dynamics.com`.

## Quick start

1. Open `FieldServiceReports.pbip` in Power BI Desktop.
2. In **Transform data**, **Edit parameters**, set `EnvironmentUrl` to your environment. A full `https://` address also works.
3. Refresh and sign in with an organisational account.

The first refresh reads every table, so allow a few minutes on a large environment. It reads through the Dataverse web API, so the SQL (TDS) endpoint does not need to be switched on.

## Status

Early version. It has been tested against a Field Service demonstration environment. Some pages need real data to prove them, so expect rough edges and please open an issue when you find one.

Things to know:

- **Labour cost needs pay types.** Field Service costs booking journals from Resource Pay Types. If none are set up, journals cost nothing and job profitability will show no labour cost.
- **SLA figures need SLA KPI instances.** If your work orders do not use SLAs, those cards stay blank.
- **Available hours assume a flat 7.5 hour weekday,** less approved time off. They do not read each engineer's work hour calendar.
- **Opportunities and quotes** follow the business unit and customer slicers, not territory, because they carry no territory.
- **Time over or under allocation** only counts bookings that have work timestamps, so engineers who never change booking status are left out.
- **Money is in the base currency.**

## Tables read

The report reads these Dataverse tables and nothing else: `account`, `bookableresource`, `bookableresourcebooking`, `bookableresourcecharacteristic`, `bookingstatus`, `businessunit`, `characteristic`, `msdyn_agreement`, `msdyn_agreementbookingdate`, `msdyn_agreementinvoicedate`, `msdyn_agreementinvoiceproduct`, `msdyn_bookingjournal`, `msdyn_bookingtimestamp`, `msdyn_organizationalunit`, `msdyn_priority`, `msdyn_productinventory`, `msdyn_purchaseorderproduct`, `msdyn_resourceterritory`, `msdyn_rma`, `msdyn_rmaproduct`, `msdyn_rmareceipt`, `msdyn_rtv`, `msdyn_rtvproduct`, `msdyn_timeoffrequest`, `msdyn_warehouse`, `msdyn_workorder`, `msdyn_workorderproduct`, `msdyn_workorderservice`, `msdyn_workordertype`, `opportunity`, `product`, `quote`, `ratingvalue`, `slakpiinstance`, `territory`.

## Licence and notice

MIT. Dynamics 365 and Power BI are Microsoft products. This project is independent and is not affiliated with or endorsed by Microsoft.
