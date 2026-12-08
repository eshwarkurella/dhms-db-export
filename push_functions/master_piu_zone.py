"""master_piu_zone: push piu_id, zone_id, source_system.

Raw/master_piu_zone.csv has piu_name, zone_code, source_system:
  piu_id        <- Latest/master_piu.csv   matched on piu_name
  zone_id       <- Latest/master_zone.csv  matched on zone_code + source
  source_system <- the matched master_zone row's source
A PIU can be in several zones of one source; existing rows match on all three.
"""

from .mapping import Lookup, MappingTable

MASTER_PIU_ZONE = MappingTable(
    table="master_piu_zone",
    lookups=(
        Lookup("piu_id", "master_piu", ("piu_name",), ("piu_name",)),
        Lookup("zone_id", "master_zone", ("zone_code", "source_system"), ("zone_code", "source"),
               copy=(("source_system", "source"),)),
    ),
)
