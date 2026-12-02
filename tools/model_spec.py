"""Source of truth for the Field Service Reports semantic model.

Out-of-the-box only: standard Dataverse tables and Microsoft's msdyn_ Field Service schema.
No prx3_ columns, no Field Service Starter Kit additions, no custom publishers.

Column tuple: (logical name, model column name, type)
  type: guid | text | int | dec | money | dt | bool | choice | lookup
        choice = whole-number option value (labels come from the Choice Labels table)
        lookup = guid of the target row
"""

# ---------------------------------------------------------------------------
# Tables.  kind: d = dimension, f = fact, b = bridge
# ---------------------------------------------------------------------------
TABLES = [
 # ----- dimensions -----
 dict(name='Business Unit', src='businessunit', kind='d', cols=[
    ('businessunitid', 'Business Unit Id', 'guid'), ('name', 'Business Unit', 'text')]),
 dict(name='Organisational Unit', src='msdyn_organizationalunit', kind='d', cols=[
    ('msdyn_organizationalunitid', 'Organisational Unit Id', 'guid'), ('msdyn_name', 'Organisational Unit', 'text')]),
 dict(name='Territory', src='territory', kind='d', cols=[
    ('territoryid', 'Territory Id', 'guid'), ('name', 'Territory', 'text')]),
 dict(name='Account', src='account', kind='d', cols=[
    ('accountid', 'Account Id', 'guid'), ('name', 'Account', 'text')]),
 dict(name='Vendor', src='account', kind='d', cols=[
    ('accountid', 'Vendor Id', 'guid'), ('name', 'Vendor', 'text')]),
 dict(name='Product', src='product', kind='d', cols=[
    ('productid', 'Product Id', 'guid'), ('name', 'Product', 'text'), ('productnumber', 'Product Number', 'text'),
    ('currentcost', 'Current Cost', 'money')]),
 dict(name='Warehouse', src='msdyn_warehouse', kind='d', cols=[
    ('msdyn_warehouseid', 'Warehouse Id', 'guid'), ('msdyn_name', 'Warehouse', 'text')]),
 dict(name='Resource', src='bookableresource', kind='d', cols=[
    ('bookableresourceid', 'Resource Id', 'guid'), ('name', 'Resource', 'text'),
    ('msdyn_organizationalunit', 'Organisational Unit Id', 'lookup'),
    ('msdyn_hourlyrate', 'Hourly Rate', 'money'), ('msdyn_targetutilization', 'Target Utilisation', 'int'),
    ('resourcetype', 'Resource Type', 'choice'), ('msdyn_displayonscheduleboard', 'On Schedule Board', 'bool'),
    ('owningbusinessunit', 'Business Unit Id', 'lookup')]),
 dict(name='Work Order Type', src='msdyn_workordertype', kind='d', cols=[
    ('msdyn_workordertypeid', 'Work Order Type Id', 'guid'), ('msdyn_name', 'Work Order Type', 'text')]),
 dict(name='Priority', src='msdyn_priority', kind='d', cols=[
    ('msdyn_priorityid', 'Priority Id', 'guid'), ('msdyn_name', 'Priority', 'text')]),
 dict(name='Booking Status', src='bookingstatus', kind='d', cols=[
    ('bookingstatusid', 'Booking Status Id', 'guid'), ('name', 'Booking Status', 'text')]),
 dict(name='Characteristic', src='characteristic', kind='d', cols=[
    ('characteristicid', 'Characteristic Id', 'guid'), ('name', 'Characteristic', 'text')]),
 dict(name='Rating Value', src='ratingvalue', kind='d', cols=[
    ('ratingvalueid', 'Rating Value Id', 'guid'), ('name', 'Proficiency', 'text'), ('value', 'Proficiency Level', 'int')]),
 # ----- bridge -----
 dict(name='Resource Territory', src='msdyn_resourceterritory', kind='b', cols=[
    ('msdyn_resourceterritoryid', 'Resource Territory Id', 'guid'),
    ('msdyn_resource', 'Resource Id', 'lookup'), ('msdyn_territory', 'Territory Id', 'lookup')]),
 # ----- facts -----
 dict(name='Work Order', src='msdyn_workorder', kind='f', cols=[
    ('msdyn_workorderid', 'Work Order Id', 'guid'), ('msdyn_name', 'Work Order', 'text'),
    ('msdyn_systemstatus', 'System Status', 'choice'),
    ('msdyn_workordertype', 'Work Order Type Id', 'lookup'), ('msdyn_priority', 'Priority Id', 'lookup'),
    ('msdyn_serviceaccount', 'Account Id', 'lookup'), ('msdyn_serviceterritory', 'Territory Id', 'lookup'),
    ('msdyn_agreement', 'Agreement Id', 'lookup'), ('msdyn_opportunityid', 'Opportunity Id', 'lookup'),
    ('msdyn_parentworkorder', 'Parent Work Order Id', 'lookup'),
    ('msdyn_timefrompromised', 'Time From Promised', 'dt'), ('msdyn_timetopromised', 'Time To Promised', 'dt'),
    ('msdyn_firstarrivedon', 'First Arrived On', 'dt'), ('msdyn_completedon', 'Completed On', 'dt'),
    ('msdyn_totalamount', 'Total Amount', 'money'), ('msdyn_subtotalamount', 'Subtotal Amount', 'money'),
    ('msdyn_workorderarrivaltimekpiid', 'Arrival KPI Id', 'lookup'),
    ('msdyn_workorderresolutionkpiid', 'Resolution KPI Id', 'lookup'),
    ('createdon', 'Created On', 'dt'), ('owningbusinessunit', 'Business Unit Id', 'lookup')]),
 dict(name='Booking', src='bookableresourcebooking', kind='f', cols=[
    ('bookableresourcebookingid', 'Booking Id', 'guid'), ('resource', 'Resource Id', 'lookup'),
    ('bookingstatus', 'Booking Status Id', 'lookup'), ('msdyn_workorder', 'Work Order Id', 'lookup'),
    ('starttime', 'Start', 'dt'), ('endtime', 'End', 'dt'), ('duration', 'Duration', 'int'),
    ('msdyn_estimatedtravelduration', 'Estimated Travel Duration', 'int'),
    ('msdyn_actualtravelduration', 'Actual Travel Duration', 'int'),
    ('msdyn_actualarrivaltime', 'Actual Arrival Time', 'dt'), ('msdyn_totalcost', 'Total Cost', 'money')]),
 dict(name='Booking Timestamp', src='msdyn_bookingtimestamp', kind='f', cols=[
    ('msdyn_bookingtimestampid', 'Timestamp Id', 'guid'), ('msdyn_booking', 'Booking Id', 'lookup'),
    ('msdyn_systemstatus', 'Timestamp Status', 'choice'), ('msdyn_timestamptime', 'Timestamp', 'dt'),
    ('msdyn_timestampsource', 'Timestamp Source', 'choice')]),
 dict(name='Booking Journal', src='msdyn_bookingjournal', kind='f', cols=[
    ('msdyn_bookingjournalid', 'Journal Id', 'guid'), ('msdyn_booking', 'Booking Id', 'lookup'),
    ('msdyn_journaltype', 'Journal Type', 'choice'), ('msdyn_starttime', 'Start', 'dt'), ('msdyn_endtime', 'End', 'dt'),
    ('msdyn_duration', 'Duration', 'int'), ('msdyn_unitcost', 'Unit Cost', 'money'),
    ('msdyn_totalcost', 'Total Cost', 'money'), ('msdyn_additionalcost', 'Additional Cost', 'money'),
    ('msdyn_billable', 'Billable', 'bool')]),
 dict(name='Work Order Product', src='msdyn_workorderproduct', kind='f', cols=[
    ('msdyn_workorderproductid', 'Line Id', 'guid'), ('msdyn_workorder', 'Work Order Id', 'lookup'),
    ('msdyn_product', 'Product Id', 'lookup'), ('msdyn_warehouse', 'Warehouse Id', 'lookup'),
    ('msdyn_linestatus', 'Line Status', 'choice'), ('msdyn_allocated', 'Allocated', 'bool'),
    ('msdyn_estimatequantity', 'Estimate Quantity', 'dec'), ('msdyn_quantity', 'Quantity', 'dec'),
    ('msdyn_unitamount', 'Unit Amount', 'money'), ('msdyn_unitcost', 'Unit Cost', 'money'),
    ('msdyn_totalamount', 'Total Amount', 'money'), ('msdyn_totalcost', 'Total Cost', 'money'),
    ('msdyn_estimatetotalamount', 'Estimate Total Amount', 'money'), ('msdyn_estimatetotalcost', 'Estimate Total Cost', 'money')]),
 dict(name='Work Order Service', src='msdyn_workorderservice', kind='f', cols=[
    ('msdyn_workorderserviceid', 'Line Id', 'guid'), ('msdyn_workorder', 'Work Order Id', 'lookup'),
    ('msdyn_service', 'Product Id', 'lookup'), ('msdyn_linestatus', 'Line Status', 'choice'),
    ('msdyn_duration', 'Duration', 'int'),
    ('msdyn_totalamount', 'Total Amount', 'money'), ('msdyn_totalcost', 'Total Cost', 'money'),
    ('msdyn_estimatetotalamount', 'Estimate Total Amount', 'money'), ('msdyn_estimatetotalcost', 'Estimate Total Cost', 'money')]),
 dict(name='Opportunity', src='opportunity', kind='f', cols=[
    ('opportunityid', 'Opportunity Id', 'guid'), ('name', 'Opportunity', 'text'),
    ('customerid', 'Account Id', 'lookup'), ('estimatedvalue', 'Estimated Value', 'money'),
    ('actualvalue', 'Actual Value', 'money'), ('estimatedclosedate', 'Estimated Close Date', 'dt'),
    ('actualclosedate', 'Actual Close Date', 'dt'), ('stepname', 'Sales Stage', 'text'),
    ('statecode', 'State', 'choice'), ('statuscode', 'Status Reason', 'choice'),
    ('owningbusinessunit', 'Business Unit Id', 'lookup'), ('createdon', 'Created On', 'dt')]),
 dict(name='Quote', src='quote', kind='f', cols=[
    ('quoteid', 'Quote Id', 'guid'), ('name', 'Quote', 'text'), ('opportunityid', 'Opportunity Id', 'lookup'),
    ('totalamount', 'Total Amount', 'money'), ('statecode', 'State', 'choice'), ('statuscode', 'Status Reason', 'choice'),
    ('createdon', 'Created On', 'dt')]),
 dict(name='Agreement', src='msdyn_agreement', kind='f', cols=[
    ('msdyn_agreementid', 'Agreement Id', 'guid'), ('msdyn_name', 'Agreement', 'text'),
    ('msdyn_systemstatus', 'System Status', 'choice'),
    ('msdyn_serviceaccount', 'Account Id', 'lookup'), ('msdyn_billingaccount', 'Billing Account Id', 'lookup'),
    ('msdyn_serviceterritory', 'Territory Id', 'lookup'),
    ('msdyn_startdate', 'Start Date', 'dt'), ('msdyn_enddate', 'End Date', 'dt'), ('msdyn_datecanceled', 'Date Canceled', 'dt'),
    ('owningbusinessunit', 'Business Unit Id', 'lookup')]),
 dict(name='Agreement Visit', src='msdyn_agreementbookingdate', kind='f', cols=[
    ('msdyn_agreementbookingdateid', 'Visit Id', 'guid'), ('msdyn_agreement', 'Agreement Id', 'lookup'),
    ('msdyn_bookingdate', 'Visit Date', 'dt'),
    ('msdyn_status', 'Visit Status', 'choice'), ('msdyn_workorder', 'Work Order Id', 'lookup'),
    ('msdyn_resource', 'Resource Id', 'lookup')]),
 dict(name='Agreement Invoice Date', src='msdyn_agreementinvoicedate', kind='f', cols=[
    ('msdyn_agreementinvoicedateid', 'Invoice Date Id', 'guid'), ('msdyn_agreement', 'Agreement Id', 'lookup'),
    ('msdyn_invoicesetup', 'Invoice Setup Id', 'lookup'), ('msdyn_invoicedate', 'Invoice Date', 'dt')]),
 dict(name='Stock', src='msdyn_productinventory', kind='f', cols=[
    ('msdyn_productinventoryid', 'Stock Id', 'guid'), ('msdyn_product', 'Product Id', 'lookup'),
    ('msdyn_warehouse', 'Warehouse Id', 'lookup'),
    ('msdyn_qtyonhand', 'Qty On Hand', 'dec'), ('msdyn_qtyallocated', 'Qty Allocated', 'dec'),
    ('msdyn_qtyavailable', 'Qty Available', 'dec'), ('msdyn_qtyonorder', 'Qty On Order', 'dec')]),
 dict(name='Purchase Order Line', src='msdyn_purchaseorderproduct', kind='f', cols=[
    ('msdyn_purchaseorderproductid', 'PO Line Id', 'guid'), ('msdyn_purchaseorder', 'Purchase Order Id', 'lookup'),
    ('msdyn_product', 'Product Id', 'lookup'), ('msdyn_quantity', 'Quantity', 'dec'),
    ('msdyn_itemstatus', 'Item Status', 'choice'), ('msdyn_dateexpected', 'Date Expected', 'dt'),
    ('msdyn_unitcost', 'Unit Cost', 'money')]),
 dict(name='Resource Skill', src='bookableresourcecharacteristic', kind='f', cols=[
    ('bookableresourcecharacteristicid', 'Skill Id', 'guid'), ('resource', 'Resource Id', 'lookup'),
    ('characteristic', 'Characteristic Id', 'lookup'), ('ratingvalue', 'Rating Value Id', 'lookup')]),
 dict(name='Time Off', src='msdyn_timeoffrequest', kind='f', cols=[
    ('msdyn_timeoffrequestid', 'Time Off Id', 'guid'), ('msdyn_resource', 'Resource Id', 'lookup'),
    ('msdyn_starttime', 'Start', 'dt'), ('msdyn_endtime', 'End', 'dt'), ('msdyn_duration', 'Duration', 'int')]),
 dict(name='RMA', src='msdyn_rma', kind='f', cols=[
    ('msdyn_rmaid', 'RMA Id', 'guid'), ('msdyn_name', 'RMA', 'text'), ('msdyn_systemstatus', 'System Status', 'choice'),
    ('msdyn_serviceaccount', 'Account Id', 'lookup'), ('msdyn_workorder', 'Work Order Id', 'lookup'),
    ('msdyn_totalamount', 'Total Amount', 'money'), ('msdyn_daterequested', 'Date Requested', 'dt'),
    ('createdon', 'Created On', 'dt'), ('owningbusinessunit', 'Business Unit Id', 'lookup')]),
 dict(name='RMA Line', src='msdyn_rmaproduct', kind='f', cols=[
    ('msdyn_rmaproductid', 'RMA Line Id', 'guid'), ('msdyn_rma', 'RMA Id', 'lookup'),
    ('msdyn_product', 'Product Id', 'lookup'), ('msdyn_quantitytoreturn', 'Quantity To Return', 'dec'),
    ('msdyn_qtyreceived', 'Quantity Received', 'dec'), ('msdyn_totalamount', 'Total Amount', 'money'),
    ('msdyn_returntowarehouse', 'Warehouse Id', 'lookup')]),
 dict(name='RTV', src='msdyn_rtv', kind='f', cols=[
    ('msdyn_rtvid', 'RTV Id', 'guid'), ('msdyn_name', 'RTV', 'text'), ('msdyn_systemstatus', 'System Status', 'choice'),
    ('msdyn_vendor', 'Vendor Id', 'lookup'), ('msdyn_workorder', 'Work Order Id', 'lookup'),
    ('msdyn_totalamount', 'Total Amount', 'money'), ('msdyn_returndate', 'Return Date', 'dt'),
    ('createdon', 'Created On', 'dt'), ('owningbusinessunit', 'Business Unit Id', 'lookup')]),
 dict(name='RTV Line', src='msdyn_rtvproduct', kind='f', cols=[
    ('msdyn_rtvproductid', 'RTV Line Id', 'guid'), ('msdyn_rtv', 'RTV Id', 'lookup'),
    ('msdyn_product', 'Product Id', 'lookup'), ('msdyn_quantity', 'Quantity', 'dec'),
    ('msdyn_warehouse', 'Warehouse Id', 'lookup')]),
]

