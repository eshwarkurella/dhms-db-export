"""master_survey_vendor_piu: push vendor_id, piu_id.

Raw/master_survey_vendor_piu.csv has vendor_name, piu_name:
  vendor_id <- Latest/master_survey_vendor.csv  matched on vendor_name
  piu_id    <- Latest/master_piu.csv            matched on piu_name
A vendor covers many PIUs and a PIU has many vendors; existing rows match on both ids.
If a vendor_name exists for several survey systems, those rows are reported as
unmatched ("matches several rows") and not pushed.
"""

from .mapping import Lookup, MappingTable

MASTER_SURVEY_VENDOR_PIU = MappingTable(
    table="master_survey_vendor_piu",
    lookups=(
        Lookup("vendor_id", "master_survey_vendor", ("vendor_name",), ("vendor_name",)),
        Lookup("piu_id", "master_piu", ("piu_name",), ("piu_name",)),
    ),
)
