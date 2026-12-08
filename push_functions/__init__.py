"""Functions that push curated data from S3 (Raw) back into the database.

Master tables (push_master_tables.py): each is a MasterTable (master_table.py)
with its own module, registered in PUSHERS.

Mapping tables (push_mapping_tables.py): each module exposes
    TABLE, build(base_dir), temp_path(base_dir), prepare_rows(df), push(...)
and is registered in MAPPERS.
"""

from . import master_piu_zone
from .master_ae_ie import MASTER_AE_IE
from .master_contractor import MASTER_CONTRACTOR
from .master_piu import MASTER_PIU
from .master_region_zone import MASTER_REGION_ZONE
from .master_state import MASTER_STATE
from .master_zone import MASTER_ZONE

PUSHERS = {
    p.table: p
    for p in (MASTER_AE_IE, MASTER_CONTRACTOR, MASTER_ZONE, MASTER_PIU, MASTER_STATE,
              MASTER_REGION_ZONE)
}

MAPPERS = {
    m.TABLE: m
    for m in (master_piu_zone,)
}
