"""Reads and writes CSVs on local disk or S3 (all columns as strings)."""

import io
import os

import pandas as pd

from dhms_export.writer import _s3, is_s3


def _split_s3(path: str) -> tuple[str, str]:
    bucket, key = path[len("s3://"):].split("/", 1)
    return bucket, key


def read_csv(path: str) -> pd.DataFrame:
    # dtype=str + keep_default_na=False: empty cells stay "" instead of NaN,
    # and nothing gets silently converted (e.g. phone numbers to floats)
    opts = dict(dtype=str, keep_default_na=False)
    if is_s3(path):
        bucket, key = _split_s3(path)
        body = _s3().get_object(Bucket=bucket, Key=key)["Body"].read()
        return pd.read_csv(io.BytesIO(body), **opts)
    return pd.read_csv(path, **opts)


def write_csv(df: pd.DataFrame, path: str) -> None:
    data = df.to_csv(index=False).encode("utf-8")
    if is_s3(path):
        bucket, key = _split_s3(path)
        _s3().put_object(Bucket=bucket, Key=key, Body=data)
    else:
        os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
        with open(path, "wb") as f:
            f.write(data)
