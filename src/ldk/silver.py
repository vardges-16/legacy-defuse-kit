"""Silver: the rule-based path of the Fabric Silver notebooks (``fabric/03_silver``), in pandas.

What is mirrored exactly: parsing, quarantine rules, duplicate rules, attribution by CMDB scope and by tag
rules, and every ledger entry. What is not: the AI Functions step (``ai_resolve``) needs Fabric. Values the
rules cannot resolve stay ``UNRESOLVED`` here, as they would if the AI gate rejected them. AI never adds,
drops or merges a row, so the row accounting is the same with or without it.
"""

from __future__ import annotations

import json
import math
import re

import numpy as np
import pandas as pd

from .hashing import hash_pii
from .ledger import Ledger
from .parsing import norm_key, num, parse_date, parse_ts, pyn

AS_OF = pd.Timestamp("2026-10-31")
APP_KEYS = ["application", "app", "app-code", "appcode", "application-code"]
CC_KEYS = ["cost-center", "costcenter", "cost-centre", "costcentre"]


def _lpad4(s: pd.Series) -> pd.Series:
    t = s.astype("string").str.strip()
    return t.where(t.isna() | (t == ""), t.str.zfill(4)).where(t != "", None)


def _rg(s: pd.Series) -> pd.Series:
    """Resource group from an Azure resource id ('' when the id has none, like Spark regexp_extract)."""
    return s.astype("string").str.extract(r"(?i)/resourcegroups/([^/]+)", expand=False).fillna("").where(s.notna())


