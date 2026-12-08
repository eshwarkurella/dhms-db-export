"""master_state: push state_name with is_active = True."""

from .master_table import MasterTable

MASTER_STATE = MasterTable(
    table="master_state",
    name_column="state_name",
    columns=["state_name"],
)
