"""Measures and calculated columns for the Field Service Reports model (DAX).

Modelling rules these measures rely on (see README):
  * Every relationship to Date is INACTIVE.  Each measure switches on the one it needs with USERELATIONSHIP,
    so a date slicer can never filter one table by two different dates.
  * Booking -> Work Order is INACTIVE.  Slicers reach Booking through Resource only.  Measures that are
    about a work order (job hours, job cost) switch it on and cut the Resource path with CROSSFILTER.
  * Choice columns are compared by integer value, never by label.
"""

# --- relationship switches -------------------------------------------------------------------------
WO_CREATED   = "USERELATIONSHIP('Work Order'[Created Date], 'Date'[Date])"
WO_COMPLETED = "USERELATIONSHIP('Work Order'[Completed Date], 'Date'[Date])"
WO_PROMISED  = "USERELATIONSHIP('Work Order'[Promised Date], 'Date'[Date])"
BOOK_START   = "USERELATIONSHIP('Booking'[Start Date], 'Date'[Date])"
TIME_OFF     = "USERELATIONSHIP('Time Off'[Start Date], 'Date'[Date])"
VISIT_DATE   = "USERELATIONSHIP('Agreement Visit'[Visit Date Key], 'Date'[Date])"
INVOICE_DATE = "USERELATIONSHIP('Agreement Invoice Date'[Invoice Date Key], 'Date'[Date])"
OPP_CREATED  = "USERELATIONSHIP('Opportunity'[Created Date], 'Date'[Date])"
QUOTE_CREATED = "USERELATIONSHIP('Quote'[Created Date], 'Date'[Date])"
RMA_CREATED  = "USERELATIONSHIP('RMA'[Created Date], 'Date'[Date])"
RTV_CREATED  = "USERELATIONSHIP('RTV'[Created Date], 'Date'[Date])"
# a booking seen from its work order: switch the link on, cut the resource path
JOB = ("USERELATIONSHIP('Booking'[Work Order Id], 'Work Order'[Work Order Id]), "
       "CROSSFILTER('Booking'[Resource Id], 'Resource'[Resource Id], NONE)")

OPEN_WO = "{690970000, 690970001, 690970002}"       # Unscheduled, Scheduled, In Progress
DONE_WO = "{690970003, 690970004}"                  # Completed, Posted
DONE_JOB = f"'Work Order'[System Status] IN {DONE_WO}, {WO_COMPLETED}"   # a finished job, dated by when it was completed
ENGINEERS = "CALCULATETABLE(VALUES('Resource'[Resource Id]), 'Resource'[Is Engineer] = TRUE())"

PCT = '0.0%'
INT = '#,0'
GBP = '"£"#,0'
HRS = '0.00" h"'