# ---------------------------------------------------------------------------------------------- CMDB
def cmdb(b, L: Ledger, budget_raw: pd.DataFrame):
    a, g = b.tables["ASSETS"].copy(), b.tables["ASSET_GROUPS"].copy()
    n_assets, n_groups = len(a), len(g)
    a["created_dt"], _ = parse_date(a["created_date"])
    a["deleted_dt"], _ = parse_date(a["deleted_date"])
    a["mapping_verified_dt"], _ = parse_date(a["mapping_last_verified"])
    a["cost_center"] = _lpad4(a["cost_center"])

    # applications: merge duplicates by normalised name, canonical department (rules; AI leftovers stay unresolved)
    is_app = a["asset_type"] == "BusinessApplication"
    apps_all = a[is_app].assign(_name_key=lambda d: norm_key(d["asset_name"]))
    apps, m_apps = L.dedupe(apps_all, "cmdb_assets", ["_name_key"], order_by=["asset_id"])
    survivor = dict(zip(apps["_name_key"], apps["asset_id"], strict=True))
    alias = {aid: survivor[k] for aid, k in zip(apps_all["asset_id"], apps_all["_name_key"], strict=True)}

    canon = (
        budget_raw.groupby(["department_code", "department_name"])
        .size()
        .rename("n")
        .reset_index()
        .sort_values(["department_code", "n"], ascending=[True, False])
        .drop_duplicates("department_code")
    )
    canon_key = {pyn(c.replace("&", "and")): c for c in canon["department_name"]}
    raw = apps["department"].dropna().unique()
    dept_map = {d: canon_key[pyn(d.replace("&", "and"))] for d in raw if pyn(d.replace("&", "and")) in canon_key}
    apps = apps.assign(department_raw=apps["department"], department=apps["department"].map(dept_map))
    apps["department_method"] = np.where(apps["department"].notna(), "RULE", "UNRESOLVED")
    apps["owner_email_valid"] = apps["owner_email"].fillna("").str.match(r"^[^@\s]+@[^@\s]+\.[a-z]{2,}$")
    apps = hash_pii(apps, ["owner_name", "owner_email"])
    silver_apps = pd.DataFrame(
        {
            "application_id": apps["asset_id"],
            "application_name": apps["asset_name"],
            "application_code": apps["application_code"].str.upper(),
            "department": apps["department"],
            "department_raw": apps["department_raw"],
            "department_method": apps["department_method"],
            "cost_center": apps["cost_center"],
            "criticality": apps["criticality"],
            "lifecycle_status": apps["status"],
            "owner_name_hash": apps["owner_name"],
            "owner_email_hash": apps["owner_email"],
            "owner_email_valid": apps["owner_email_valid"],
            "created_date": apps["created_dt"],
            "last_modified_utc": parse_ts(apps["last_modified_utc"]),
            "_row_hash": apps["_row_hash"],
        }
    ).reset_index(drop=True)

    # asset groups: one group per application (keep the group that scopes use)
    use = a.groupby("asset_group_id").size().rename("_scopes")
    g = g.join(use, on="asset_group_id").fillna({"_scopes": 0})
    g, m_groups = L.dedupe(
        g,
        "cmdb_asset_groups",
        ["application_asset_id"],
        order_by=["_scopes", "asset_group_id"],
        ascending=[False, True],
    )
    group_app = {
        gid: alias.get(app, app) for gid, app in zip(g["asset_group_id"], g["application_asset_id"], strict=True)
    }
    silver_groups = (
        g[["asset_group_id", "asset_group_name", "application_asset_id", "group_type", "_row_hash"]]
        .rename(columns={"application_asset_id": "application_id"})
        .reset_index(drop=True)
    )

    # scopes: merge case variants; owner from the code in the name, group mapping as fallback
    app_code = dict(zip(silver_apps["application_id"], silver_apps["application_code"], strict=True))
    code_app = {v: k for k, v in app_code.items()}
    sc = a[a["asset_type"].isin(["AzureResourceGroup", "GcpProject"])].copy()
    sc["scope_name"] = sc["asset_name"].str.strip().str.lower()
    sc["_is_lower"] = sc["asset_name"] == sc["asset_name"].str.lower()
    sc, m_scopes = L.dedupe(
        sc, "cmdb_assets", ["scope_name"], order_by=["_is_lower", "asset_id"], ascending=[False, True]
    )
    name_code = sc["scope_name"].str.split("-").str[1].str.upper()
    sc["name_code"] = name_code.where(name_code.isin(list(code_app)))
    sc["group_code"] = sc["asset_group_id"].map(group_app).map(app_code)
    sc["application_code"] = sc["name_code"].fillna(sc["group_code"])
    sc["mapping_source"] = np.select(
        [
            sc["name_code"].notna() & sc["group_code"].isna(),
            sc["name_code"].notna() & (sc["name_code"] != sc["group_code"]),
            sc["name_code"].notna(),
            sc["group_code"].notna(),
        ],
        ["NAME (no group)", "NAME (stale group)", "NAME = GROUP", "GROUP"],
        "UNRESOLVED",
    )
    sc["mapping_stale"] = sc["mapping_verified_dt"].isna() | (
        sc["mapping_verified_dt"] < AS_OF - pd.DateOffset(months=18)
    )
    look = silver_apps.set_index("application_code")
    silver_scopes = pd.DataFrame(
        {
            "scope_id": sc["asset_id"],
            "scope_name": sc["scope_name"],
            "scope_type": sc["asset_type"],
            "provider": sc["cloud_provider"],
            "account_name": sc["cloud_account_name"],
            "environment": sc["environment"],
            "cmdb_status": sc["status"],
            "cmdb_deleted_date": sc["deleted_dt"],
            "application_code": sc["application_code"],
            "application_id": sc["application_code"].map(look["application_id"]),
            "cost_center": sc["application_code"].map(look["cost_center"]),
            "app_lifecycle": sc["application_code"].map(look["lifecycle_status"]),
            "mapping_source": sc["mapping_source"],
            "mapping_stale": sc["mapping_stale"],
            "_row_hash": sc["_row_hash"],
        }
    ).reset_index(drop=True)

    L.log_step(
        "silver",
        "cmdb_assets",
        "ASSETS",
        "silver_cmdb_applications + silver_cmdb_scopes",
        rows_out=len(silver_apps) + len(silver_scopes),
        rows_in=n_assets,
        merged=m_apps + m_scopes,
    )
    L.log_step(
        "silver",
        "cmdb_asset_groups",
        "ASSET_GROUPS",
        "silver_cmdb_asset_groups",
        rows_out=len(silver_groups),
        rows_in=n_groups,
        merged=m_groups,
    )
    return silver_apps, silver_scopes, silver_groups


