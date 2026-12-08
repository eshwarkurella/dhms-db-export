"""Push rows with push_flag = 1 from the Raw CSVs into the master tables.

Dry run is the default: the INSERT runs inside a transaction and is rolled back.

    python push_master_tables.py                          # dry run, all tables
    python push_master_tables.py --table master_ae_ie     # dry run, one table
    python push_master_tables.py --execute                # really insert
    python push_master_tables.py --table master_ae_ie --source final_updated_with-push_flag/master_ae_ie.csv

Default source per table is <OUTPUT_DIR>/Raw/<table>.csv, e.g.
s3://dhms-new-stgae/DHMS/DIC/PROD/Raw/master_ae_ie.csv
"""

import argparse
import logging

from dhms_export.config import load_config
from dhms_export.db import get_engine
from push_functions import PUSHERS
from push_functions.source import read_csv

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
log = logging.getLogger("push_master_tables")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--table", action="append", choices=sorted(PUSHERS),
                        help="Table to push; repeat for several. Default: all.")
    parser.add_argument("--source", help="CSV path (local or s3://), only with a single "
                        "--table. Default: <OUTPUT_DIR>/Raw/<table>.csv")
    parser.add_argument("--execute", action="store_true",
                        help="Commit the inserts. Without this flag it is a dry run.")
    args = parser.parse_args()

    tables = args.table or sorted(PUSHERS)
    if args.source and len(tables) != 1:
        parser.error("--source needs exactly one --table")

    cfg = load_config()
    mode = "EXECUTE" if args.execute else "DRY RUN"
    log.info("Mode: %s | tables: %s", mode, ", ".join(tables))

    engine = get_engine(cfg)
    failed = []
    try:
        for table in tables:
            pusher = PUSHERS[table]
            source = args.source or f"{cfg.output_dir}/Raw/{table}.csv"
            log.info("---- %s <- %s", table, source)
            try:
                rows = pusher.prepare_rows(read_csv(source))
                if rows:
                    pusher.push(engine, rows, cfg.db_schema, dry_run=not args.execute)
                else:
                    log.info("Nothing to push.")
            except Exception as e:
                log.error("%s FAILED: %s", table, e)
                failed.append(table)
    finally:
        engine.dispose()

    if failed:
        raise SystemExit(f"Push failed for: {', '.join(failed)}")


if __name__ == "__main__":
    main()
