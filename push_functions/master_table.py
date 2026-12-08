"""Generic push for a master table: rows with push_flag = 1 from a Raw CSV."""

import logging
from dataclasses import dataclass

import pandas as pd
from sqlalchemy.engine import Engine

from .db_insert import insert_new

log = logging.getLogger(__name__)


def normalize_name(name: str) -> str:
    """Key used to compare names: trimmed, single-spaced, case-insensitive."""
    return " ".join(str(name).split()).casefold()


def flagged_rows(df: pd.DataFrame) -> pd.DataFrame:
    """Rows with push_flag = 1."""
    if "push_flag" not in df.columns:
        raise ValueError("Source CSV has no push_flag column")
    flagged = df[pd.to_numeric(df["push_flag"], errors="coerce") == 1]
    log.info("Source rows: %d, with push_flag=1: %d", len(df), len(flagged))
    return flagged


@dataclass(frozen=True)
class MasterTable:
    table: str           # DB table name, also the Raw CSV name
    name_column: str     # required column, used to skip names already in the DB
    columns: list[str]   # CSV columns to insert (name_column included)
    # is_active is always inserted as True

    def prepare_rows(self, df: pd.DataFrame) -> list[dict]:
        """Keep push_flag = 1 rows and build the dicts to insert."""
        missing = [c for c in self.columns if c not in df.columns]
        if missing:
            raise ValueError(f"Source CSV is missing columns: {missing}")

        rows, seen = [], set()
        for rec in flagged_rows(df)[self.columns].to_dict("records"):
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
        """Insert rows whose name is not already in the table (see insert_new)."""
        col = self.name_column
        return insert_new(
            engine, schema, self.table, rows,
            key_columns=[col],
            key=lambda r: normalize_name(r[col]) if r[col] is not None else None,
            label=lambda r: r[col],
            dry_run=dry_run,
        )