# ---------------------------------------------------------------------------------------------- budget
def _lower_median(v: pd.Series) -> float:
    s = np.sort(v.dropna().to_numpy())
    return float(s[max(math.ceil(0.5 * len(s)) - 1, 0)]) if len(s) else np.nan  # Spark percentile_approx


def budget(b, L: Ledger, silver_apps: pd.DataFrame) -> pd.DataFrame:
    df = b.tables["BUDGET"].copy()
    n_in = len(df)
    df["cost_center_code"] = _lpad4(df["cost_center_code"])
    df["budget_cost_num"] = num(df["budget_cost"])
    df["budget_month_dt"], _ = parse_date(df["budget_month"], ambiguous="%m/%d/%Y")
    bad = df["budget_cost_num"].isna() | (df["budget_cost_num"] < 0) | df["budget_month_dt"].isna()
    reason = np.select(
        [df["budget_cost_num"].isna(), df["budget_cost_num"] < 0],
        ["AMOUNT_UNREADABLE", "NEGATIVE_AMOUNT"],
        "MONTH_UNREADABLE",
    )
    n_q = L.quarantine(df[bad], "budget", pd.Series(reason, index=df.index), key_col="cost_center_code")
    good, n_m = L.dedupe(df[~bad], "budget", ["cost_center_code", "budget_month_dt"])

    med = good.groupby(["cost_center_code", "fiscal_year"])["budget_cost_num"].apply(_lower_median).rename("_median")
    good = good.join(med, on=["cost_center_code", "fiscal_year"])
    ratio = good["budget_cost_num"] * 1000 / good["_median"]
    good["amount_scaled_x1000"] = ratio.between(0.5, 2.0)
    good["budget_cost_usd"] = np.where(
        good["amount_scaled_x1000"], good["budget_cost_num"] * 1000, good["budget_cost_num"]
    )
    dept = (
        good.groupby(["department_code", "department_name"])
        .size()
        .rename("n")
        .reset_index()
        .sort_values(["department_code", "n"], ascending=[True, False])
        .drop_duplicates("department_code")
        .set_index("department_code")["department_name"]
    )
    out = pd.DataFrame(
        {
            "department_code": good["department_code"],
            "department_name": good["department_code"].map(dept),
            "department_name_raw": good["department_name"],
            "cost_center_code": good["cost_center_code"],
            "cost_center_name": good["cost_center_name"],
            "fiscal_year": good["fiscal_year"].astype(int),
            "budget_month": good["budget_month_dt"],
            "budget_cost_usd": good["budget_cost_usd"],
            "budget_cost_source": good["budget_cost_num"],
            "amount_scaled_x1000": good["amount_scaled_x1000"],
            "cc_has_application": good["cost_center_code"].isin(set(silver_apps["cost_center"].dropna())),
            "_row_hash": good["_row_hash"],
        }
    ).reset_index(drop=True)
    L.log_step(
        "silver",
        "budget",
        "BUDGET",
        "silver_budget",
        rows_out=len(out),
        rows_in=n_in,
        quarantined=n_q,
        merged=n_m,
        amount=round(float(out["budget_cost_usd"].sum()), 2),
    )
    # completeness: every cost center should have a line for every month of the plan (quarantined lines count as present)
    seen = pd.concat(
        [
            good[["cost_center_code", "budget_month_dt"]],
            df[bad & df["budget_month_dt"].notna()][["cost_center_code", "budget_month_dt"]],
        ]
    )
    months = pd.date_range(seen["budget_month_dt"].min(), seen["budget_month_dt"].max(), freq="MS")
    have = set(zip(seen["cost_center_code"], seen["budget_month_dt"], strict=True))
    for cc in sorted(seen["cost_center_code"].dropna().unique()):
        for m in months:
            if (cc, m) not in have:
                L.log_gap(
                    "budget",
                    "MISSING_MONTH",
                    f"{cc}|{m:%Y-%m}",
                    "no budget line for this cost center and month",
                    layer="silver",
                )
    return out


# ---------------------------------------------------------------------------------------------- cost
def _tags(raw) -> dict:
    if raw is None or (isinstance(raw, float) and math.isnan(raw)):
        return {}
    try:
        d = json.loads(raw)
    except (TypeError, ValueError):
        return {}
    return {re.sub(r"[_ ]", "-", str(k)).lower(): v for k, v in d.items()} if isinstance(d, dict) else {}


