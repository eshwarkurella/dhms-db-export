"""Generic mapping table: look up ids in the Latest master exports, then push.

build: Raw/<table>.csv (names/codes + push_flag)
       + Latest/<ref>.csv for each lookup (names/codes -> id)
       -> Raw/temp/<table>.csv   same columns, same order as Latest/<table>.csv
                                 (the DB table); looked-up columns filled, the rest
                                 (id, created_at, ...) left empty for the DB to fill
       Each row is logged: "mapped" with its ids, or "unmatched" with the reason
       (unmatched rows are not written and not pushed).
push:  inserts the looked-up columns (plus any extra_columns) from the temp file.
       Existing rows are matched on the looked-up columns.
"""

import datetime as dt
import logging
from dataclasses import dataclass

import pandas as pd
from sqlalchemy.engine import Engine

from .db_insert import insert_new
from .master_table import flagged_rows, normalize_name
from .source import read_csv, write_csv

log = logging.getLogger(__name__)


def to_id(value) -> str:
    """Id as text (works for UUID and integer ids); converted to the DB type on insert."""
    s = str(value).strip()
    if not s:
        raise ValueError("empty id in reference CSV")
    return s


def latest_columns(path: str, required: list[str]) -> list[str]:
    """Column names (in order) of a table's Latest export, i.e. the DB table layout."""
    try:
        columns = list(read_csv(path).columns)
    except Exception as e:
        raise ValueError(f"Cannot read table layout from {path}: {e}") from e
    missing = [c for c in required if c not in columns]
    if missing:
        raise ValueError(f"{path} has no column(s) {missing}; columns are {columns}")
    return columns


def build_lookup(ref: pd.DataFrame, key_cols: list[str]) -> tuple[dict, set]:
    """Map normalized key -> reference row.

    Returns (lookup, ambiguous): keys matching more than one row go to
    ambiguous instead of lookup, so they are never silently picked.
    """
    missing = [c for c in key_cols + ["id"] if c not in ref.columns]
    if missing:
        raise ValueError(f"Reference CSV is missing columns: {missing}")

    lookup, ambiguous = {}, set()
    for rec in ref.to_dict("records"):
        k = tuple(normalize_name(rec[c]) for c in key_cols)
        if k in lookup:
            ambiguous.add(k)
        lookup[k] = rec
    for k in ambiguous:
        del lookup[k]
    return lookup, ambiguous


def find(lookup: dict, ambiguous: set, values: list, what: str) -> tuple[dict | None, str | None]:
    """Return (row, None) on a match, else (None, reason)."""
    k = tuple(normalize_name(v) for v in values)
    if k in ambiguous:
        return None, f"{what} {values} matches several rows"
    if k not in lookup:
        return None, f"{what} {values} not found"
    return lookup[k], None


@dataclass(frozen=True)
class Lookup:
    """How one id column is found.

    out_column  column written/pushed, e.g. "zone_id"
    ref_table   master table whose Latest export is searched, e.g. "master_zone"
    raw_columns columns in the Raw CSV, e.g. ("zone_code", "source_system")
    ref_columns matching columns in the master table, e.g. ("zone_code", "source")
    copy        extra (out_column, ref_column) pairs taken from the matched master
                row, e.g. (("source_system", "source"),)
    """
    out_column: str
    ref_table: str
    raw_columns: tuple[str, ...]
    ref_columns: tuple[str, ...]
    copy: tuple[tuple[str, str], ...] = ()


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


