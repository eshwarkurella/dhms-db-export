"""Reads a CSV from local disk or S3 as all-string columns."""

import io

import pandas as pd

from dhms_export.writer import _s3, is_s3


def read_csv(path: str) -> pd.DataFrame:
    # dtype=str + keep_default_na=False: empty cells stay "" instead of NaN,
    # and nothing gets silently converted (e.g. phone numbers to floats)
    opts = dict(dtype=str, keep_default_na=False)
    if is_s3(path):
        bucket, key = path[len("s3://"):].split("/", 1)
        body = _s3().get_object(Bucket=bucket, Key=key)["Body"].read()
        return pd.read_csv(io.BytesIO(body), **opts)
    return pd.read_csv(path, **opts)