def cost(b, L: Ledger, silver_apps: pd.DataFrame, silver_scopes: pd.DataFrame) -> pd.DataFrame:
    c = b.tables["FOCUS_COST"].copy()
    n_in = len(c)
    # 1. export re-run duplicates: same content, different export run -> keep the first export
    c, n_m = L.dedupe(c, "cost", ["_content_hash"], order_by=["x_exportrunid", "_row_hash"], reason="EXPORT_RERUN")
    # 2. types
    c["charge_date"] = parse_ts(c["chargeperiodstart"]).dt.normalize()
    for src, dst in (
        ("billedcost", "billed_cost"),
        ("effectivecost", "effective_cost"),
        ("listcost", "list_cost"),
        ("contractedcost", "contracted_cost"),
        ("consumedquantity", "consumed_quantity"),
    ):
        c[dst] = num(c[src])
    bad = c["charge_date"].isna() | (c["billed_cost"].isna() & c["effective_cost"].isna())
    reason = pd.Series(np.where(c["charge_date"].isna(), "DATE_UNREADABLE", "AMOUNT_UNREADABLE"), index=c.index)
    n_q = L.quarantine(c[bad], "cost", reason, key_col="resourceid")
    c = c[~bad].copy()

    # 3. tags: canonical keys, application value by rules (AI leftovers stay unresolved offline)
    codes = list(silver_apps["application_code"])
    by_name = {
        pyn(n): code for n, code in zip(silver_apps["application_name"], silver_apps["application_code"], strict=True)
    }

    def rule_app(v):
        u = v.strip().upper()
        if u in codes:
            return u
        s = pyn(re.sub(r"[-_ ]?(PROD|PRD|TEST|DEV|SHARED)$", "", u))
        return s if s in codes else by_name.get(pyn(v))

    tags = c["tags"].map(_tags)
    c["tag_app_raw"] = tags.map(lambda t: next((t[k] for k in APP_KEYS if t.get(k)), None))
    raw_vals = c["tag_app_raw"].dropna().unique()
    tag_map = {v: rule_app(v) for v in raw_vals}
    c["tag_app_code"] = c["tag_app_raw"].map(tag_map)

    # 4. scope -> CMDB owner; attribution
    gcp = c["providername"] == "Google Cloud"
    rg = _rg(c["resourceid"])
    key = c["subaccountid"].where(gcp, rg.where(rg.notna(), c["x_resourcegroupname"]))
    c["scope_key"] = key.astype("string").str.lower().replace({"": None})
    sc = silver_scopes.set_index("scope_name")
    c["cmdb_app_code"] = c["scope_key"].map(sc["application_code"])
    in_cmdb = c["scope_key"].isin(sc.index)
    c["application_code"] = c["cmdb_app_code"].fillna(c["tag_app_code"])
    c["allocation_method"] = np.select(
        [c["cmdb_app_code"].notna(), c["tag_app_code"].notna(), c["scope_key"].isna()],
        ["CMDB_SCOPE", "TAG_RULE", "NO_RESOURCE (commitment / credit)"],
        "UNALLOCATED",
    )
    cc_of = dict(zip(silver_apps["application_code"], silver_apps["cost_center"], strict=True))
    c["cost_center"] = c["application_code"].map(cc_of)
    c["is_shadow_it"] = c["scope_key"].notna() & ~in_cmdb
    deleted = c["scope_key"].map(sc["cmdb_deleted_date"])
    c["is_zombie_spend"] = (c["scope_key"].map(sc["cmdb_status"]) == "Deleted") & (c["charge_date"] > deleted)
    out = pd.DataFrame(
        {
            "charge_date": c["charge_date"],
            "provider": c["providername"],
            "sub_account_id": c["subaccountid"],
            "scope_key": c["scope_key"],
            "resource_id": c["resourceid"],
            "resource_name": c["resourcename"],
            "service_name": c["servicename"],
            "service_category": c["servicecategory"],
            "charge_category": c["chargecategory"],
            "application_code": c["application_code"],
            "cost_center": c["cost_center"],
            "allocation_method": c["allocation_method"],
            "billed_cost": c["billed_cost"],
            "effective_cost": c["effective_cost"],
            "list_cost": c["list_cost"],
            "is_shadow_it": c["is_shadow_it"],
            "is_zombie_spend": c["is_zombie_spend"].fillna(False),
            "_row_hash": c["_row_hash"],
        }
    ).reset_index(drop=True)
    L.log_step(
        "silver",
        "cost",
        "FOCUS_COST",
        "silver_cost",
        rows_out=len(out),
        rows_in=n_in,
        quarantined=n_q,
        merged=n_m,
        amount=round(float(out["billed_cost"].sum()), 2),
    )
    # completeness: a provider with no usage lines on a day
    usage = out[out["charge_category"] == "Usage"]
    for p, days in usage.groupby("provider")["charge_date"]:
        have = set(days.dropna())
        for d in pd.date_range(min(have), max(have)):
            if d not in have:
                L.log_gap(
                    "cost", "MISSING_DAY", f"{p}|{d.date()}", "no usage lines for this provider and day", layer="silver"
                )
    return out


