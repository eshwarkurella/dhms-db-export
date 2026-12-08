"""Build and push mapping tables (e.g. master_piu_zone).

Three steps, run in order:

    python push_mapping_tables.py build     # Raw + Latest ids -> Raw/temp/<table>.csv
    python push_mapping_tables.py dry-run   # INSERT from the temp file, then roll back
    python push_mapping_tables.py push      # INSERT from the temp file and commit

Add --table master_piu_zone to run one table (default: all mapping tables).
build reads ids from Latest/, so refresh Latest (python main.py) after pushing
new master rows, before building.
"""

import argparse
import logging

from dhms_export.config import load_config
from dhms_export.db import get_engine
from push_functions import MAPPERS
from push_functions.source import read_csv

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
log = logging.getLogger("push_mapping_tables")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("step", choices=["build", "dry-run", "push"])
    parser.add_argument("--table", action="append", choices=sorted(MAPPERS),
                        help="Table to process; repeat for several. Default: all.")
    args = parser.parse_args()

    tables = args.table or sorted(MAPPERS)
    cfg = load_config()
    log.info("Step: %s | tables: %s | base: %s", args.step.upper(), ", ".join(tables),
             cfg.output_dir)

    engine = get_engine(cfg) if args.step != "build" else None
    failed = []
    try:
        for table in tables:
            mapper = MAPPERS[table]
            log.info("---- %s", table)
            try:
                if args.step == "build":
                    mapper.build(cfg.output_dir)
                    continue
                source = mapper.temp_path(cfg.output_dir)
                log.info("Reading %s", source)
                rows = mapper.prepare_rows(read_csv(source))
                if rows:
                    mapper.push(engine, rows, cfg.db_schema, dry_run=args.step == "dry-run")
                else:
                    log.info("Nothing to push.")
            except Exception as e:
                log.error("%s FAILED: %s", table, e)
                failed.append(table)
    finally:
        if engine is not None:
            engine.dispose()

    if failed:
        raise SystemExit(f"{args.step} failed for: {', '.join(failed)}")


if __name__ == "__main__":
    main()
