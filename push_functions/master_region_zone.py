"""master_region_zone: push name, email, address, type, contact no with is_active = True.

A region name can exist for several region types (like zones per source), so
existing rows are matched on region_name + region_type.
"""

from .master_table import MasterTable

MASTER_REGION_ZONE = MasterTable(
    table="master_region_zone",
    name_column="region_name",
    columns=["region_name", "region_email", "region_address", "region_type",
             "region_contact_no"],
    match_also=("region_type",),
)
