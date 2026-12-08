"""Functions that push curated data from S3 (Raw) back into the database.

Master tables (push_master_tables.py): each is a MasterTable (master_table.py)
with its own module, registered in PUSHERS.

Mapping tables (push_mapping_tables.py): each is a MappingTable (mapping.py)
configured with its id lookups in its own module, registered in MAPPERS.
"""

from .master_ae_ie import MASTER_AE_IE
from .master_contractor import MASTER_CONTRACTOR
from .master_piu import MASTER_PIU
from .master_piu_region import MASTER_PIU_REGION
from .master_piu_zone import MASTER_PIU_ZONE
from .master_project_state import MASTER_PROJECT_STATE
from .master_region_zone import MASTER_REGION_ZONE
from .master_region_zone_mapping import MASTER_REGION_ZONE_MAPPING
from .master_region_zone_state import MASTER_REGION_ZONE_STATE
from .master_state import MASTER_STATE
from .master_state_zone import MASTER_STATE_ZONE
from .master_survey_vendor import MASTER_SURVEY_VENDOR
from .master_survey_vendor_piu import MASTER_SURVEY_VENDOR_PIU
from .master_survey_vendor_ro import MASTER_SURVEY_VENDOR_RO
from .master_survey_vendor_upc import MASTER_SURVEY_VENDOR_UPC
from .master_survey_vendor_zone import MASTER_SURVEY_VENDOR_ZONE
from .master_upc_project import MASTER_UPC_PROJECT
from .master_zone import MASTER_ZONE
from .wfm_survey_schedule import WFM_SURVEY_SCHEDULE

PUSHERS = {
    p.table: p
    for p in (MASTER_AE_IE, MASTER_CONTRACTOR, MASTER_ZONE, MASTER_PIU, MASTER_STATE,
              MASTER_REGION_ZONE, MASTER_SURVEY_VENDOR, MASTER_UPC_PROJECT,
              WFM_SURVEY_SCHEDULE)
}

MAPPERS = {
    m.table: m
    for m in (MASTER_PIU_ZONE, MASTER_PIU_REGION, MASTER_REGION_ZONE_STATE,
              MASTER_REGION_ZONE_MAPPING, MASTER_STATE_ZONE, MASTER_SURVEY_VENDOR_PIU,
              MASTER_SURVEY_VENDOR_RO, MASTER_SURVEY_VENDOR_ZONE, MASTER_PROJECT_STATE,
              MASTER_SURVEY_VENDOR_UPC)
}
