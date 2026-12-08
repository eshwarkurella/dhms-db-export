"""master_upc_project: push project rows whose ids were mapped in the notebook
(project_master_updation/master_upc_project_mapping.ipynb).

Raw/master_upc_project.csv is master_upc_project_db_push.csv from that notebook:
the DB table's columns plus push_flag. Only the columns below are pushed;
is_active and is_clean_data are not. Existing rows are matched on upc.
"""

from .master_table import MasterTable

MASTER_UPC_PROJECT = MasterTable(
    table="master_upc_project",
    name_column="upc",
    columns=[
        "upc", "project_name", "project_type", "mode", "nh_number", "lane_config",
        "current_stage",
        "region_id", "piu_id", "state_id", "contractor_id", "ae_ie_id",
        "start_lat", "start_lng", "end_lat", "end_lng",
        "length_km", "awarded_cost_cr", "total_capital_cost_cr",
        "loa_date", "agreement_date", "appointment_date", "scheduled_completion_date",
        "likely_completion_date",
        "alternate_upcs",
        "ae_ie_contract_start_date", "ae_ie_contract_end_date",
        "contractor_contract_start_date", "contractor_contract_end_date",
        "implementing_authority", "lane_length_km",
        "nsv_zone_id", "dams_zone_id", "das_zone_id",
        "scheme", "completion_status",
    ],
    set_is_active=False,
)
