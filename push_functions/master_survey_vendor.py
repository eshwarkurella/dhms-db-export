"""master_survey_vendor: push vendor_name, vendor_code, survey_system, vendor_type,
zone_code, lane_km.

This table has no is_active column, so it is not set. Existing rows are matched
on vendor_name + survey_system.
"""

from .master_table import MasterTable

MASTER_SURVEY_VENDOR = MasterTable(
    table="master_survey_vendor",
    name_column="vendor_name",
    columns=["vendor_name", "vendor_code", "survey_system", "vendor_type", "zone_code",
             "lane_km"],
    match_also=("survey_system",),
    set_is_active=False,
)
