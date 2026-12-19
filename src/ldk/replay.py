"""End-to-end offline replay: generated legacy data -> Bronze -> Silver -> Gold -> reconciliation -> certificate."""

from __future__ import annotations

import datetime as dt
import json
import time
import uuid
from dataclasses import dataclass
from pathlib import Path

import pandas as pd

from . import __version__, contracts, gold, silver, sources
from .certificate import inputs_digest, seal
from .ledger import Ledger
from .reconcile import Check, as_frame, reconcile, truth_checks

SYSTEMS = ("cost", "financial", "cmdb", "license", "vm-backups")


@dataclass
class Run:
    run_id: str
    ledger: Ledger
    bronze: sources.Bronze
    silver: dict[str, pd.DataFrame]
    gold: dict[str, pd.DataFrame]
    kpis: dict
    checks: list[Check]
    seconds: float

    @property
    def verdict(self) -> str:
        return "ISSUED" if self.checks and all(c.status == "PASS" for c in self.checks) else "WITHHELD"


def load_keys(answer_keys: str | Path) -> dict:
    root = Path(answer_keys)
    return {s: json.loads((root / s / "expected_totals.json").read_text()) for s in SYSTEMS}


def build_silver(b: sources.Bronze, L: Ledger) -> dict[str, pd.DataFrame]:
    apps, scopes, groups = silver.cmdb(b, L, b.tables["BUDGET"])
    s = {"silver_cmdb_applications": apps, "silver_cmdb_scopes": scopes, "silver_cmdb_asset_groups": groups}
    s["silver_budget"] = silver.budget(b, L, apps)
    s["silver_cost"] = silver.cost(b, L, apps, scopes)
    s["silver_backup_jobs"], s["silver_backup_storage"] = silver.backups(b, L, scopes, s["silver_cost"])
    (s["silver_license_products"], s["silver_license_entitlements"], s["silver_license_installations"]) = (
        silver.licenses(b, L, s["silver_cost"])
    )
    return s


CONTRACTS = Path(__file__).resolve().parents[2] / "contracts"


def run(
    data_dir: str | Path, answer_keys: str | Path, run_id: str | None = None, contract_dir: str | Path = CONTRACTS
) -> Run:
    t0 = time.time()
    run_id = run_id or dt.datetime.now(dt.timezone.utc).strftime("%Y%m%dT%H%M%SZ") + "-" + uuid.uuid4().hex[:6]
    L = Ledger(run_id)
    b = sources.load(data_dir, L)
    s = build_silver(b, L)
    g = gold.build(s)
    k = gold.kpis(g)
    checks = reconcile(b, L, s, g) + truth_checks(s, g, k, load_keys(answer_keys), L)
    checks += contracts.check(s, contracts.load(contract_dir))
    return Run(run_id, L, b, s, g, k, checks, round(time.time() - t0, 1))


def certificate(r: Run, extra: dict | None = None) -> dict:
    df = as_frame(r.checks)
    by_group = {
        grp: {"pass": int((d["status"] == "PASS").sum()), "total": int(len(d))} for grp, d in df.groupby("group")
    }
    ledger = r.ledger.frame("load")
    doc = {
        "certificate": "Legacy Defuse Kit run certificate",
        "run_id": r.run_id,
        "issued_at": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
        "engine": f"ldk {__version__} (offline replay, rules path)",
        "verdict": r.verdict,
        "summary": {
            "checks": int(len(df)),
            "pass": int((df["status"] == "PASS").sum()),
            "fail": int((df["status"] == "FAIL").sum()),
            "pending": int((df["status"] == "PENDING").sum()),
            "by_group": by_group,
            "duration_seconds": r.seconds,
        },
        "inputs": {
            "files": len(r.bronze.inputs),
            "digest_sha256": inputs_digest(r.bronze.inputs),
            "sha256": r.bronze.inputs,
        },
        "ledger": {
            "balanced_steps": int(ledger["balanced"].sum()),
            "steps": int(len(ledger)),
            "quarantined_rows": len(r.ledger.quarantined),
            "merged_rows": len(r.ledger.merges),
            "completeness_gaps": len(r.ledger.gaps),
        },
        "kpis": r.kpis,
        "checks": json.loads(df.to_json(orient="records")),
    }
    if extra:
        doc.update(extra)
    return seal(doc)


def write_evidence(r: Run, out_dir: str | Path, extra: dict | None = None) -> Path:
    out = Path(out_dir)
    ev = out / "evidence"
    ev.mkdir(parents=True, exist_ok=True)
    for name in ("load", "quarantined", "merges", "gaps", "manifest"):
        r.ledger.frame(name).to_csv(ev / f"{name}.csv", index=False)
    as_frame(r.checks).to_csv(ev / "reconciliation.csv", index=False)
    cert = certificate(r, extra)
    path = out / "certificate.json"
    path.write_text(json.dumps(cert, indent=2, sort_keys=True, default=str) + "\n", encoding="utf-8")
    return path
