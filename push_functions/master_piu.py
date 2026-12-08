"""master_piu: push name, email, address, contact no with is_active = True."""

from .master_table import MasterTable

MASTER_PIU = MasterTable(
    table="master_piu",
    name_column="piu_name",
    columns=["piu_name", "piu_email", "piu_address", "piu_contact_no"],
)
