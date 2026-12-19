"""Reconciliation: the checks of ``nb_reconcile`` plus independent accuracy checks against the answer keys.

Groups (check names match the Fabric notebook):

1. **Source = Bronze**: rows, and amounts where the source has one.
2. **Bronze = Silver + quarantined + merged**, every Bronze ``_row_hash`` found in exactly one place, amounts balance.
3. **Silver = Gold** amounts.
4. **Truth**: Silver and Gold against the answer keys (``answer-keys/``), which the cleansing never reads.
"""

from __future__ import annotations

from dataclasses import dataclass

import pandas as pd

from .ledger import Ledger
from .parsing import num

TOLERANCE = 0.01

ENTITIES = {
    "cost": dict(
        bronze="FOCUS_COST",
        amount="billedcost",
        silver=["silver_cost"],
        silver_amount="billed_cost",
        gold="fact_cost",
        gold_amount="billed_cost",
        source_amount=True,
    ),
    "budget": dict(
        bronze="BUDGET",
        amount="budget_cost",
        silver=["silver_budget"],
        silver_amount="budget_cost_source",
        silver_gold_amount="budget_cost_usd",
        gold="fact_budget",
        gold_amount="budget_cost",
        source_amount=True,
    ),
    "cmdb_assets": dict(bronze="ASSETS", silver=["silver_cmdb_applications", "silver_cmdb_scopes"]),
    "cmdb_asset_groups": dict(bronze="ASSET_GROUPS", silver=["silver_cmdb_asset_groups"]),
    "vm_backup_jobs": dict(bronze="backup_jobs", silver=["silver_backup_jobs"]),
    "vm_backup_storage": dict(
        bronze="backup_storage",
        amount="storage_cost_usd",
        silver=["silver_backup_storage"],
        silver_amount="storage_cost_usd",
        gold="fact_backup_cost",
        gold_amount="storage_cost_usd",
    ),
    "license_products": dict(bronze="license_products", silver=["silver_license_products"]),
    "license_entitlements": dict(bronze="license_entitlements", silver=["silver_license_entitlements"]),
    "license_installations": dict(bronze="installations", silver=["silver_license_installations"]),
}


@dataclass
class Check:
    group: str
    entity: str
    name: str
    left: float | None
    right: float | None
    status: str
    note: str = ""

    @property
    def diff(self):
        return None if self.left is None or self.right is None else round(self.left - self.right, 6)


def _cmp(group, entity, name, left, right, tol=0.0, note="") -> Check:
    if left is None or right is None:
        return Check(group, entity, name, left, right, "PENDING", note)
    ok = abs(float(left) - float(right)) <= tol
    return Check(group, entity, name, float(left), float(right), "PASS" if ok else "FAIL", note)


def reconcile(bronze, ledger: Ledger, silver: dict[str, pd.DataFrame], gold: dict[str, pd.DataFrame]) -> list[Check]:
    checks: list[Check] = []
    for entity, cfg in ENTITIES.items():
        b = bronze.tables[cfg["bronze"]]
        amt = cfg.get("amount")
        b_amount = float(num(b[amt]).sum()) if amt else None
        # 1. source = bronze
        checks.append(
            _cmp(
                "1",
                entity,
                "1 rows: source = bronze",
                bronze.source_rows.get(entity),
                len(b),
                note="rows delivered by the source system",
            )
        )
        if cfg.get("source_amount"):
            checks.append(
                _cmp(
                    "1",
                    entity,
                    "1 amount: source = bronze",
                    bronze.source_amounts.get(entity),
                    b_amount,
                    TOLERANCE,
                    "control amount delivered by the source",
                )
            )
        # 2. bronze = silver + quarantined + merged; nothing lost
        frames = [silver[t] for t in cfg["silver"]]
        q, m = ledger.hashes(entity, "quarantine"), ledger.hashes(entity, "merge")
        n_silver = sum(len(f) for f in frames)
        checks.append(
            _cmp(
                "2",
                entity,
                "2 rows: bronze = silver + quarantined + merged",
                len(b),
                n_silver + len(q) + len(m),
                note=f"silver {n_silver}, quarantined {len(q)}, merged {len(m)}",
            )
        )
        known = set().union(*[set(f["_row_hash"]) for f in frames], q, m)
        lost = int((~b["_row_hash"].isin(known)).sum())
        checks.append(
            _cmp(
                "2",
                entity,
                "2 rows: bronze rows not found anywhere = 0",
                lost,
                0,
                note="row hash not in silver, quarantine or merge log",
            )
        )
        if amt:
            per = b.assign(_a=num(b[amt])).drop_duplicates("_row_hash").set_index("_row_hash")["_a"]
            side = per.reindex(list(q | m)).sum() if (q or m) else 0.0
            total = float(frames[0][cfg["silver_amount"]].sum()) + float(side)
            checks.append(
                _cmp(
                    "2",
                    entity,
                    "2 amount: bronze = silver + quarantined + merged",
                    b_amount,
                    total,
                    TOLERANCE,
                    "silver amount before corrections",
                )
            )
        # 3. silver = gold
        if cfg.get("gold"):
            s_amt = float(frames[0][cfg.get("silver_gold_amount", cfg["silver_amount"])].sum())
            g_amt = float(gold[cfg["gold"]][cfg["gold_amount"]].sum())
            checks.append(_cmp("3", entity, "3 amount: silver = gold", s_amt, g_amt, TOLERANCE))
    return checks


