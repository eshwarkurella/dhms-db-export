"""Helpers for mapping tables: look up ids in the Latest master exports."""

import pandas as pd

from .master_table import normalize_name


def to_int(value) -> int:
    """'12' or '12.0' -> 12."""
    s = str(value).strip()
    try:
        return int(s)
    except ValueError:
        return int(float(s))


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