# ---------------------------------------------------------------------------------------------- backups
def _vm(s: pd.Series) -> pd.Series:
    return s.astype("string").str.strip().str.lower().str.replace(r"\.zontique\.local$", "", regex=True)


def backups(b, L: Ledger, silver_scopes: pd.DataFrame, silver_cost: pd.DataFrame):
    j = b.tables["backup_jobs"].copy()
    n_j = len(j)
    j["job_start"], j["job_end"] = parse_ts(j["job_start_utc"]), parse_ts(j["job_end_utc"])
    j["vm_name"] = _vm(j["vm_name"])
    j["backup_size_gb"] = num(j["backup_size_gb"])
    j, n_m = L.dedupe(j, "vm_backup_jobs", ["job_id"], order_by=["_source_file"], reason="FILE_OVERLAP")
    bad = (j["status"] == "Completed") & (j["backup_size_gb"].fillna(0) <= 0)
    n_q = L.quarantine(j[bad], "vm_backup_jobs", "COMPLETED_WITH_SIZE_LE_0", key_col="job_id")
    j = j[~bad].copy()

    sc = silver_scopes.set_index("scope_name")
    vms = silver_cost[silver_cost["service_name"] == "Virtual Machines"]
    last_cost = vms.groupby(vms["resource_name"].str.lower())["charge_date"].max()

    def enrich(df):
        rg = _rg(df["vm_resource_id"]).str.lower()
        return df.assign(
            resource_group=rg,
            application_code=rg.map(sc["application_code"]),
            cost_center=rg.map(sc["cost_center"]),
            vm_in_cmdb=rg.isin(sc.index),
            vm_last_cost_date=df["vm_name"].map(last_cost),
        )

    jobs = enrich(j)[
        [
            "job_id",
            "vm_name",
            "resource_group",
            "application_code",
            "cost_center",
            "vm_in_cmdb",
            "vault_name",
            "policy_name",
            "job_start",
            "job_end",
            "status",
            "backup_size_gb",
            "_source_file",
            "_row_hash",
        ]
    ].reset_index(drop=True)
    jobs["job_date"] = jobs["job_start"].dt.normalize()

    s = b.tables["backup_storage"].copy()
    n_s = len(s)
    s["vm_name"] = _vm(s["vm_name"])
    s["retained_storage_gb"], s["storage_cost_usd"] = num(s["retained_storage_gb"]), num(s["storage_cost_usd"])
    s["month"] = pd.to_datetime(s["month"] + "-01", errors="coerce")
    s = enrich(s)
    s["is_orphaned"] = (s["protection_state"] == "ProtectionStopped") & (
        s["vm_last_cost_date"].isna() | (s["vm_last_cost_date"] < s["month"])
    )
    sto = s[
        [
            "month",
            "vm_name",
            "resource_group",
            "application_code",
            "cost_center",
            "vm_in_cmdb",
            "vault_name",
            "protection_state",
            "retained_storage_gb",
            "storage_cost_usd",
            "vm_last_cost_date",
            "is_orphaned",
            "_source_file",
            "_row_hash",
        ]
    ].reset_index(drop=True)
    L.log_step(
        "silver",
        "vm_backup_jobs",
        "bkp.backup_jobs",
        "silver_backup_jobs",
        rows_out=len(jobs),
        rows_in=n_j,
        quarantined=n_q,
        merged=n_m,
    )
    L.log_step(
        "silver",
        "vm_backup_storage",
        "bkp.backup_storage",
        "silver_backup_storage",
        rows_out=len(sto),
        rows_in=n_s,
        amount=round(float(sto["storage_cost_usd"].sum()), 2),
    )
    return jobs, sto


