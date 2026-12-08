"""master_region_zone_state: push region_id, state_id.

Raw/master_region_zone_state.csv has region_name, state_name:
  region_id <- Latest/master_region_zone.csv  matched on region_name
  state_id  <- Latest/master_state.csv        matched on state_name
A region can cover several states (e.g. Delhi); existing rows match on both ids.
If a region_name exists for several region types, those rows are reported as
unmatched ("matches several rows") and not pushed.
"""

from .mapping import Lookup, MappingTable

MASTER_REGION_ZONE_STATE = MappingTable(
    table="master_region_zone_state",
    lookups=(
        Lookup("region_id", "master_region_zone", ("region_name",), ("region_name",)),
        Lookup("state_id", "master_state", ("state_name",), ("state_name",)),
    ),
)
