"""Push new AE/IE records (push_flag = 1) from the Raw CSV into master_ae_ie."""

import logging

import pandas as pd
from sqlalchemy import MetaData, Table, insert, select
from sqlalchemy.engine import Engine

log = logging.getLogger(__name__)

TABLE = "master_ae_ie"
PUSH_COLUMNS = ["ae_ie_name", "ae_ie_email", "ae_ie_address", "ae_ie_phone"]


def normalize_name(name: str) -> str:
    """Key used to compare names: trimmed, single-spaced, case-insensitive."""
    return " ".join(str(name).split()).casefold()


def prepare_rows(df: pd.DataFrame) -> list[dict]:
    """Keep push_flag = 1 rows and build the dicts to insert."""
    missing = [c for c in PUSH_COLUMNS + ["push_flag"] if c not in df.columns]
    if missing:
        raise ValueError(f"Source CSV is missing columns: {missing}")

    flagged = df[pd.to_numeric(df["push_flag"], errors="coerce") == 1]
    log.info("Source rows: %d, with push_flag=1: %d", len(df), len(flagged))

    rows, seen = [], set()
    for rec in flagged[PUSH_COLUMNS].to_dict("records"):
        # trim text; empty cells become NULL
        row = {c: (" ".join(str(v).split()) or None) for c, v in rec.items()}
        if not row["ae_ie_name"]:
            log.warning("Skipping row with empty ae_ie_name: %s", rec)
            continue
        key = normalize_name(row["ae_ie_name"])
        if key in seen:
            log.warning("Skipping duplicate name in source: %s", row["ae_ie_name"])
            continue
        seen.add(key)
        row["is_active"] = True
        rows.append(row)
    return rows


def push(engine: Engine, rows: list[dict], schema: str, dry_run: bool = True) -> int:
    """Insert rows whose name is not already in the table.

    Runs inside one transaction. With dry_run=True the INSERT really runs
    (so type/constraint errors show up) and is then rolled back.
    Returns the number of rows inserted (or that would be inserted).
    """
    table = Table(TABLE, MetaData(), schema=schema, autoload_with=engine)

    with engine.connect() as conn:
        trans = conn.begin()
        try:
            existing = {
                normalize_name(n)
                for n in conn.execute(select(table.c.ae_ie_name)).scalars()
                if n is not None
            }
            to_insert = [r for r in rows if normalize_name(r["ae_ie_name"]) not in existing]
            skipped = len(rows) - len(to_insert)
            log.info("Already in %s.%s (skipped): %d", schema, TABLE, skipped)
            for r in rows:
                if normalize_name(r["ae_ie_name"]) in existing:
                    log.info("  exists  | %s", r["ae_ie_name"])
            for r in to_insert:
                log.info("  insert  | %s", r["ae_ie_name"])

            if to_insert:
                conn.execute(insert(table), to_insert)

            if dry_run:
                trans.rollback()
                log.info("DRY RUN: %d rows would be inserted. Rolled back, nothing saved.",
                         len(to_insert))
            else:
                trans.commit()
                log.info("Committed: %d rows inserted into %s.%s", len(to_insert), schema, TABLE)
            return len(to_insert)
        except Exception:
            trans.rollback()
            raise
