"""Row hashing and personal-data hashing, identical in meaning to nb_ledger_utils.

* ``row_hash``: sha256 over every data column joined by ``||``, ``<null>`` for nulls. Lineage columns are
  never hashed, so the same record loaded twice hashes the same.
* ``hash_pii``: sha256 of the lower-cased, trimmed value; names and emails never leave Silver in clear text.
"""

from __future__ import annotations

import hashlib
from collections.abc import Iterable

import pandas as pd

LEDGER_COLS = {"_source_file", "_ingested_at", "_loaded_at", "_run_id", "_row_hash", "_schema_version"}
NULL = "<null>"


def _sha(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def hash_columns(df: pd.DataFrame, cols: Iterable[str]) -> pd.Series:
    """sha256 over the given columns of every row (nulls as ``<null>``)."""
    cols = list(cols)
    if df.empty:
        return pd.Series([], dtype="object", index=df.index)
    parts = df[cols].astype("object").where(df[cols].notna(), NULL).astype(str)
    joined = parts.agg("||".join, axis=1)
    return joined.map(_sha)


def data_columns(df: pd.DataFrame, exclude: Iterable[str] = ()) -> list[str]:
    skip = {c.lower() for c in exclude} | LEDGER_COLS
    return [c for c in df.columns if c.lower() not in skip]


def with_row_hash(df: pd.DataFrame) -> pd.DataFrame:
    """Add the Bronze ``_row_hash`` (keeps an existing one)."""
    if "_row_hash" in df.columns:
        return df
    out = df.copy()
    out["_row_hash"] = hash_columns(out, data_columns(out))
    return out


def hash_pii(df: pd.DataFrame, cols: Iterable[str]) -> pd.DataFrame:
    out = df.copy()
    for c in cols:
        out[c] = out[c].map(lambda v: None if v is None or pd.isna(v) else _sha(str(v).strip().lower()))
    return out


def file_sha256(path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()