# ---------------------------------------------------------------------------
# Choice labels, from the Field Service schema reference (integers, never labels)
# (model table, model column) -> {value: label}
# ---------------------------------------------------------------------------
CHOICES = {
 ('Work Order', 'System Status'): {690970000: 'Unscheduled', 690970001: 'Scheduled', 690970002: 'In Progress',
                                   690970003: 'Completed', 690970004: 'Posted', 690970005: 'Canceled'},
 ('Booking Timestamp', 'Timestamp Status'): {690970000: 'Scheduled', 690970001: 'Traveling', 690970002: 'On Break',
                                             690970003: 'In Progress', 690970004: 'Completed', 690970005: 'Canceled'},
 ('Booking Timestamp', 'Timestamp Source'): {690970000: 'Desktop', 690970001: 'Mobile'},
 ('Booking Journal', 'Journal Type'): {690970000: 'Working Hours', 690970001: 'Break', 690970002: 'Travel',
                                       690970003: 'Overtime', 690970004: 'Business Closure'},
 ('Work Order Product', 'Line Status'): {690970000: 'Estimated', 690970001: 'Used'},
 ('Work Order Service', 'Line Status'): {690970000: 'Estimated', 690970001: 'Used'},
 ('Agreement', 'System Status'): {690970000: 'Estimate', 690970001: 'Active', 690970002: 'Expired', 690970003: 'Canceled'},
 ('RMA', 'System Status'): {690970000: 'Pending', 690970001: 'Canceled', 690970002: 'Products Received'},
 ('RTV', 'System Status'): {690970000: 'Draft', 690970001: 'Approved', 690970002: 'Shipped',
                            690970003: 'Received', 690970004: 'Canceled'},
 ('Work Order', 'Arrival KPI Status'): {0: 'In Progress', 1: 'Noncompliant', 2: 'Nearing Noncompliance', 3: 'Paused', 4: 'Succeeded', 5: 'Canceled'},
 ('Work Order', 'Resolution KPI Status'): {0: 'In Progress', 1: 'Noncompliant', 2: 'Nearing Noncompliance', 3: 'Paused', 4: 'Succeeded', 5: 'Canceled'},
 ('Opportunity', 'State'): {0: 'Open', 1: 'Won', 2: 'Lost'},
 ('Opportunity', 'Status Reason'): {1: 'In Progress', 2: 'On Hold', 3: 'Won', 4: 'Canceled', 5: 'Out-Sold'},
 ('Quote', 'State'): {0: 'Draft', 1: 'Active', 2: 'Won', 3: 'Closed'},
 ('Quote', 'Status Reason'): {1: 'In Progress', 2: 'In Progress', 3: 'Open', 4: 'Won', 5: 'Lost', 6: 'Canceled', 7: 'Revised',
                              273379001: 'Awaiting Approval', 273379002: 'Approval Given', 273379003: 'Approval Rejected'},
 ('Resource', 'Resource Type'): {1: 'Generic', 2: 'Contact', 3: 'User', 4: 'Equipment', 5: 'Account', 6: 'Crew', 7: 'Facility', 8: 'Pool'}, ('Agreement Visit', 'Visit Status'): {690970000: 'Active', 690970001: 'Processed', 690970002: 'Canceled'},
 ('Purchase Order Line', 'Item Status'): {690970000: 'Pending', 690970001: 'Received', 690970002: 'Canceled'},
}

