"""Gold: the star schema of ``usp_build_gold`` (``sql/wh_gold``), built from Silver with the same column rules."""

from __future__ import annotations

import pandas as pd


def build(s: dict[str, pd.DataFrame]) -> dict[str, pd.DataFrame]:
    cost, bud, sto, jobs = s["silver_cost"], s["silver_budget"], s["silver_backup_storage"], s["silver_backup_jobs"]
    apps, ents, inst = (
        s["silver_cmdb_applications"],
        s["silver_license_entitlements"],
        s["silver_license_installations"],
    )
    g: dict[str, pd.DataFrame] = {}
    g["dim_application"] = pd.concat(
        [
            apps[["application_id", "application_code", "application_name", "cost_center"]],
            pd.DataFrame([{"application_code": "UNALLOCATED", "application_name": "Unallocated (no owner)"}]),
        ],
        ignore_index=True,
    )
    g["fact_cost"] = cost.assign(application_code=cost["application_code"].fillna("UNALLOCATED"))
    g["fact_budget"] = bud.rename(columns={"budget_month": "month_start", "budget_cost_usd": "budget_cost"})[
        ["month_start", "cost_center_code", "fiscal_year", "budget_cost", "amount_scaled_x1000", "_row_hash"]
    ]
    b = g["fact_budget"].groupby(["month_start", "cost_center_code"], as_index=False)["budget_cost"].sum()
    act = cost[cost["cost_center"].notna()].assign(month_start=cost["charge_date"].dt.to_period("M").dt.to_timestamp())
    a = (
        act.groupby(["month_start", "cost_center"], as_index=False)["effective_cost"]
        .sum()
        .rename(columns={"cost_center": "cost_center_code", "effective_cost": "actual_cost"})
    )
    bva = b.merge(a, on=["month_start", "cost_center_code"], how="outer")
    bva["variance"] = bva["actual_cost"] - bva["budget_cost"]
    g["fact_budget_vs_actual"] = bva
    g["fact_backup_cost"] = sto.assign(application_code=sto["application_code"].fillna("UNALLOCATED")).rename(
        columns={"month": "month_start"}
    )
    g["fact_backup_job"] = jobs.assign(application_code=jobs["application_code"].fillna("UNALLOCATED"))
    byol = inst[
        (inst["license_model"] == "BYOL")
        & ~inst["double_licensing"]
        & inst["host_in_cloud"]
        & inst["product_id"].notna()
    ]
    i = byol.groupby("product_id")["cores"].sum().rename("byol_cores_installed")
    e = (
        ents.assign(
            active=ents["quantity_cores"].where(~ents["is_expired"], 0),
            cost=ents["quantity_cores"] * ents["unit_cost_usd"],
        )
        .groupby("product_id")
        .agg(cores_entitled_active=("active", "sum"), annual_entitlement_cost=("cost", "sum"))
    )
    pos = e.join(i, how="outer").fillna({"byol_cores_installed": 0, "cores_entitled_active": 0})
    pos["core_shortfall"] = pos["byol_cores_installed"] - pos["cores_entitled_active"]
    g["fact_license_position"] = pos.reset_index()
    return g


def kpis(g: dict[str, pd.DataFrame]) -> dict:
    fc = g["fact_cost"]
    unalloc = fc[fc["allocation_method"] == "UNALLOCATED"]
    by_month = unalloc.groupby(unalloc["charge_date"].dt.strftime("%Y-%m"))["effective_cost"].sum().round(2).to_dict()
    return {
        "effective_cost_total": round(float(fc["effective_cost"].sum()), 2),
        "billed_cost_total": round(float(fc["billed_cost"].sum()), 2),
        "unallocated_effective_cost_by_month": by_month,
        "unallocated_effective_cost_total": round(float(unalloc["effective_cost"].sum()), 2),
        "shadow_it_cost": round(float(fc.loc[fc["is_shadow_it"], "effective_cost"].sum()), 2),
        "annual_entitlement_cost": round(float(g["fact_license_position"]["annual_entitlement_cost"].sum()), 2),
        "backup_storage_cost": round(float(g["fact_backup_cost"]["storage_cost_usd"].sum()), 2),
        "orphaned_backup_cost": round(
            float(g["fact_backup_cost"].loc[g["fact_backup_cost"]["is_orphaned"], "storage_cost_usd"].sum()), 2
        ),
    }
