"""master_ae_ie: push name, email, address, phone with is_active = True."""

from .master_table import MasterTable

MASTER_AE_IE = MasterTable(
    table="master_ae_ie",
    name_column="ae_ie_name",
    columns=["ae_ie_name", "ae_ie_email", "ae_ie_address", "ae_ie_phone"],
)