# (display folder, name, expression, format)
MEASURES = [
 # ---------------------------------------------------------------- 1 Work orders
 ('1 Work Orders', 'Work Orders', f"CALCULATE(COUNTROWS('Work Order'), {WO_CREATED})", INT),
 ('1 Work Orders', 'Open Work Orders', f"CALCULATE(COUNTROWS('Work Order'), 'Work Order'[System Status] IN {OPEN_WO}, {WO_CREATED})", INT),
 ('1 Work Orders', 'Unscheduled Work Orders', f"CALCULATE(COUNTROWS('Work Order'), 'Work Order'[System Status] = 690970000, {WO_CREATED})", INT),
 ('1 Work Orders', 'Completed Work Orders', f"CALCULATE(COUNTROWS('Work Order'), 'Work Order'[System Status] IN {DONE_WO}, {WO_COMPLETED})", INT),
 ('1 Work Orders', 'First Time Fix %',
  "DIVIDE(CALCULATE([Completed Work Orders], 'Work Order'[Has Follow Up] = FALSE()), [Completed Work Orders])", PCT),
 ('1 Work Orders', 'Avg Hours To First Arrival',
  f"CALCULATE(AVERAGEX(FILTER('Work Order', NOT ISBLANK('Work Order'[First Arrived On])), DATEDIFF('Work Order'[Created On], 'Work Order'[First Arrived On], MINUTE) / 60), {WO_CREATED})", '0.0" h"'),
 ('1 Work Orders', 'Promised Window Met %', f"""VAR Done =
    CALCULATETABLE(
        FILTER('Work Order', NOT ISBLANK('Work Order'[Time To Promised]) && 'Work Order'[System Status] IN {DONE_WO}),
        {WO_COMPLETED})
RETURN
    DIVIDE(COUNTROWS(FILTER(Done, 'Work Order'[Completed On] <= 'Work Order'[Time To Promised])), COUNTROWS(Done))""", PCT),
 # SLA KPI status values (live metadata): 0 In Progress, 1 Noncompliant, 2 Nearing Noncompliance, 3 Paused, 4 Succeeded, 5 Canceled
 ('1 Work Orders', 'SLA Resolution Met %',
  f"DIVIDE(CALCULATE(COUNTROWS('Work Order'), 'Work Order'[Resolution KPI Status] = 4, {WO_CREATED}), CALCULATE(COUNTROWS('Work Order'), 'Work Order'[Resolution KPI Status] IN {{1, 4}}, {WO_CREATED}))", PCT),
 ('1 Work Orders', 'SLA Resolution Breached', f"CALCULATE(COUNTROWS('Work Order'), 'Work Order'[Resolution KPI Status] = 1, {WO_CREATED})", INT),
 ('1 Work Orders', 'SLA Resolution At Risk', f"CALCULATE(COUNTROWS('Work Order'), 'Work Order'[Resolution KPI Status] = 2, {WO_CREATED})", INT),
 ('1 Work Orders', 'SLA Arrival Met %',
  f"DIVIDE(CALCULATE(COUNTROWS('Work Order'), 'Work Order'[Arrival KPI Status] = 4, {WO_CREATED}), CALCULATE(COUNTROWS('Work Order'), 'Work Order'[Arrival KPI Status] IN {{1, 4}}, {WO_CREATED}))", PCT),
 ('1 Work Orders', 'SLA Arrival Breached', f"CALCULATE(COUNTROWS('Work Order'), 'Work Order'[Arrival KPI Status] = 1, {WO_CREATED})", INT),
 # time against allocation: the job's own bookings, completed bookings only, actual time from the status timestamps
 ('1 Work Orders', 'Job Booked Hours',
  f"CALCULATE(DIVIDE(SUM('Booking'[Duration]), 60), {JOB}, {WO_COMPLETED}, 'Booking'[Is Completed] = TRUE(), 'Booking'[Has Work Time] = TRUE())", HRS),
 ('1 Work Orders', 'Job Work Hours',
  f"CALCULATE(DIVIDE(CALCULATE(SUM('Booking Timestamp'[Segment Minutes]), 'Booking Timestamp'[Timestamp Status] = 690970003), 60), {JOB}, {WO_COMPLETED}, 'Booking'[Is Completed] = TRUE(), 'Booking'[Has Work Time] = TRUE())", HRS),
 ('1 Work Orders', 'Time v Allocation %', "DIVIDE([Job Work Hours] - [Job Booked Hours], [Job Booked Hours])", '+0.0%;-0.0%;0.0%'),

 # ---------------------------------------------------------------- 2 Resourcing
 ('2 Resourcing', 'Working Day Hours', "7.5", '0.00'),
 # weekdays from the first to the last booking in the data (or the date selection inside that), so a date
 # table that reaches back years does not dilute the per-day averages
 ('2 Resourcing', 'Working Days', """VAR FirstDay = CALCULATE(MIN('Booking'[Start Date]), ALL('Booking'))
VAR LastDay = CALCULATE(MAX('Booking'[Start Date]), ALL('Booking'))
RETURN
    CALCULATE(COUNTROWS('Date'), 'Date'[Is Weekday] = TRUE(), 'Date'[Date] >= FirstDay, 'Date'[Date] <= MIN(TODAY(), LastDay))""", INT),
 ('2 Resourcing', 'Engineers', "CALCULATE(DISTINCTCOUNT('Resource'[Resource Id]), 'Resource'[Is Engineer] = TRUE())", INT),
 ('2 Resourcing', 'Bookings', f"CALCULATE(COUNTROWS('Booking'), {BOOK_START})", INT),
 ('2 Resourcing', 'Booked Hours', f"CALCULATE(DIVIDE(SUM('Booking'[Duration]), 60), {BOOK_START})", HRS),
 # timestamp status values: 690970001 Traveling, 690970002 On Break, 690970003 In Progress
 ('2 Resourcing', 'Work Order Hours',
  f"CALCULATE(DIVIDE(CALCULATE(SUM('Booking Timestamp'[Segment Minutes]), 'Booking Timestamp'[Timestamp Status] = 690970003), 60), {BOOK_START})", HRS),
 ('2 Resourcing', 'Travel Hours',
  f"CALCULATE(DIVIDE(CALCULATE(SUM('Booking Timestamp'[Segment Minutes]), 'Booking Timestamp'[Timestamp Status] = 690970001), 60), {BOOK_START})", HRS),
 ('2 Resourcing', 'Break Hours',
  f"CALCULATE(DIVIDE(CALCULATE(SUM('Booking Timestamp'[Segment Minutes]), 'Booking Timestamp'[Timestamp Status] = 690970002), 60), {BOOK_START})", HRS),
 ('2 Resourcing', 'Time Off Hours', f"CALCULATE(DIVIDE(SUM('Time Off'[Duration]), 60), {TIME_OFF})", HRS),
 ('2 Resourcing', 'Available Hours',
  f"SUMX({ENGINEERS}, MAX(0, [Working Days] * [Working Day Hours] - [Time Off Hours]))", HRS),
 ('2 Resourcing', 'Utilisation %', "DIVIDE([Work Order Hours], [Available Hours])", PCT),
 ('2 Resourcing', 'Travel Share %', "DIVIDE([Travel Hours], [Work Order Hours] + [Travel Hours])", PCT),
 ('2 Resourcing', 'Non-Working Hours', "[Available Hours] - [Work Order Hours] - [Travel Hours]", HRS),
 # the average of each engineer's own daily average, so a large team does not outweigh a small one
 ('2 Resourcing', 'Avg Work Per Engineer Per Day', f"AVERAGEX({ENGINEERS}, DIVIDE([Work Order Hours], [Working Days]))", HRS),
 ('2 Resourcing', 'Avg Travel Per Engineer Per Day', f"AVERAGEX({ENGINEERS}, DIVIDE([Travel Hours], [Working Days]))", HRS),
 ('2 Resourcing', 'Avg Non-Working Per Engineer Per Day', f"AVERAGEX({ENGINEERS}, DIVIDE([Non-Working Hours], [Working Days]))", HRS),
 ('2 Resourcing', 'Avg Utilisation Per Engineer', f"AVERAGEX({ENGINEERS}, [Utilisation %])", PCT),
 ('2 Resourcing', 'Resources With Skill', "DISTINCTCOUNT('Resource Skill'[Resource Id])", INT),
 ('2 Resourcing', 'Avg Proficiency', "AVERAGEX('Resource Skill', RELATED('Rating Value'[Proficiency Level]))", '0.0'),

 # ---------------------------------------------------------------- 3 Agreements
 ('3 Agreements', 'Agreements', "COUNTROWS('Agreement')", INT),
 ('3 Agreements', 'Active Agreements', "CALCULATE(COUNTROWS('Agreement'), 'Agreement'[System Status] = 690970001)", INT),
 ('3 Agreements', 'Expiring In 90 Days',
  "CALCULATE(COUNTROWS('Agreement'), 'Agreement'[System Status] = 690970001, 'Agreement'[End Date] >= TODAY(), 'Agreement'[End Date] <= TODAY() + 90)", INT),
 ('3 Agreements', 'Cancelled %', "DIVIDE(CALCULATE(COUNTROWS('Agreement'), 'Agreement'[System Status] = 690970003), COUNTROWS('Agreement'))", PCT),
 ('3 Agreements', 'Scheduled Invoice Value', f"CALCULATE(SUM('Agreement Invoice Date'[Invoice Value]), {INVOICE_DATE})", GBP),
 ('3 Agreements', 'Annual Contract Value',
  "CALCULATE(SUM('Agreement Invoice Date'[Invoice Value]), 'Agreement'[System Status] = 690970001, 'Agreement Invoice Date'[Invoice Date] >= TODAY(), 'Agreement Invoice Date'[Invoice Date] < EDATE(TODAY(), 12))", GBP),
 # visit status: 690970000 Active (to do), 690970001 Processed (work order made), 690970002 Canceled
 ('3 Agreements', 'Visits Due To Date',
  f"CALCULATE(COUNTROWS('Agreement Visit'), 'Agreement Visit'[Visit Status] <> 690970002, 'Agreement Visit'[Visit Date] <= TODAY(), {VISIT_DATE})", INT),
 ('3 Agreements', 'Visits Processed',
  f"CALCULATE(COUNTROWS('Agreement Visit'), 'Agreement Visit'[Visit Status] = 690970001, 'Agreement Visit'[Visit Date] <= TODAY(), {VISIT_DATE})", INT),
 ('3 Agreements', 'Visits On Time %', "DIVIDE([Visits Processed], [Visits Due To Date])", PCT),
 ('3 Agreements', 'Visits Next 30 Days',
  "CALCULATE(COUNTROWS('Agreement Visit'), 'Agreement Visit'[Visit Status] = 690970000, 'Agreement Visit'[Visit Date] >= TODAY(), 'Agreement Visit'[Visit Date] <= TODAY() + 30)", INT),

 # ---------------------------------------------------------------- 4 Sales
 ('4 Sales', 'Opportunities', "COUNTROWS('Opportunity')", INT),
 ('4 Sales', 'Open Opportunities', f"CALCULATE(COUNTROWS('Opportunity'), 'Opportunity'[State] = 0, {OPP_CREATED})", INT),
 ('4 Sales', 'Open Pipeline', f"CALCULATE(SUM('Opportunity'[Estimated Value]), 'Opportunity'[State] = 0, {OPP_CREATED})", GBP),
 ('4 Sales', 'Won Value', f"CALCULATE(SUM('Opportunity'[Actual Value]), 'Opportunity'[State] = 1, {OPP_CREATED})", GBP),
 ('4 Sales', 'Lost Value', f"CALCULATE(SUM('Opportunity'[Estimated Value]), 'Opportunity'[State] = 2, {OPP_CREATED})", GBP),
 ('4 Sales', 'Won Opportunities', f"CALCULATE(COUNTROWS('Opportunity'), 'Opportunity'[State] = 1, {OPP_CREATED})", INT),
 ('4 Sales', 'Lost Opportunities', f"CALCULATE(COUNTROWS('Opportunity'), 'Opportunity'[State] = 2, {OPP_CREATED})", INT),
 ('4 Sales', 'Opportunity Win Rate', "DIVIDE([Won Opportunities], [Won Opportunities] + [Lost Opportunities])", PCT),
 ('4 Sales', 'Quotes', f"CALCULATE(COUNTROWS('Quote'), {QUOTE_CREATED})", INT),
 ('4 Sales', 'Quoted Value', f"CALCULATE(SUM('Quote'[Total Amount]), {QUOTE_CREATED})", GBP),
 ('4 Sales', 'Quote Win Rate',
  f"DIVIDE(CALCULATE(SUM('Quote'[Total Amount]), 'Quote'[State] = 2, {QUOTE_CREATED}), CALCULATE(SUM('Quote'[Total Amount]), 'Quote'[Status Reason] IN {{4, 5}}, {QUOTE_CREATED}))", PCT),
 ('4 Sales', 'Avg Work Order Value', "DIVIDE([Revenue], [Completed Work Orders])", '"£"#,0.00'),

 # ---------------------------------------------------------------- 5 Job profitability  (by work order completed date)
 # line status: 690970000 Estimated, 690970001 Used.  Labour is costed once, from the booking journals.
 ('5 Profitability', 'Revenue',
  f"CALCULATE(SUM('Work Order Product'[Total Amount]), 'Work Order Product'[Line Status] = 690970001, {DONE_JOB}) + CALCULATE(SUM('Work Order Service'[Total Amount]), 'Work Order Service'[Line Status] = 690970001, {DONE_JOB})", GBP),
 ('5 Profitability', 'Labour Cost',
  f"CALCULATE(SUM('Booking Journal'[Total Cost]), 'Booking Journal'[Journal Type] IN {{690970000, 690970003}}, {JOB}, {DONE_JOB})", GBP),
 ('5 Profitability', 'Travel Cost',
  f"CALCULATE(SUM('Booking Journal'[Total Cost]), 'Booking Journal'[Journal Type] = 690970002, {JOB}, {DONE_JOB})", GBP),
 ('5 Profitability', 'Parts Cost',
  f"CALCULATE(SUM('Work Order Product'[Total Cost]), 'Work Order Product'[Line Status] = 690970001, {DONE_JOB})", GBP),
 ('5 Profitability', 'Include Service Line Cost', "0", '0'),
 ('5 Profitability', 'Other Service Cost',
  f"[Include Service Line Cost] * CALCULATE(SUM('Work Order Service'[Total Cost]), 'Work Order Service'[Line Status] = 690970001, {DONE_JOB})", GBP),
 ('5 Profitability', 'Total Cost', "[Labour Cost] + [Travel Cost] + [Parts Cost] + [Other Service Cost]", GBP),
 ('5 Profitability', 'Gross Profit', "[Revenue] - [Total Cost]", GBP),
 ('5 Profitability', 'Gross Margin %', "DIVIDE([Gross Profit], [Revenue])", PCT),
 ('5 Profitability', 'Estimated Revenue',
  f"CALCULATE(SUM('Work Order Product'[Estimate Total Amount]), 'Work Order Product'[Line Status] = 690970000, {DONE_JOB}) + CALCULATE(SUM('Work Order Service'[Estimate Total Amount]), 'Work Order Service'[Line Status] = 690970000, {DONE_JOB})", GBP),
 ('5 Profitability', 'Estimated Cost',
  f"CALCULATE(SUM('Work Order Product'[Estimate Total Cost]), 'Work Order Product'[Line Status] = 690970000, {DONE_JOB}) + CALCULATE(SUM('Work Order Service'[Estimate Total Cost]), 'Work Order Service'[Line Status] = 690970000, {DONE_JOB})", GBP),
 ('5 Profitability', 'Estimated Margin %', "DIVIDE([Estimated Revenue] - [Estimated Cost], [Estimated Revenue])", PCT),
 ('5 Profitability', 'Margin v Estimate (pts)', "([Gross Margin %] - [Estimated Margin %]) * 100", '+0.0;-0.0;0.0'),
 ('5 Profitability', 'Margin Target', "0.35", '0%'),
 ('5 Profitability', 'Job Profitability %', "VAR r = [Revenue]\nRETURN IF(ISBLANK(r) || r = 0, BLANK(), DIVIDE([Gross Profit], r))", PCT),
 ('5 Profitability', 'Jobs With Revenue',
  "COUNTROWS(FILTER(VALUES('Work Order'[Work Order Id]), NOT ISBLANK([Job Profitability %])))", INT),
 ('5 Profitability', 'Avg Job Profitability %',
  "AVERAGEX(FILTER(VALUES('Work Order'[Work Order Id]), NOT ISBLANK([Job Profitability %])), [Job Profitability %])", PCT),
 ('5 Profitability', 'Jobs On Target %',
  "DIVIDE(COUNTROWS(FILTER(VALUES('Work Order'[Work Order Id]), NOT ISBLANK([Job Profitability %]) && [Job Profitability %] >= [Margin Target])), [Jobs With Revenue])", PCT),
 ('5 Profitability', 'Loss Making Jobs',
  "COUNTROWS(FILTER(VALUES('Work Order'[Work Order Id]), NOT ISBLANK([Job Profitability %]) && [Job Profitability %] < 0))", INT),
 ('5 Profitability', 'Loss Making Jobs %', "DIVIDE([Loss Making Jobs], [Jobs With Revenue])", PCT),
 ('5 Profitability', 'Revenue Per Engineer Hour', "DIVIDE([Revenue], [Work Order Hours] + [Travel Hours])", '"£"#,0.00'),

 # ---------------------------------------------------------------- 6 Stock
 ('6 Stock', 'Units On Hand', "SUM('Stock'[Qty On Hand])", INT),
 ('6 Stock', 'Units Allocated', "SUM('Stock'[Qty Allocated])", INT),
 ('6 Stock', 'Units Available', "SUM('Stock'[Qty Available])", INT),
 ('6 Stock', 'Units On Order', "SUM('Stock'[Qty On Order])", INT),
 ('6 Stock', 'Stock Value', "SUMX('Stock', 'Stock'[Qty On Hand] * RELATED('Product'[Current Cost]))", GBP),
 ('6 Stock', 'Units Pending Delivery', "CALCULATE(SUM('Purchase Order Line'[Quantity]), 'Purchase Order Line'[Item Status] = 690970000)", INT),
 ('6 Stock', 'Units Needed',
  f"CALCULATE(SUM('Work Order Product'[Estimate Quantity]), 'Work Order Product'[Line Status] = 690970000, 'Work Order'[System Status] IN {OPEN_WO}, {WO_PROMISED})", INT),
 ('6 Stock', 'Work Orders Needing Parts',
  f"CALCULATE(DISTINCTCOUNT('Work Order Product'[Work Order Id]), 'Work Order Product'[Line Status] = 690970000, 'Work Order'[System Status] IN {OPEN_WO}, {WO_PROMISED})", INT),
 ('6 Stock', 'Stock Cover', "DIVIDE([Units Available] + [Units Pending Delivery], [Units Needed])", '0.0"x"'),

 # ---------------------------------------------------------------- 7 Returns
 # RMA status: 690970000 Pending, 690970001 Canceled, 690970002 Products Received
 # RTV status: 690970000 Draft, 690970001 Approved, 690970002 Shipped, 690970003 Received, 690970004 Canceled
 ('7 Returns', 'RMAs', f"CALCULATE(COUNTROWS('RMA'), {RMA_CREATED})", INT),
 ('7 Returns', 'Open RMAs', "CALCULATE(COUNTROWS('RMA'), 'RMA'[System Status] = 690970000)", INT),
 ('7 Returns', 'Open RMA Value', "CALCULATE(SUM('RMA'[Total Amount]), 'RMA'[System Status] = 690970000)", GBP),
 ('7 Returns', 'RMA Units To Return', "SUM('RMA Line'[Quantity To Return])", INT),
 ('7 Returns', 'RMA Units Received', "SUM('RMA Line'[Quantity Received])", INT),
 ('7 Returns', 'Avg Days RMA To Receipt',
  "AVERAGEX(FILTER('RMA', NOT ISBLANK('RMA'[Date Received]) && NOT ISBLANK('RMA'[Date Requested])), DATEDIFF('RMA'[Date Requested], 'RMA'[Date Received], DAY))", '0.0" d"'),
 ('7 Returns', 'RTVs', f"CALCULATE(COUNTROWS('RTV'), {RTV_CREATED})", INT),
 ('7 Returns', 'Open RTVs', "CALCULATE(COUNTROWS('RTV'), 'RTV'[System Status] IN {690970000, 690970001, 690970002})", INT),
 ('7 Returns', 'Open RTV Value', "CALCULATE(SUM('RTV'[Total Amount]), 'RTV'[System Status] IN {690970000, 690970001, 690970002})", GBP),
 ('7 Returns', 'RTV Units', "SUM('RTV Line'[Quantity])", INT),
 ('7 Returns', 'RTVs Shipped Over 14 Days',
  "CALCULATE(COUNTROWS('RTV'), 'RTV'[System Status] = 690970002, 'RTV'[Return Date] <= TODAY() - 14)", INT),
]

# Calculated columns: (table, name, dataType, expression)
CALC_COLUMNS = [
 ('Resource', 'Is Engineer', 'boolean',
  "'Resource'[On Schedule Board] = TRUE() && 'Resource'[Resource Type] IN {2, 3}"),
 ('Booking', 'Has Work Time', 'boolean',
  "CALCULATE(SUM('Booking Timestamp'[Segment Minutes]), 'Booking Timestamp'[Timestamp Status] = 690970003) > 0"),
 ('Booking', 'Is Completed', 'boolean',
  "CALCULATE(COUNTROWS('Booking Timestamp'), 'Booking Timestamp'[Timestamp Status] = 690970004) > 0"),
 ('Work Order', 'Profitability Band', 'string',
  "VAR p = [Job Profitability %]\n"
  "RETURN IF(ISBLANK(p), \"No revenue\", SWITCH(TRUE(), p < 0, \"Loss\", p < 0.1, \"0-10%\", p < 0.2, \"10-20%\", p < 0.35, \"20-35%\", p < 0.5, \"35-50%\", \"50%+\"))"),
]
