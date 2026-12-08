"""Functions that push curated data from S3 (Raw) back into the database.

Each master table has its own module exposing:
    TABLE                                   table name
    prepare_rows(df) -> list[dict]          filter push_flag = 1, pick columns
    push(engine, rows, schema, dry_run)     insert (rolled back when dry_run)

To add a table, write its module and register it in PUSHERS below.
"""

from . import master_ae_ie

PUSHERS = {
    master_ae_ie.TABLE: master_ae_ie,
}
