"""Data contracts (ODCS v3, ``contracts/*.odcs.yaml``) checked against Silver.

Per contract: every listed column exists, required columns have no nulls, and every ``quality`` rule
with ``engine: ldk`` holds. A rule's ``implementation`` is a boolean expression over the table's columns
that must be true on every row; ``duplicated([cols])`` marks rows whose key appears more than once.
"""

from __future__ import annotations

from pathlib import Path

import pandas as pd
import yaml

from .reconcile import Check


def load(contract_dir: str | Path) -> list[dict]:
    return [yaml.safe_load(p.read_text(encoding="utf-8")) for p in sorted(Path(contract_dir).glob("*.odcs.yaml"))]


def _eval(df: pd.DataFrame, expr: str) -> pd.Series:
    ns = {c: df[c] for c in df.columns}
    ns["duplicated"] = lambda cols: df.duplicated(cols, keep=False)
    out = eval(expr, {"__builtins__": {}}, ns)  # noqa: S307 - expressions come from contracts in this repo
    return pd.Series(out, index=df.index).fillna(False).astype(bool)


def check(silver: dict[str, pd.DataFrame], contracts: list[dict]) -> list[Check]:
    out = []
    for c in contracts:
        for obj in c["schema"]:
            t = obj["name"]
            df = silver.get(t)
            if df is None:
                out.append(Check("5", t, "5 contract: table exists", 0, 1, "FAIL", c["id"]))
                continue
            props = obj.get("properties", [])
            missing = [p["name"] for p in props if p["name"] not in df.columns]
            nulls = [
                p["name"] for p in props if p.get("required") and p["name"] in df.columns and df[p["name"]].isna().any()
            ]
            out.append(
                Check(
                    "5",
                    t,
                    "5 contract: schema (columns present, required not null)",
                    len(missing) + len(nulls),
                    0,
                    "PASS" if not missing and not nulls else "FAIL",
                    "; ".join(filter(None, [missing and f"missing {missing}", nulls and f"nulls in {nulls}"]))
                    or f"{len(props)} columns",
                )
            )
            for q in obj.get("quality", []):
                if q.get("engine") != "ldk":
                    continue
                try:
                    bad = int((~_eval(df, q["implementation"])).sum())
                    status = "PASS" if bad <= q.get("mustBe", 0) else "FAIL"
                    note = q.get("description", "")
                except Exception as e:  # a broken rule must fail loudly, never pass
                    bad, status, note = -1, "FAIL", f"rule error: {type(e).__name__}: {e}"
                out.append(Check("5", t, f"5 contract: {q['name']}", bad, q.get("mustBe", 0), status, note[:200]))
    return out
