"""wfm_survey_schedule: push every column of the Raw CSV except id, created_at,
updated_at, is_active and push_flag (empty cells become NULL).

One upc has several schedules (cycles / phases), so existing rows are matched on
upc + survey_cycle + survey_phase. Dates in the Raw file are DD-MM-YYYY and are
sent as YYYY-MM-DD so they are never read month-first. is_active is not set.
"""

from .master_table import MasterTable

WFM_SURVEY_SCHEDULE = MasterTable(
    table="wfm_survey_schedule",
    name_column="upc",
    columns=[
        "upc", "ucc", "package_id", "package_name", "source_system", "ro_id", "piu_id",
        "state_code", "nh_no", "survey_vendor_id", "scheduled_date", "rescheduled_date",
        "current_committed_date", "current_status", "scope_type_id", "created_by",
        "created_by_role", "updated_by", "project_id", "project_name", "mode",
        "lane_config", "length_km", "nsv_zone_id", "state_id", "survey_length_km",
        "lane_count", "lane_km", "holiday_warning", "holiday_name",
        "next_working_day_passed", "notes", "deleted_at", "deleted_by", "schedule_name",
        "input_method", "source_type_id", "survey_system_id", "status_id",
        "upload_batch_id", "original_scheduled_date", "reschedule_count", "is_locked",
        "locked_at", "dams_external_status", "dams_external_ref", "chainage_start_km",
        "chainage_end_km", "review_notes", "survey_cycle", "survey_phase",
        "implementing_authority", "survey_no", "actual_survey_date", "survey_machine_id",
        "dams_zone_id", "das_zone_id", "surveyed_lane_km",
    ],
    match_also=("survey_cycle", "survey_phase"),
    set_is_active=False,
    dayfirst_dates=("scheduled_date", "rescheduled_date", "current_committed_date",
                    "original_scheduled_date", "actual_survey_date"),
)