# ---------------------------------------------------------------------------------------------- licenses
def licenses(b, L: Ledger, silver_cost: pd.DataFrame):
    p, e, i = (b.tables[n].copy() for n in ("license_products", "license_entitlements", "installations"))
    products = {int(k): v for k, v in zip(p["product_id"], p["product_name"], strict=True)}
    by_key = {pyn(v): k for k, v in products.items()}
    i["product_id_num"] = pd.to_numeric(i["product_id"], errors="coerce")
    rule_pid = i["raw_product_name"].map(lambda v: by_key.get(pyn(v)) if isinstance(v, str) else None)
    i["product_id_resolved"] = i["product_id_num"].fillna(rule_pid)
    i["product_method"] = np.select([i["product_id_num"].notna(), rule_pid.notna()], ["SOURCE", "RULE"], "UNRESOLVED")
    i["host_key"] = i["host_name"].str.strip().str.lower()
    i["_id_num"] = pd.to_numeric(i["installation_id"], errors="coerce")
    i, n_m = L.dedupe(
        i,
        "license_installations",
        ["host_key", "raw_product_name", "install_date", "core_count", "license_model", "environment"],
        order_by=["_id_num"],
    )
    vms = silver_cost[
        silver_cost["service_name"].isin(["Virtual Machines", "Compute Engine"]) & silver_cost["resource_name"].notna()
    ]
    host_last = vms.groupby(vms["resource_name"].str.lower())["charge_date"].max()
    payg = set(
        silver_cost.loc[silver_cost["service_name"] == "Virtual Machines Licenses", "resource_name"]
        .dropna()
        .str.lower()
    )
    i["cores"] = pd.to_numeric(i["core_count"], errors="coerce")
    i["host_in_cloud"] = i["host_key"].isin(host_last.index)
    i["double_licensing"] = (
        i["host_key"].isin(payg) & (i["license_model"] == "BYOL") & i["product_id_resolved"].between(1, 4)
    )
    inst = (
        i[
            [
                "installation_id",
                "host_name",
                "host_key",
                "raw_product_name",
                "product_id_resolved",
                "product_method",
                "cores",
                "license_model",
                "environment",
                "install_date",
                "last_seen_date",
                "host_in_cloud",
                "double_licensing",
                "_row_hash",
            ]
        ]
        .rename(columns={"product_id_resolved": "product_id"})
        .reset_index(drop=True)
    )
    e["end_dt"] = pd.to_datetime(e["end_date"], errors="coerce")
    ents = pd.DataFrame(
        {
            "entitlement_id": e["entitlement_id"].astype(int),
            "product_id": e["product_id"].astype(int),
            "quantity_cores": e["quantity"].astype(int),
            "unit_cost_usd": e["unit_cost_usd"].astype(float),
            "license_model": e["license_model"],
            "is_expired": e["end_dt"] < AS_OF,
            "_row_hash": e["_row_hash"],
        }
    )
    prods = p[["product_id", "product_name", "product_family", "edition", "license_metric", "_row_hash"]].copy()
    L.log_step(
        "silver", "license_products", "license_products", "silver_license_products", rows_out=len(prods), rows_in=len(p)
    )
    L.log_step(
        "silver",
        "license_entitlements",
        "license_entitlements",
        "silver_license_entitlements",
        rows_out=len(ents),
        rows_in=len(e),
    )
    L.log_step(
        "silver",
        "license_installations",
        "installations",
        "silver_license_installations",
        rows_out=len(inst),
        rows_in=len(b.tables["installations"]),
        merged=n_m,
    )
    return prods, ents, inst
