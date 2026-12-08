"""master_survey_vendor_ro: push vendor_id, region_id.

Raw/master_survey_vendor_ro.csv has vendor_name, region_name:
  vendor_id <- Latest/master_survey_vendor.csv  matched on vendor_name
  region_id <- Latest/master_region_zone.csv    matched on region_name
A vendor covers many regions and a region has many vendors; existing rows match
on both ids. If a vendor_name or region_name exists more than once in its master
(e.g. for several survey systems / region types), those rows are reported as
unmatched ("matches several rows") and not pushed.
"""

from .mapping import Lookup, MappingTable

MASTER_SURVEY_VENDOR_RO = MappingTable(
    table="master_survey_vendor_ro",
    lookups=(
        Lookup("vendor_id", "master_survey_vendor", ("vendor_name",), ("vendor_name",)),
        Lookup("region_id", "master_region_zone", ("region_name",), ("region_name",)),
    ),
)
