"""Self-test: plant one defect at a time and show that a check catches it.

A check that cannot fail proves nothing. Each case below copies the run's tables, breaks one thing the
way a real pipeline bug would, re-runs the reconciliation and records which checks turned FAIL.
"""

from __future__ import annotations

import copy
import json
import tempfile
from pathlib import Path

from . import contracts
from .certificate import seal, verify
from .reconcile import reconcile
from .replay import CONTRACTS


def _cases():
    def drop_silver_row(b, L, s, g):
        s["silver_cost"] = s["silver_cost"].iloc[1:]

    def lose_row_hash(b, L, s, g):
        df = s["silver_backup_jobs"].copy()
        df.iloc[0, df.columns.get_loc("_row_hash")] = "0" * 64
        s["silver_backup_jobs"] = df

    def gold_amount_drift(b, L, s, g):
        df = g["fact_cost"].copy()
        df.iloc[0, df.columns.get_loc("billed_cost")] += 100.0
        g["fact_cost"] = df

    def bronze_short_load(b, L, s, g):
        b.tables["ASSETS"] = b.tables["ASSETS"].iloc[:-1]

    def budget_double_count(b, L, s, g):
        g["fact_budget"] = g["fact_budget"].iloc[[*range(len(g["fact_budget"])), 0]]

    def silent_quarantine(b, L, s, g):
        L.quarantined = [q for q in L.quarantined if q["entity"] != "budget"]

    def negative_budget(b, L, s, g):
        df = s["silver_budget"].copy()
        df.iloc[0, df.columns.get_loc("budget_cost_usd")] = -1.0
        s["silver_budget"] = df

    def duplicate_job(b, L, s, g):
        s["silver_backup_jobs"] = s["silver_backup_jobs"].iloc[[*range(len(s["silver_backup_jobs"])), 0]]

    return [
        ("A Silver write drops one cost row", drop_silver_row),
        ("A Silver row hash changes (row no longer traceable)", lose_row_hash),
        ("A Gold amount drifts by $100", gold_amount_drift),
        ("Bronze loads one row fewer than the source sent", bronze_short_load),
        ("Gold counts one budget row twice", budget_double_count),
        ("Quarantined rows are not logged", silent_quarantine),
        ("A negative budget reaches Silver (contract)", negative_budget),
        ("A backup job is written twice (contract)", duplicate_job),
    ]


def selftest(run) -> list[dict]:
    out = []
    for name, plant in _cases():
        b, L, s, g = copy.deepcopy(run.bronze), copy.deepcopy(run.ledger), dict(run.silver), dict(run.gold)
        plant(b, L, s, g)
        found = reconcile(b, L, s, g) + contracts.check(s, contracts.load(CONTRACTS))
        failed = [f"{c.entity}: {c.name}" for c in found if c.status == "FAIL"]
        out.append({"defect": name, "caught": bool(failed), "failed_checks": failed})
    # tampering with a sealed certificate changes its fingerprint
    doc = seal({"verdict": "WITHHELD", "checks": 1})
    doc["verdict"] = "ISSUED"
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "c.json"
        p.write_text(json.dumps(doc))
        ok, _, _ = verify(p)
    out.append(
        {
            "defect": "A certificate verdict is edited after sealing",
            "caught": not ok,
            "failed_checks": ["fingerprint mismatch"] if not ok else [],
        }
    )
    return out
