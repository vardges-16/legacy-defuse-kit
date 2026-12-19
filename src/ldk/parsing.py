"""Safe parsing of legacy text, mirroring nb_ledger_utils: a bad value becomes null and is flagged, never a crash."""

from __future__ import annotations

import re

import numpy as np
import pandas as pd

_NUM = re.compile(r"^[+-]?(\d+\.?\d*|\.\d+)([eE][+-]?\d+)?$")


def num(s: pd.Series) -> pd.Series:
    """Text -> float; anything that isn't a plain number (``1,234``, ``N/A``, ``''``) becomes NaN (Spark try_cast)."""
    t = s.astype("string").str.strip()
    ok = t.str.match(_NUM).fillna(False)
    out = pd.Series(np.nan, index=s.index, dtype="float64")
    out[ok] = t[ok].astype(float)
    return out


def _try(t: pd.Series, fmt: str) -> pd.Series:
    return pd.to_datetime(t, format=fmt, errors="coerce")


def parse_date(s: pd.Series, ambiguous: str = "%d/%m/%Y") -> tuple[pd.Series, pd.Series]:
    """Legacy date text -> (date, ambiguous flag). ISO ``yyyy-MM-dd[...]``, ``dd/MM/yyyy``, ``MM/dd/yyyy``, ``N/A``.

    A slash date where day and month are both <= 12 is read with ``ambiguous`` and flagged.
    """
    t = s.astype("string").str.strip()
    out = pd.Series(pd.NaT, index=s.index, dtype="datetime64[ns]")
    iso = t.str.match(r"^\d{4}-\d{2}-\d{2}").fillna(False)
    out[iso] = _try(t[iso].str.slice(0, 10), "%Y-%m-%d")
    sl = t.str.match(r"^\d{1,2}/\d{1,2}/\d{4}").fillna(False)
    parts = t.where(sl).str.split("/", expand=True) if sl.any() else None
    amb = pd.Series(False, index=s.index)
    if parts is not None:
        a = pd.to_numeric(parts[0], errors="coerce")
        b = pd.to_numeric(parts[1], errors="coerce")
        head = t.str.slice(0, 10)
        dm = sl & (a > 12)
        md = sl & ~dm & (b > 12)
        rest = sl & ~dm & ~md
        out[dm] = _try(head[dm], "%d/%m/%Y")
        out[md] = _try(head[md], "%m/%d/%Y")
        out[rest] = _try(head[rest], ambiguous)
        amb = (sl & (a <= 12) & (b <= 12)).fillna(False)
    return out.dt.normalize(), amb.astype(bool)


def parse_ts(s: pd.Series) -> pd.Series:
    """Legacy timestamp text -> timestamp: ISO with Z or +00:00, ``dd.MM.yyyy HH:mm``, ``MM/dd/yyyy HH:mm``, ``yyyy-MM-dd``."""
    t = s.astype("string").str.strip()
    out = _try(t.str.slice(0, 19), "%Y-%m-%dT%H:%M:%S")
    for fmt, src in (("%d.%m.%Y %H:%M", t), ("%m/%d/%Y %H:%M", t), ("%Y-%m-%d", t.str.slice(0, 10))):
        miss = out.isna()
        if miss.any():
            out[miss] = _try(src[miss], fmt)
    return out


def norm_key(s: pd.Series) -> pd.Series:
    """Comparison key: upper case, letters and digits only."""
    return s.fillna("").astype(str).str.replace(r"[^A-Za-z0-9]", "", regex=True).str.upper()


def pyn(v) -> str:
    return re.sub(r"[^A-Za-z0-9]", "", v or "").upper()
