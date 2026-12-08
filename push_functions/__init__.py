"""Functions that push curated data from S3 (Raw) back into the database.

Each master table is a MasterTable (see master_table.py) with its own module.
To add a table, create its module and register it in PUSHERS below.
"""

from .master_ae_ie import MASTER_AE_IE
from .master_contractor import MASTER_CONTRACTOR

PUSHERS = {p.table: p for p in (MASTER_AE_IE, MASTER_CONTRACTOR)}
