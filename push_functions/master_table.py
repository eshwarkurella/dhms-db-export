"""Generic push for a master table: rows with push_flag = 1 from a Raw CSV."""

import datetime as dt
import logging
from dataclasses import dataclass

import pandas as pd
from sqlalchemy.engine import Engine

from .db_insert import insert_new

log = logging.getLogger(__name__)


def normalize_name(name: str) -> str:
    """Key used to compare names: trimmed, single-spaced, case-insensitive."""
    return " ".join(str(name).split()).casefold()


DATE_FORMATS = ("%d-%m-%Y", "%d/%m/%Y", "%Y-%m-%d")   # day first; ISO also accepted


def to_iso_date(value: str) -> str:
    """'09-12-2025' (DD-MM-YYYY) -> '2025-12-09'. Never guesses month-first."""
    s = value.strip()
    for fmt in DATE_FORMATS:
        try:
            return dt.datetime.strptime(s, fmt).date().isoformat()
        except ValueError:
            pass
    raise ValueError(f"date {value!r} is not DD-MM-YYYY")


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
    # extra columns that, together with name_column, identify an existing row
    # (e.g. region_type when one name can exist for several types)
    match_also: tuple[str, ...] = ()
    # insert is_active = True (turn off for tables without an is_active column)
    set_is_active: bool = True
    # columns holding DD-MM-YYYY dates; sent as YYYY-MM-DD so they are never read month-first
    dayfirst_dates: tuple[str, ...] = ()

    @property
    def key_columns(self) -> list[str]:
        return [self.name_column, *self.match_also]

    def _key(self, r: dict):
        """Comparison key for a new row or a DB row; None if the name is empty."""
        if r[self.name_column] is None:
            return None
        return tuple(normalize_name(r[c]) if r[c] is not None else "" for c in self.key_columns)

    def _label(self, r: dict) -> str:
        return " | ".join(str(r[c]) for c in self.key_columns)

    def prepare_rows(self, df: pd.DataFrame) -> list[dict]:
        """Keep push_flag = 1 rows and build the dicts to insert."""
        missing = [c for c in self.columns if c not in df.columns]
        if missing:
            raise ValueError(f"Source CSV is missing columns: {missing}")

        rows, seen = [], set()
        for rec in flagged_rows(df)[self.columns].to_dict("records"):
            # trim text; empty cells become NULL
            row = {c: (" ".join(str(v).split()) or None) for c, v in rec.items()}
            for c in self.dayfirst_dates:
                if row[c]:
                    row[c] = to_iso_date(row[c])
            name = row[self.name_column]
            if not name:
                log.warning("Skipping row with empty %s: %s", self.name_column, rec)
                continue
            key = self._key(row)
            if key in seen:
                log.warning("Skipping duplicate in source: %s", self._label(row))
                continue
            seen.add(key)
            if self.set_is_active:
                row["is_active"] = True
            rows.append(row)
        return rows

    def push(self, engine: Engine, rows: list[dict], schema: str, dry_run: bool = True) -> int:
        """Insert rows whose key is not already in the table (see insert_new)."""
        return insert_new(
            engine, schema, self.table, rows,
            key_columns=self.key_columns,
            key=self._key,
            label=self._label,
            dry_run=dry_run,
        )
