"""master_zone: push zone_code, zone_name, source with is_active = True.

zone_code repeats across sources (NSV Zone A / DAS Zone A), so existing rows
are matched on zone_name, which is unique.
"""

from .master_table import MasterTable

MASTER_ZONE = MasterTable(
    table="master_zone",
    name_column="zone_name",
    columns=["zone_code", "zone_name", "source"],
)
