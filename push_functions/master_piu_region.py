"""master_piu_region: push piu_id, region_id.

Raw/master_piu_region.csv has piu_name, region_name:
  piu_id    <- Latest/master_piu.csv          matched on piu_name
  region_id <- Latest/master_region_zone.csv  matched on region_name
A PIU can be in several regions (e.g. Palanpur); existing rows match on both ids.
If a region_name exists for several region types, those rows are reported as
unmatched ("matches several rows") and not pushed.
"""

from .mapping import Lookup, MappingTable

MASTER_PIU_REGION = MappingTable(
    table="master_piu_region",
    lookups=(
        Lookup("piu_id", "master_piu", ("piu_name",), ("piu_name",)),
        Lookup("region_id", "master_region_zone", ("region_name",), ("region_name",)),
    ),
)
