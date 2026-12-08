"""master_contractor: push name, email, address, phone with is_active = True."""

from .master_table import MasterTable

MASTER_CONTRACTOR = MasterTable(
    table="master_contractor",
    name_column="contractor_name",
    columns=["contractor_name", "contractor_email", "contractor_address", "contractor_phone"],
)
