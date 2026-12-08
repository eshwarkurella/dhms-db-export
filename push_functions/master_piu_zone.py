"""master_piu_zone: map PIU names and zone codes to ids, then push.

build: Raw/master_piu_zone.csv (piu_name, zone_code, source_system, push_flag)
       + Latest/master_piu.csv  (piu_name -> id)
       + Latest/master_zone.csv (zone_code + source -> id, source)
       -> Raw/temp/master_piu_zone.csv           same columns, same order as
                                                 Latest/master_piu_zone.csv (the DB table);
                                                 piu_id, zone_id, source_system filled,
                                                 the rest (id, created_at, ...) left empty
       -> Raw/temp/master_piu_zone_unmatched.csv (rows that could not be mapped, with reason)
       Each mapped row is also logged with its piu_name and zone_code for checking.
push:  inserts piu_id, zone_id, source_system from the temp file. A PIU can be in
       several zones of one source, so existing rows are matched on all three.
"""

import logging

import pandas as pd
from sqlalchemy.engine import Engine

from .db_insert import insert_new
from .mapping import build_lookup, find, id_key, latest_columns, to_id
from .master_table import flagged_rows, normalize_name
from .source import read_csv, write_csv

log = logging.getLogger(__name__)

TABLE = "master_piu_zone"
PUSH_COLUMNS = ["piu_id", "zone_id", "source_system"]


def build(base_dir: str) -> tuple[str, int, int]:
    """Create the temp file. Returns (temp path, mapped rows, unmatched rows)."""
    raw_path = f"{base_dir}/Raw/{TABLE}.csv"
    piu_path = f"{base_dir}/Latest/master_piu.csv"
    zone_path = f"{base_dir}/Latest/master_zone.csv"
    layout_path = f"{base_dir}/Latest/{TABLE}.csv"
    out_path = temp_path(base_dir)
    bad_path = f"{base_dir}/Raw/temp/{TABLE}_unmatched.csv"
    log.info("Reading %s, %s, %s, %s", raw_path, piu_path, zone_path, layout_path)

    # the temp file gets exactly the DB table's columns, in the same order
    db_columns = latest_columns(layout_path, PUSH_COLUMNS)
    log.info("Temp file columns (from Latest): %s", ", ".join(db_columns))

    raw = read_csv(raw_path)
    missing = [c for c in ["piu_name", "zone_code", "source_system"] if c not in raw.columns]
    if missing:
        raise ValueError(f"Source CSV is missing columns: {missing}")

    piu_lk, piu_amb = build_lookup(read_csv(piu_path), ["piu_name"])
    zone_lk, zone_amb = build_lookup(read_csv(zone_path), ["zone_code", "source"])

    mapped, unmatched, seen = [], [], set()
    for rec in flagged_rows(raw).to_dict("records"):
        piu, piu_err = find(piu_lk, piu_amb, [rec["piu_name"]], "piu_name")
        zone, zone_err = find(zone_lk, zone_amb,
                              [rec["zone_code"], rec["source_system"]], "zone_code+source")
        errors = [e for e in (piu_err, zone_err) if e]
        if errors:
            unmatched.append({"piu_name": rec["piu_name"], "zone_code": rec["zone_code"],
                              "source_system": rec["source_system"],
                              "reason": "; ".join(errors)})
            continue

        row = {
            "piu_id": to_id(piu["id"]),
            "zone_id": to_id(zone["id"]),
            "source_system": zone["source"].strip(),   # spelling as in master_zone
        }
        k = _key(row)
        if k in seen:
            log.warning("Skipping duplicate in source: %s | %s | %s",
                        rec["piu_name"], rec["zone_code"], rec["source_system"])
            continue
        seen.add(k)
        log.info("  mapped    | %s | %s | %s -> piu_id=%s zone_id=%s",
                 piu["piu_name"], zone["zone_code"], row["source_system"],
                 row["piu_id"], row["zone_id"])
        mapped.append(row)

    # columns not filled here (id, created_at, ...) stay empty; the DB fills them
    out = pd.DataFrame(mapped, columns=PUSH_COLUMNS).reindex(columns=db_columns)
    bad = pd.DataFrame(unmatched, columns=["piu_name", "zone_code", "source_system", "reason"])
    write_csv(out, out_path)
    write_csv(bad, bad_path)  # always written, so an old file never lingers

    log.info("Mapped: %d rows -> %s", len(out), out_path)
    if len(bad):
        log.warning("Unmatched: %d rows (NOT pushed) -> %s", len(bad), bad_path)
        for r in unmatched:
            log.warning("  unmatched | %s | %s | %s | %s",
                        r["piu_name"], r["zone_code"], r["source_system"], r["reason"])
    else:
        log.info("Unmatched: 0")
    return out_path, len(out), len(bad)


def temp_path(base_dir: str) -> str:
    return f"{base_dir}/Raw/temp/{TABLE}.csv"


def prepare_rows(df: pd.DataFrame) -> list[dict]:
    """Rows from the temp file, typed for insert."""
    missing = [c for c in PUSH_COLUMNS if c not in df.columns]
    if missing:
        raise ValueError(f"Temp CSV is missing columns: {missing}. Run the build step first.")
    return [
        {"piu_id": to_id(r["piu_id"]), "zone_id": to_id(r["zone_id"]),
         "source_system": r["source_system"].strip()}
        for r in df.to_dict("records")
    ]


def _key(r: dict):
    if any(r[c] is None for c in PUSH_COLUMNS):
        return None
    return (id_key(r["piu_id"]), id_key(r["zone_id"]), normalize_name(r["source_system"]))


def push(engine: Engine, rows: list[dict], schema: str, dry_run: bool = True) -> int:
    return insert_new(
        engine, schema, TABLE, rows,
        key_columns=PUSH_COLUMNS,
        key=_key,
        label=lambda r: f"piu_id={r['piu_id']} zone_id={r['zone_id']} {r['source_system']}",
        dry_run=dry_run,
    )
