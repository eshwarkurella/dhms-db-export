"""master_survey_vendor_zone: push vendor_id, zone_id.

Raw/master_survey_vendor_zone.csv has vendor_name, zone_code, source_system:
  vendor_id <- Latest/master_survey_vendor.csv  matched on vendor_name
  zone_id   <- Latest/master_zone.csv           matched on zone_code + source
zone_code and source_system are only used for the lookup; they are not pushed.
Existing rows match on both ids.
"""

from .mapping import Lookup, MappingTable

MASTER_SURVEY_VENDOR_ZONE = MappingTable(
    table="master_survey_vendor_zone",
    lookups=(
        Lookup("vendor_id", "master_survey_vendor", ("vendor_name",), ("vendor_name",)),
        Lookup("zone_id", "master_zone", ("zone_code", "source_system"), ("zone_code", "source")),
    ),
)
