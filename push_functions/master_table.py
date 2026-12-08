"""Generic push for a master table: rows with push_flag = 1 from a Raw CSV."""

import logging
from dataclasses import dataclass

import pandas as pd
from sqlalchemy import MetaData, Table, insert, select
from sqlalchemy.engine import Engine

log = logging.getLogger(__name__)


def normalize_name(name: str) -> str:
    """Key used to compare names: trimmed, single-spaced, case-insensitive."""
    return " ".join(str(name).split()).casefold()


@dataclass(frozen=True)
class MasterTable:
    table: str           # DB table name, also the Raw CSV name
    name_column: str     # required column, used to skip names already in the DB
    columns: list[str]   # CSV columns to insert (name_column included)
    # is_active is always inserted as True

    def prepare_rows(self, df: pd.DataFrame) -> list[dict]:
        """Keep push_flag = 1 rows and build the dicts to insert."""
        missing = [c for c in self.columns + ["push_flag"] if c not in df.columns]
        if missing:
            raise ValueError(f"Source CSV is missing columns: {missing}")

        flagged = df[pd.to_numeric(df["push_flag"], errors="coerce") == 1]
        log.info("Source rows: %d, with push_flag=1: %d", len(df), len(flagged))

        rows, seen = [], set()
        for rec in flagged[self.columns].to_dict("records"):
            # trim text; empty cells become NULL
            row = {c: (" ".join(str(v).split()) or None) for c, v in rec.items()}
            name = row[self.name_column]
            if not name:
                log.warning("Skipping row with empty %s: %s", self.name_column, rec)
                continue
            key = normalize_name(name)
            if key in seen:
                log.warning("Skipping duplicate name in source: %s", name)
                continue
            seen.add(key)
            row["is_active"] = True
            rows.append(row)
        return rows

    def push(self, engine: Engine, rows: list[dict], schema: str, dry_run: bool = True) -> int:
        """Insert rows whose name is not already in the table.

        Runs inside one transaction. With dry_run=True the INSERT really runs
        (so type/constraint errors show up) and is then rolled back.
        Returns the number of rows inserted (or that would be inserted).
        """
        table = Table(self.table, MetaData(), schema=schema, autoload_with=engine)
        name_col = table.c[self.name_column]

        with engine.connect() as conn:
            trans = conn.begin()
            try:
                existing = {
                    normalize_name(n)
                    for n in conn.execute(select(name_col)).scalars()
                    if n is not None
                }
                to_insert = []
                for r in rows:
                    if normalize_name(r[self.name_column]) in existing:
                        log.info("  exists  | %s", r[self.name_column])
                    else:
                        log.info("  insert  | %s", r[self.name_column])
                        to_insert.append(r)
                log.info("Already in %s.%s (skipped): %d",
                         schema, self.table, len(rows) - len(to_insert))

                if to_insert:
                    conn.execute(insert(table), to_insert)

                if dry_run:
                    trans.rollback()
                    log.info("DRY RUN: %d rows would be inserted. Rolled back, nothing saved.",
                             len(to_insert))
                else:
                    trans.commit()
                    log.info("Committed: %d rows inserted into %s.%s",
                             len(to_insert), schema, self.table)
                return len(to_insert)
            except Exception:
                trans.rollback()
                raise
