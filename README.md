# DHMS DB Export

Exports Postgres tables into a date-partitioned folder plus a `Latest` folder,
either on local disk or in S3.

```
DHMS/
├── year=2026/month=11/day=15/
│   ├── udm_defect_reference.csv
│   └── ...
└── Latest/
    ├── udm_defect_reference.csv
    └── ...
```

## Run locally

```bash
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
# In .env: set OUTPUT_DIR=DHMS, leave DB_SECRET_NAME empty, fill DB_PASSWORD
python main.py
```

## Run on EC2 (writing to S3)

### 1. AWS setup (once)

1. **Secret:** store the DB password in Secrets Manager (e.g. name `dhms/staging/db`).
   If RDS already manages the password, use that secret's name instead.
2. **IAM role:** create a role for EC2 with the policy in `deploy/iam-policy.json`
   (replace bucket name and account ID) and attach it to the instance.
   No AWS access keys are needed on the server.
3. **Network:** the RDS security group must allow inbound port 5432 from the
   EC2 instance's security group. EC2 and RDS should be in the same VPC.

### 2. Install on the instance

```bash
sudo dnf install -y python3.11 python3.11-pip git   # Amazon Linux 2023
# Ubuntu: sudo apt install -y python3-venv python3-pip git

git clone <your-repo-url> dhms-db-export
cd dhms-db-export
python3.11 -m venv venv
venv/bin/pip install -r requirements.txt

cp .env.example .env
nano .env            # set OUTPUT_DIR=s3://<bucket>/DHMS and DB_SECRET_NAME
chmod 600 .env
```

### 3. Test once by hand

```bash
./deploy/run.sh
tail -n 50 logs/export_$(date +%F).log
aws s3 ls s3://<bucket>/DHMS/Latest/
```

### 4. Schedule with cron

```bash
crontab -e
```

Add (runs daily at 01:00 server time; EC2 defaults to UTC):

```
0 1 * * * /home/ec2-user/dhms-db-export/deploy/run.sh
```

## Push curated data back to the DB

`push_master_tables.py` reads `<OUTPUT_DIR>/Raw/<table>.csv` and inserts the rows
with `push_flag = 1` into the master table. The shared logic is in
`push_functions/master_table.py`; each table is a small module in `push_functions/`
registered in `push_functions/__init__.py`.

| Table               | Columns pushed (plus `is_active = True` unless noted)                             |
|---------------------|------------------------------------------------------------------------------------|
| `master_ae_ie`      | `ae_ie_name`, `ae_ie_email`, `ae_ie_address`, `ae_ie_phone`                        |
| `master_contractor` | `contractor_name`, `contractor_email`, `contractor_address`, `contractor_phone`    |
| `master_zone`       | `zone_code`, `zone_name`, `source` (existing rows matched on `zone_name`)          |
| `master_piu`        | `piu_name`, `piu_email`, `piu_address`, `piu_contact_no`                           |
| `master_state`      | `state_name`                                                                       |
| `master_region_zone`| `region_name`, `region_email`, `region_address`, `region_type`, `region_contact_no` (existing rows matched on `region_name` + `region_type`) |
| `master_survey_vendor` | `vendor_name`, `vendor_code`, `survey_system`, `vendor_type`, `zone_code`, `lane_km` — **no `is_active`** (table has none); existing rows matched on `vendor_name` + `survey_system` |
| `master_upc_project` | 36 project columns incl. the mapped ids (`region_id`, `piu_id`, `state_id`, `contractor_id`, `ae_ie_id`, `nsv/dams/das_zone_id`), see `push_functions/master_upc_project.py` — **no `is_active` / `is_clean_data`**; existing rows matched on `upc`. Source file is built by `project_master_updation/master_upc_project_mapping.ipynb` |
| `wfm_survey_schedule` | every Raw column except `id`, `created_at`, `updated_at`, `is_active`, `push_flag`, `survey_no` (see `push_functions/wfm_survey_schedule.py`) — **no `is_active`**; existing rows matched on `upc` + `survey_cycle` + `survey_phase`; Raw dates DD-MM-YYYY → YYYY-MM-DD |

Names already in the table (case/space-insensitive) are skipped, so re-running is safe.

**Dry run is the default**: the INSERT runs in a transaction and is rolled back,
so constraint errors show up without saving anything.

```bash
venv/bin/python push_master_tables.py                          # dry run, all tables
venv/bin/python push_master_tables.py --table master_ae_ie     # dry run, one table
venv/bin/python push_master_tables.py --execute                # commit
venv/bin/python push_master_tables.py --table master_ae_ie --source path/or/s3/uri.csv
```

### Mapping tables

`push_mapping_tables.py` handles tables that reference master ids. It runs in three steps:

