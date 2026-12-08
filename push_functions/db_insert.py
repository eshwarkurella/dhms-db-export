"""Insert rows that are not already in a table, with dry run (rollback)."""

import logging
import uuid
from decimal import Decimal
from typing import Callable, Hashable, Optional

from sqlalchemy import MetaData, Table, insert, select
from sqlalchemy.engine import Engine

log = logging.getLogger(__name__)

_CONVERTERS = {
    int: lambda v: int(Decimal(v)),
    float: float,
    Decimal: Decimal,
    uuid.UUID: uuid.UUID,
}


def _coerce(table: Table, rows: list[dict]) -> list[dict]:
    """Convert string values to the column's Python type where needed (int, UUID)."""
    converters = {}
    for col in rows[0]:
        try:
            py_type = table.c[col].type.python_type
        except NotImplementedError:
            continue
        if py_type in _CONVERTERS:
            converters[col] = _CONVERTERS[py_type]
    return [
        {c: (converters[c](v) if c in converters and isinstance(v, str) else v)
         for c, v in r.items()}
        for r in rows
    ]


def insert_new(
    engine: Engine,
    schema: str,
    table_name: str,
    rows: list[dict],
    key_columns: list[str],
    key: Callable[[dict], Optional[Hashable]],
    label: Callable[[dict], str],
    dry_run: bool = True,
) -> int:
    """Insert the rows whose key is not already in the table.

    key(row) builds the comparison key from key_columns; it is applied to both
    the new rows and the rows read from the DB (return None to ignore a DB row).
    Runs inside one transaction. With dry_run=True the INSERT really runs
    (so type/constraint errors show up) and is then rolled back.
    Returns the number of rows inserted (or that would be inserted).
    """
    table = Table(table_name, MetaData(), schema=schema, autoload_with=engine)

    with engine.connect() as conn:
        trans = conn.begin()
        try:
            existing_rows = conn.execute(select(*[table.c[c] for c in key_columns])).mappings()
            existing = {k for k in (key(dict(r)) for r in existing_rows) if k is not None}

            to_insert = []
            for r in rows:
                if key(r) in existing:
                    log.info("  exists  | %s", label(r))
                else:
                    log.info("  insert  | %s", label(r))
                    to_insert.append(r)
            log.info("Already in %s.%s (skipped): %d",
                     schema, table_name, len(rows) - len(to_insert))

            if to_insert:
                conn.execute(insert(table), _coerce(table, to_insert))

            if dry_run:
                trans.rollback()
                log.info("DRY RUN: %d rows would be inserted. Rolled back, nothing saved.",
                         len(to_insert))
            else:
                trans.commit()
                log.info("Committed: %d rows inserted into %s.%s",
                         len(to_insert), schema, table_name)
            return len(to_insert)
        except Exception:
            trans.rollback()
            raise
