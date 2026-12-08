"""Helpers for mapping tables: look up ids in the Latest master exports."""

import pandas as pd

from .master_table import normalize_name


def to_id(value) -> str:
    """Id as text (works for UUID and integer ids); converted to the DB type on insert."""
    s = str(value).strip()
    if not s:
        raise ValueError("empty id in reference CSV")
    return s


def id_key(value) -> str:
    """Comparison key for an id, from a CSV string or a DB value (UUID/int)."""
    return str(value).strip().casefold()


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
