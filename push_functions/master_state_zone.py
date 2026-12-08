"""master_state_zone: push state_id, zone_id, source_system.

Raw/master_state_zone.csv has state_name, zone_code, source_system:
  state_id      <- Latest/master_state.csv  matched on state_name
  zone_id       <- Latest/master_zone.csv   matched on zone_code + source
  source_system <- the matched master_zone row's source
A state can be in several zones of one source; existing rows match on all three.
"""

from .mapping import Lookup, MappingTable

MASTER_STATE_ZONE = MappingTable(
    table="master_state_zone",
    lookups=(
        Lookup("state_id", "master_state", ("state_name",), ("state_name",)),
        Lookup("zone_id", "master_zone", ("zone_code", "source_system"), ("zone_code", "source"),
               copy=(("source_system", "source"),)),
    ),
)