def truth_checks(silver, gold, kpis: dict, keys: dict, ledger: Ledger) -> list[Check]:
    """Independent accuracy: compare with the answer keys the cleansing never reads.

    Where the answer key and the pipeline differ by design, the check says so in its note: the key fills the
    missing Google Cloud day with an estimate, the pipeline flags the gap and invents nothing, so the
    unallocated-cost check compares the months without a completeness gap.
    """
    c, f, m, li, v = keys["cost"], keys["financial"], keys["cmdb"], keys["license"], keys["vm-backups"]
    sc = silver["silver_cost"]
    gaps = ledger.frame("gaps")
    cost_gaps = gaps[(gaps["entity"] == "cost")] if len(gaps) else gaps
    gap_months = {k.split("|")[1][:7] for k in cost_gaps.get("expected_key", [])}
    gap_days = sorted(k.split("|")[1] for k in cost_gaps.get("expected_key", []))
    unalloc = {mo: val for mo, val in c["unallocated_effective_cost_by_month"].items() if mo not in gap_months}
    ours = kpis["unallocated_effective_cost_by_month"]
    budget_gaps = int((gaps["entity"] == "budget").sum()) if len(gaps) else 0
    n_bq = len(ledger.hashes("budget", "quarantine"))
    fc = gold["fact_cost"]
    zombie = set(fc.loc[fc["is_zombie_spend"], "scope_key"])
    shadow = set(fc.loc[fc["is_shadow_it"], "scope_key"])
    # budget: compare each fiscal year x cost center the pipeline can know in full
    sb = silver["silver_budget"]
    ours_fy = sb.groupby([sb["fiscal_year"].astype(str), sb["cost_center_code"]])["budget_cost_usd"].sum()
    touched = {r["record_key"] for r in ledger.quarantined if r["entity"] == "budget"}
    touched |= {k.split("|")[0] for k in (gaps.loc[gaps["entity"] == "budget", "expected_key"] if len(gaps) else [])}
    no_app = set(sb.loc[~sb["cc_has_application"], "cost_center_code"])
    bud_skip = sorted(touched | no_app)
    pairs = {k2: v2 for k2, v2 in f["budget_true_by_fy_cc"].items() if k2.split("|")[1] not in touched}
    bud_cmp = len(pairs)
    bud_bad = sum(abs(ours_fy.get(tuple(k2.split("|")), 0.0) - v2) > TOLERANCE for k2, v2 in pairs.items())
    inst = silver["silver_license_installations"]
    double = set(inst.loc[inst["double_licensing"], "host_key"])
    out = [
        _cmp("4", "cost", "4 rows after de-duplication = answer key", len(sc), c["rows_after_dedupe"]),
        _cmp(
            "4",
            "cost",
            "4 billed cost = answer key",
            round(float(sc["billed_cost"].sum()), 2),
            c["billed_cost_after_dedupe"],
            TOLERANCE,
        ),
        _cmp(
            "4",
            "cost",
            "4 effective cost = answer key",
            kpis["effective_cost_total"],
            c["effective_cost_after_dedupe"],
            TOLERANCE,
        ),
        _cmp(
            "4",
            "cost",
            "4 unallocated cost by month = answer key (months without a gap)",
            round(sum(ours.get(mo, 0.0) for mo in unalloc), 2),
            round(sum(unalloc.values()), 2),
            TOLERANCE,
            f"{len(unalloc)} months; the key estimates the missing day, the pipeline flags it",
        ),
        _cmp(
            "4",
            "cost",
            "4 missing Google Cloud day found = answer key",
            float(c["gcp_gap_day"] in gap_days),
            1.0,
            note=f"gaps logged: {', '.join(gap_days) or 'none'}",
        ),
        _cmp(
            "4",
            "cost",
            "4 zombie-spend scopes = answer key",
            len(zombie ^ set(c["zombie_scopes"])),
            0,
            note=f"{len(zombie)} found, {len(c['zombie_scopes'])} expected",
        ),
        _cmp(
            "4",
            "cost",
            "4 shadow-IT scopes = answer key",
            len(shadow ^ set(c["shadow_scopes"])),
            0,
            note=f"{len(shadow)} found, {len(c['shadow_scopes'])} expected",
        ),
        _cmp(
            "4",
            "budget",
            "4 budget plan lines = answer key",
            len(silver["silver_budget"]) + n_bq + budget_gaps,
            f["rows_true"],
            note=f"silver + {n_bq} quarantined + {budget_gaps} missing months",
        ),
        _cmp(
            "4",
            "budget",
            "4 budget by fiscal year and cost center = answer key",
            bud_bad,
            0,
            note=f"{bud_cmp} pairs compared; left out: {', '.join(bud_skip) or 'none'} (flagged, quarantined or gap)",
        ),
        _cmp(
            "4",
            "cmdb_assets",
            "4 applications = answer key",
            len(silver["silver_cmdb_applications"]),
            m["applications_true"],
        ),
        _cmp("4", "cmdb_assets", "4 scopes = answer key", len(silver["silver_cmdb_scopes"]), m["scopes_true"]),
        _cmp(
            "4",
            "cmdb_asset_groups",
            "4 asset groups = answer key",
            len(silver["silver_cmdb_asset_groups"]),
            m["asset_groups_true"],
        ),
        _cmp(
            "4",
            "license_installations",
            "4 managed installations = answer key",
            int(inst["host_in_cloud"].sum()),
            li["installations_true"],
            note="after de-duplication, hosts found in FOCUS",
        ),
        _cmp(
            "4",
            "license_installations",
            "4 double-licensed VMs = answer key",
            len(double ^ set(li["double_licensed_vms"])),
            0,
            note=f"{len(double)} found",
        ),
        _cmp(
            "4",
            "license_entitlements",
            "4 annual entitlement cost = answer key",
            kpis["annual_entitlement_cost"],
            li["annual_entitlement_cost_usd"],
            TOLERANCE,
        ),
        _cmp(
            "4",
            "vm_backup_storage",
            "4 backup storage cost = answer key",
            kpis["backup_storage_cost"],
            round(sum(v["storage_cost_usd"].values()), 2),
            TOLERANCE,
        ),
        _cmp(
            "4",
            "vm_backup_storage",
            "4 orphaned backup cost = answer key",
            kpis["orphaned_backup_cost"],
            round(sum(v["orphaned_backup_cost_usd"].values()), 2),
            TOLERANCE,
        ),
    ]
    return out


def as_frame(checks: list[Check]) -> pd.DataFrame:
    return pd.DataFrame(
        [
            dict(
                group=c.group,
                entity=c.entity,
                check=c.name,
                left=c.left,
                right=c.right,
                difference=c.diff,
                status=c.status,
                note=c.note,
            )
            for c in checks
        ]
    )