@dataclass(frozen=True)
class MappingTable:
    """lookups      id columns found in the Latest master exports
    extra_columns   Raw columns pushed as they are (empty -> NULL)
    dayfirst_dates  those of extra_columns holding DD-MM-YYYY dates; written to the
                    temp file as YYYY-MM-DD so they cannot be read month-first
    Existing rows are matched on the lookup columns only (not on extra_columns)."""
    table: str
    lookups: tuple[Lookup, ...]
    extra_columns: tuple[str, ...] = ()
    dayfirst_dates: tuple[str, ...] = ()

    @property
    def key_columns(self) -> list[str]:
        cols = []
        for lk in self.lookups:
            cols.append(lk.out_column)
            cols.extend(out for out, _ in lk.copy)
        return cols

    @property
    def push_columns(self) -> list[str]:
        return self.key_columns + list(self.extra_columns)

    def temp_path(self, base_dir: str) -> str:
        return f"{base_dir}/Raw/temp/{self.table}.csv"

    def _key(self, r: dict):
        """Comparison key for a new row or a DB row (UUID/int/text); None if incomplete."""
        if any(r[c] is None for c in self.key_columns):
            return None
        return tuple(normalize_name(str(r[c])) for c in self.key_columns)

    def _label(self, r: dict) -> str:
        return " ".join(f"{c}={r[c]}" for c in self.push_columns)

    def build(self, base_dir: str) -> tuple[str, int, int]:
        """Create the temp file. Returns (temp path, mapped rows, unmatched rows)."""
        raw_path = f"{base_dir}/Raw/{self.table}.csv"
        layout_path = f"{base_dir}/Latest/{self.table}.csv"
        out_path = self.temp_path(base_dir)
        ref_paths = {lk.ref_table: f"{base_dir}/Latest/{lk.ref_table}.csv" for lk in self.lookups}
        log.info("Reading %s, %s, %s", raw_path, ", ".join(ref_paths.values()), layout_path)

        # the temp file gets exactly the DB table's columns, in the same order
        db_columns = latest_columns(layout_path, self.push_columns)
        log.info("Temp file columns (from Latest): %s", ", ".join(db_columns))

        raw = read_csv(raw_path)
        raw_cols = [c for lk in self.lookups for c in lk.raw_columns]
        missing = [c for c in raw_cols + list(self.extra_columns) if c not in raw.columns]
        if missing:
            raise ValueError(f"Source CSV is missing columns: {missing}")

        tables = {t: read_csv(p) for t, p in ref_paths.items()}
        indexes = [build_lookup(tables[lk.ref_table], list(lk.ref_columns)) for lk in self.lookups]

        mapped, unmatched, seen = [], [], set()
        for rec in flagged_rows(raw).to_dict("records"):
            src = " | ".join(rec[c] for c in raw_cols)
            row, errors = {}, []
            for lk, (index, ambiguous) in zip(self.lookups, indexes):
                values = [rec[c] for c in lk.raw_columns]
                match, err = find(index, ambiguous, values,
                                  f"{'+'.join(lk.raw_columns)} in {lk.ref_table}")
                if err:
                    errors.append(err)
                    continue
                row[lk.out_column] = to_id(match["id"])
                for out, ref_col in lk.copy:
                    row[out] = match[ref_col].strip()
            for c in self.extra_columns:
                value = " ".join(rec[c].split())
                if value and c in self.dayfirst_dates:
                    try:
                        value = to_iso_date(value)
                    except ValueError as e:
                        errors.append(f"{c}: {e}")
                row[c] = value
            if errors:
                unmatched.append((src, "; ".join(errors)))
                continue

            k = self._key(row)
            if k in seen:
                log.warning("Skipping duplicate in source: %s", src)
                continue
            seen.add(k)
            log.info("  mapped    | %s -> %s", src, self._label(row))
            mapped.append(row)

        # columns not filled here (id, created_at, ...) stay empty; the DB fills them
        out = pd.DataFrame(mapped, columns=self.push_columns).reindex(columns=db_columns)
        write_csv(out, out_path)

        log.info("Mapped: %d rows -> %s", len(out), out_path)
        if unmatched:
            log.warning("Unmatched: %d rows (NOT pushed):", len(unmatched))
            for src, reason in unmatched:
                log.warning("  unmatched | %s | %s", src, reason)
        else:
            log.info("Unmatched: 0")
        return out_path, len(out), len(unmatched)

    def prepare_rows(self, df: pd.DataFrame) -> list[dict]:
        """Rows from the temp file (only the pushed columns)."""
        missing = [c for c in self.push_columns if c not in df.columns]
        if missing:
            raise ValueError(f"Temp CSV is missing columns: {missing}. Run the build step first.")
        # empty cells become NULL
        return [{c: (r[c].strip() or None) for c in self.push_columns} for r in df.to_dict("records")]

    def push(self, engine: Engine, rows: list[dict], schema: str, dry_run: bool = True) -> int:
        """Insert rows not already in the table; values are converted to the DB types."""
        return insert_new(
            engine, schema, self.table, rows,
            key_columns=self.key_columns,
            key=self._key,
            label=self._label,
            dry_run=dry_run,
        )
