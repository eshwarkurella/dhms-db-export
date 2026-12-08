"""master_project_state: push project_id, state_id.

Raw/master_project_state.csv has upc, state_name:
  project_id <- Latest/master_upc_project.csv  matched on upc
  state_id   <- Latest/master_state.csv        matched on state_name
A project can be in several states (e.g. N/08035/04017/UK); existing rows match on both ids.
"""

from .mapping import Lookup, MappingTable

MASTER_PROJECT_STATE = MappingTable(
    table="master_project_state",
    lookups=(
        Lookup("project_id", "master_upc_project", ("upc",), ("upc",)),
        Lookup("state_id", "master_state", ("state_name",), ("state_name",)),
    ),
)
