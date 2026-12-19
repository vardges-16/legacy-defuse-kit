"""The Trust Ledger: every Bronze row ends in exactly one place (Silver, quarantine or the merge log).

The ``Ledger`` object collects what each step did, like the ``meta_*`` tables in ``lh_trust``:

* ``quarantine``  -> ``meta_quarantine``   (rejected rows, with a reason code)
* ``dedupe``      -> ``meta_merge_log``    (merged-away duplicates, with their survivor)
* ``log_step``    -> ``meta_load_ledger``  (one row per table written: rows in = out + quarantined + merged)
* ``log_gap``     -> ``meta_completeness`` (a missing day, month or file)
"""

from __future__ import annotations

import datetime as dt
from dataclasses import dataclass, field

import pandas as pd


@dataclass
class Ledger:
    run_id: str
    load: list[dict] = field(default_factory=list)
    quarantined: list[dict] = field(default_factory=list)
    merges: list[dict] = field(default_factory=list)
    gaps: list[dict] = field(default_factory=list)
    manifest: list[dict] = field(default_factory=list)

    # -- rejected rows -------------------------------------------------------------------------------
    def quarantine(
        self, df: pd.DataFrame, entity: str, reason, key_col: str | None = None, layer: str = "silver"
    ) -> int:
        if df.empty:
            return 0
        reasons = reason if isinstance(reason, pd.Series) else pd.Series(reason, index=df.index)
        for h, r, k in zip(
            df["_row_hash"], reasons.loc[df.index], df[key_col] if key_col else [None] * len(df), strict=True
        ):
            self.quarantined.append(
                dict(
                    run_id=self.run_id,
                    layer=layer,
                    entity=entity,
                    _row_hash=h,
                    reason_code=str(r),
                    record_key=None if k is None or pd.isna(k) else str(k),
                )
            )
        return len(df)

    # -- duplicates ----------------------------------------------------------------------------------
    def dedupe(
        self,
        df: pd.DataFrame,
        entity: str,
        key_cols: list[str],
        order_by: list[str] | None = None,
        ascending: list[bool] | None = None,
        reason: str = "DUPLICATE",
        layer: str = "silver",
    ):
        """Keep one row per key (first by ``order_by``, else by ``_row_hash``); log the others as merged."""
        if df.empty:
            return df, 0
        order = order_by or ["_row_hash"]
        asc = ascending or [True] * len(order)
        ranked = df.sort_values(order, ascending=asc, kind="mergesort", na_position="first")  # Spark: nulls first
        keys = ranked[key_cols].astype("object").where(ranked[key_cols].notna(), "\0null")
        first = ~keys.duplicated(keep="first")
        survivor = (
            ranked["_row_hash"].where(first).groupby([keys[c] for c in key_cols], dropna=False).transform("first")
        )
        dropped = ranked[~first]
        for h, s in zip(dropped["_row_hash"], survivor[~first], strict=True):
            self.merges.append(
                dict(run_id=self.run_id, layer=layer, entity=entity, _row_hash=h, survivor_hash=s, reason_code=reason)
            )
        return ranked[first].sort_index(), int((~first).sum())

    # -- ledger rows ---------------------------------------------------------------------------------
    def log_step(
        self,
        layer: str,
        entity: str,
        source: str,
        target: str,
        rows_out: int,
        rows_in: int | None = None,
        quarantined: int = 0,
        merged: int = 0,
        amount: float | None = None,
        file_count: int | None = None,
    ) -> bool:
        ok = rows_in is None or rows_in == rows_out + quarantined + merged
        self.load.append(
            dict(
                run_id=self.run_id,
                layer=layer,
                entity=entity,
                source_path=source,
                target_table=target,
                file_count=file_count,
                rows_in=rows_in,
                row_count=rows_out,
                rows_quarantined=quarantined,
                rows_merged=merged,
                amount=amount,
                balanced=ok,
                logged_at=dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
            )
        )
        return ok

    def log_gap(self, entity: str, gap_type: str, expected_key: str, detail: str = "", layer: str = "bronze"):
        self.gaps.append(
            dict(
                run_id=self.run_id,
                layer=layer,
                entity=entity,
                gap_type=gap_type,
                expected_key=str(expected_key),
                detail=detail,
            )
        )

    # -- views ---------------------------------------------------------------------------------------
    def frame(self, name: str) -> pd.DataFrame:
        return pd.DataFrame(getattr(self, name))

    def hashes(self, entity: str, kind: str) -> set[str]:
        rows = self.quarantined if kind == "quarantine" else self.merges
        return {r["_row_hash"] for r in rows if r["entity"] == entity}