# Relationships: (from table, from column, to table, to column, active, cross-filter)
REL = [
 # (from table, from column, to table, to column, active, cross-filter)
 # Date: every date relationship is inactive; measures switch the one they need on with USERELATIONSHIP.
 ('Work Order', 'Created Date', 'Date', 'Date', False, 'one'),
 ('Work Order', 'Completed Date', 'Date', 'Date', False, 'one'),
 ('Work Order', 'Promised Date', 'Date', 'Date', False, 'one'),
 ('Booking', 'Start Date', 'Date', 'Date', False, 'one'),
 ('Time Off', 'Start Date', 'Date', 'Date', False, 'one'),
 ('Agreement Visit', 'Visit Date Key', 'Date', 'Date', False, 'one'),
 ('Agreement Invoice Date', 'Invoice Date Key', 'Date', 'Date', False, 'one'),
 ('Opportunity', 'Created Date', 'Date', 'Date', False, 'one'),
 ('Quote', 'Created Date', 'Date', 'Date', False, 'one'),
 ('RMA', 'Created Date', 'Date', 'Date', False, 'one'),
 ('RTV', 'Created Date', 'Date', 'Date', False, 'one'),
 # Work order side
 ('Work Order', 'Account Id', 'Account', 'Account Id', True, 'one'),
 ('Work Order', 'Territory Id', 'Territory', 'Territory Id', True, 'one'),
 ('Work Order', 'Work Order Type Id', 'Work Order Type', 'Work Order Type Id', True, 'one'),
 ('Work Order', 'Priority Id', 'Priority', 'Priority Id', True, 'one'),
 ('Work Order', 'Business Unit Id', 'Business Unit', 'Business Unit Id', True, 'one'),
 ('Work Order', 'Organisational Unit Id', 'Organisational Unit', 'Organisational Unit Id', True, 'one'),
 ('Work Order', 'Agreement Id', 'Agreement', 'Agreement Id', False, 'one'),
 ('Work Order Product', 'Work Order Id', 'Work Order', 'Work Order Id', True, 'one'),
 ('Work Order Product', 'Product Id', 'Product', 'Product Id', True, 'one'),
 ('Work Order Product', 'Warehouse Id', 'Warehouse', 'Warehouse Id', True, 'one'),
 ('Work Order Service', 'Work Order Id', 'Work Order', 'Work Order Id', True, 'one'),
 # Booking hangs off the resource. Its link to the work order is inactive (an active link would give the
 # slicers two paths to Booking); work-order-driven measures turn it on with USERELATIONSHIP.
 ('Booking', 'Resource Id', 'Resource', 'Resource Id', True, 'one'),
 ('Booking', 'Booking Status Id', 'Booking Status', 'Booking Status Id', True, 'one'),
 ('Booking', 'Work Order Id', 'Work Order', 'Work Order Id', False, 'one'),
 ('Booking Timestamp', 'Booking Id', 'Booking', 'Booking Id', True, 'one'),
 ('Booking Journal', 'Booking Id', 'Booking', 'Booking Id', True, 'one'),
 # Resource side
 ('Resource', 'Organisational Unit Id', 'Organisational Unit', 'Organisational Unit Id', True, 'one'),
 ('Resource', 'Business Unit Id', 'Business Unit', 'Business Unit Id', True, 'one'),
 ('Resource Territory', 'Territory Id', 'Territory', 'Territory Id', True, 'one'),
 ('Resource Territory', 'Resource Id', 'Resource', 'Resource Id', True, 'both'),
 ('Resource Skill', 'Resource Id', 'Resource', 'Resource Id', True, 'one'),
 ('Resource Skill', 'Characteristic Id', 'Characteristic', 'Characteristic Id', True, 'one'),
 ('Resource Skill', 'Rating Value Id', 'Rating Value', 'Rating Value Id', True, 'one'),
 ('Time Off', 'Resource Id', 'Resource', 'Resource Id', True, 'one'),
 # Sales
 ('Opportunity', 'Account Id', 'Account', 'Account Id', True, 'one'),
 ('Opportunity', 'Business Unit Id', 'Business Unit', 'Business Unit Id', True, 'one'),
 ('Quote', 'Opportunity Id', 'Opportunity', 'Opportunity Id', True, 'one'),
 # Agreements
 ('Agreement', 'Account Id', 'Account', 'Account Id', True, 'one'),
 ('Agreement', 'Territory Id', 'Territory', 'Territory Id', True, 'one'),
 ('Agreement', 'Business Unit Id', 'Business Unit', 'Business Unit Id', True, 'one'),
 ('Agreement Visit', 'Agreement Id', 'Agreement', 'Agreement Id', True, 'one'),
 ('Agreement Visit', 'Work Order Id', 'Work Order', 'Work Order Id', False, 'one'),
 ('Agreement Visit', 'Resource Id', 'Resource', 'Resource Id', False, 'one'),
 ('Agreement Invoice Date', 'Agreement Id', 'Agreement', 'Agreement Id', True, 'one'),
 # Stock
 ('Stock', 'Product Id', 'Product', 'Product Id', True, 'one'),
 ('Stock', 'Warehouse Id', 'Warehouse', 'Warehouse Id', True, 'one'),
 ('Purchase Order Line', 'Product Id', 'Product', 'Product Id', True, 'one'),
 # Returns: territory, business unit and account reach RMA and RTV through their work order
 ('RMA', 'Work Order Id', 'Work Order', 'Work Order Id', True, 'one'),
 ('RMA Line', 'RMA Id', 'RMA', 'RMA Id', True, 'one'),
 ('RMA Line', 'Product Id', 'Product', 'Product Id', True, 'one'),
 ('RMA Line', 'Warehouse Id', 'Warehouse', 'Warehouse Id', True, 'one'),
 ('RTV', 'Work Order Id', 'Work Order', 'Work Order Id', True, 'one'),
 ('RTV', 'Vendor Id', 'Vendor', 'Vendor Id', True, 'one'),
 ('RTV Line', 'RTV Id', 'RTV', 'RTV Id', True, 'one'),
 ('RTV Line', 'Product Id', 'Product', 'Product Id', True, 'one'),
 ('RTV Line', 'Warehouse Id', 'Warehouse', 'Warehouse Id', True, 'one'),
]

# Tables read only to fold values into another table in Power Query (nothing is loaded for them)
MERGE_SOURCES = [
 ('slakpiinstance', ['slakpiinstanceid', 'status', 'failuretime']),
 ('msdyn_agreementinvoiceproduct', ['msdyn_agreementinvoicesetup', 'msdyn_quantity', 'msdyn_unitamount']),
 ('msdyn_rmareceipt', ['msdyn_rma', 'msdyn_datereceived']),
 ('bookableresourcebooking', ['msdyn_workorder', 'resource', 'starttime']),
 ('bookableresource', ['bookableresourceid', 'msdyn_organizationalunit']),
]
