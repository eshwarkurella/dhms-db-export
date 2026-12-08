"""master_region_zone_mapping: push region_id, zone_id, source_system.

Raw/master_region_zone_mapping.csv has region_name, zone_code, source_system:
  region_id     <- Latest/master_region_zone.csv  matched on region_name
  zone_id       <- Latest/master_zone.csv         matched on zone_code + source
  source_system <- the matched master_zone row's source
A region can be in several zones of one source; existing rows match on all three.
"""

from .mapping import Lookup, MappingTable

MASTER_REGION_ZONE_MAPPING = MappingTable(
    table="master_region_zone_mapping",
    lookups=(
        Lookup("region_id", "master_region_zone", ("region_name",), ("region_name",)),
        Lookup("zone_id", "master_zone", ("zone_code", "source_system"), ("zone_code", "source"),
               copy=(("source_system", "source"),)),
    ),
)