| Step      | What it does                                                                     |
|-----------|----------------------------------------------------------------------------------|
| `build`   | Reads `Raw/<table>.csv`, looks up ids in `Latest/` master exports, writes `Raw/temp/<table>.csv` (same columns and order as `Latest/<table>.csv`, i.e. the DB table; columns not mapped such as `id`, `created_at` are left empty) |
| `dry-run` | Inserts from `Raw/temp/<table>.csv` in a transaction, then rolls back            |
| `push`    | Inserts from `Raw/temp/<table>.csv` and commits                                  |

| Table             | Lookups                                                                      | Columns pushed                          |
|-------------------|------------------------------------------------------------------------------|-----------------------------------------|
| `master_piu_zone` | `piu_name` → `master_piu.id`; `zone_code` + `source_system` → `master_zone.id` | `piu_id`, `zone_id`, `source_system` |
| `master_piu_region` | `piu_name` → `master_piu.id`; `region_name` → `master_region_zone.id`     | `piu_id`, `region_id`                |
| `master_region_zone_state` | `region_name` → `master_region_zone.id`; `state_name` → `master_state.id` | `region_id`, `state_id`       |
| `master_region_zone_mapping` | `region_name` → `master_region_zone.id`; `zone_code` + `source_system` → `master_zone.id` | `region_id`, `zone_id`, `source_system` |
| `master_state_zone` | `state_name` → `master_state.id`; `zone_code` + `source_system` → `master_zone.id` | `state_id`, `zone_id`, `source_system` |
| `master_survey_vendor_piu` | `vendor_name` → `master_survey_vendor.id`; `piu_name` → `master_piu.id` | `vendor_id`, `piu_id`          |
| `master_survey_vendor_ro` | `vendor_name` → `master_survey_vendor.id`; `region_name` → `master_region_zone.id` | `vendor_id`, `region_id` |
| `master_survey_vendor_zone` | `vendor_name` → `master_survey_vendor.id`; `zone_code` + `source_system` → `master_zone.id` (lookup only, not pushed) | `vendor_id`, `zone_id` |
| `master_project_state` | `upc` → `master_upc_project.id`; `state_name` → `master_state.id` | `project_id`, `state_id` |
| `master_survey_vendor_upc` | `vendor_name` → `master_survey_vendor.id`; `upc` → `master_upc_project.id` | `vendor_id`, `upc_project_id`, `upc`, `contract_start_date`, `contract_end_date` (Raw dates DD-MM-YYYY → YYYY-MM-DD; existing rows matched on vendor + project only) |

Each mapping table is a `MappingTable` (`push_functions/mapping.py`) configured with
its `Lookup`s in its own module, and registered in `MAPPERS` in `push_functions/__init__.py`.

Rows whose name/code cannot be found (or match more than one row) are listed in the
`build` output as `unmatched | ... | reason` and are not pushed. Existing rows are matched on all pushed columns.

`build` uses `Latest/`, so after pushing new master rows refresh it first (`python main.py`).

```bash
venv/bin/python push_mapping_tables.py build   --table master_piu_zone
venv/bin/python push_mapping_tables.py dry-run --table master_piu_zone
venv/bin/python push_mapping_tables.py push    --table master_piu_zone
```

The EC2 role needs `s3:GetObject` on the `Raw/` and `Latest/` prefixes (see `deploy/iam-policy.json`)
and the DB user needs `INSERT` on the table.

## Configuration (`.env`)

| Variable         | Description                                                    |
|------------------|----------------------------------------------------------------|
| `DB_TABLES`      | Comma-separated list of tables, on one line                    |
| `DB_HOST`        | Postgres host                                                  |
| `DB_PORT`        | Postgres port (default 5432)                                   |
| `DB_NAME`        | Database name                                                  |
| `DB_USER`        | Database user                                                  |
| `DB_SCHEMA`      | Schema (default `public`)                                      |
| `DB_SECRET_NAME` | Secrets Manager secret holding the password (used on EC2)      |
| `DB_PASSWORD`    | Plain password, only used when `DB_SECRET_NAME` is empty       |
| `AWS_REGION`     | Region for Secrets Manager (default `ap-south-1`)              |
| `OUTPUT_DIR`     | `DHMS` for local disk or `s3://bucket/DHMS` for S3             |
| `OUTPUT_FORMAT`  | `csv` or `parquet`                                             |

## Project layout

```
dhms-db-export/
├── main.py
├── dhms_export/
│   ├── config.py      # reads .env, fetches password from Secrets Manager
│   ├── db.py          # DB connection + table read
│   └── writer.py      # builds paths, writes to local disk or S3
├── deploy/
│   ├── run.sh         # cron wrapper with daily log files
│   └── iam-policy.json
├── requirements.txt
├── .env.example
└── .gitignore
```
