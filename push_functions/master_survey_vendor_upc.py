"""master_survey_vendor_upc: push vendor_id, upc_project_id, upc,
contract_start_date, contract_end_date.

Raw/master_survey_vendor_upc.csv has vendor_name, upc, contract_start_date,
contract_end_date (dates as DD-MM-YYYY):
  vendor_id      <- Latest/master_survey_vendor.csv  matched on vendor_name
  upc_project_id <- Latest/master_upc_project.csv    matched on upc (the project's id)
  upc            <- the matched project's upc
  contract dates <- Raw as they are, DD-MM-YYYY -> YYYY-MM-DD; empty -> NULL
Existing rows match on vendor_id + upc_project_id (+ upc), not on the dates.
"""

from .mapping import Lookup, MappingTable

MASTER_SURVEY_VENDOR_UPC = MappingTable(
    table="master_survey_vendor_upc",
    lookups=(
        Lookup("vendor_id", "master_survey_vendor", ("vendor_name",), ("vendor_name",)),
        Lookup("upc_project_id", "master_upc_project", ("upc",), ("upc",),
               copy=(("upc", "upc"),)),
    ),
    extra_columns=("contract_start_date", "contract_end_date"),
    dayfirst_dates=("contract_start_date", "contract_end_date"),
)
