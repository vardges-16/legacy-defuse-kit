"""Load the generated legacy systems as Bronze: exactly as delivered (all text), plus lineage and a row hash.

Mirrors what Fabric sees: the Snowflake and Azure SQL tables arrive through Mirroring (one table per
source table, column names lower-cased by ``bronze()``), the VM Backup files through ``nb_bronze_files``
(one manifest row per file, schema-drift aliases, a completeness gap per missing daily file).
"""

from __future__ import annotations

import datetime as dt
from dataclasses import dataclass, field
from pathlib import Path

import pandas as pd

from .hashing import data_columns, file_sha256, hash_columns
from .ledger import Ledger
from .parsing import num

ALIASES = {"backupsizegb": "backup_size_gb"}  # drifted column name -> canonical name

# FOCUS columns Silver needs; the row hash and the content hash are taken over ALL columns first
COST_KEEP = [
    "x_exportrunid",
    "chargeperiodstart",
    "billingperiodstart",
    "billedcost",
    "effectivecost",
    "listcost",
    "contractedcost",
    "consumedquantity",
    "providername",
    "subaccountid",
    "subaccountname",
    "resourceid",
    "resourcename",
    "resourcetype",
    "x_resourcegroupname",
    "tags",
    "servicename",
    "servicecategory",
    "chargecategory",
    "chargefrequency",
    "pricingcategory",
    "regionid",
    "billingaccountname",
    "commitmentdiscountname",
    "consumedunit",
    "skupricedetails",
]


@dataclass
class Bronze:
    tables: dict[str, pd.DataFrame] = field(default_factory=dict)
    inputs: dict[str, str] = field(default_factory=dict)  # relative file path -> sha256
    source_rows: dict[str, int] = field(default_factory=dict)  # entity -> rows in the source system
    source_amounts: dict[str, float] = field(default_factory=dict)


def _read(path: Path) -> pd.DataFrame:
    df = pd.read_csv(path, dtype=str, keep_default_na=False)
    return df.replace({"": None})


def _prepare(df: pd.DataFrame, source_file: str | None = None) -> pd.DataFrame:
    """Row hash over the data columns as delivered, then lower-cased names (``bronze()``)."""
    df = df.copy()
    if source_file is not None:
        df["_source_file"] = source_file
    df["_row_hash"] = hash_columns(df, data_columns(df))
    df.columns = [c.lower() for c in df.columns]
    return df


def load(data_dir: str | Path, ledger: Ledger) -> Bronze:
    root = Path(data_dir)
    b = Bronze()

    def track(p: Path):
        b.inputs[str(p.relative_to(root))] = file_sha256(p)

    # --- Snowflake COST.FOCUS_COST (one table, many monthly export files) -------------------------------
    frames = []
    for p in sorted((root / "snowflake/cost").glob("*.csv")):
        track(p)
        df = _read(p)
        df["_source_file"] = p.name
        cols = data_columns(df)
        df["_row_hash"] = hash_columns(df, cols)
        content_cols = [c for c in cols if c.lower() not in ("x_exportrunid", "metadata$row_id")]
        df["_content_hash"] = hash_columns(df, content_cols)
        df.columns = [c.lower() for c in df.columns]
        frames.append(df[[c for c in COST_KEEP if c in df.columns] + ["_source_file", "_row_hash", "_content_hash"]])
    cost = pd.concat(frames, ignore_index=True)
    b.tables["FOCUS_COST"] = cost
    b.source_rows["cost"], b.source_amounts["cost"] = len(cost), round(float(num(cost["billedcost"]).sum()), 2)

    # --- Snowflake CMDB and FIN, Azure SQL license tables (mirrored: one table each) -------------------
    single = {
        "ASSETS": ("snowflake/cmdb/assets.csv", "cmdb_assets"),
        "ASSET_GROUPS": ("snowflake/cmdb/asset_groups.csv", "cmdb_asset_groups"),
        "BUDGET": ("snowflake/fin/financial_budget.csv", "budget"),
        "license_products": ("azure_sql/license_products.csv", "license_products"),
        "license_entitlements": ("azure_sql/license_entitlements.csv", "license_entitlements"),
        "installations": ("azure_sql/installations.csv", "license_installations"),
    }
    for name, (rel, entity) in single.items():
        p = root / rel
        track(p)
        df = _prepare(_read(p))
        b.tables[name] = df
        b.source_rows[entity] = len(df)
    b.source_amounts["budget"] = round(float(num(b.tables["BUDGET"]["budget_cost"]).sum()), 2)

    # --- VM Backup files (nb_bronze_files): manifest, drift aliases, completeness ----------------------
    for folder, name, entity in (
        ("jobs", "backup_jobs", "vm_backup_jobs"),
        ("storage", "backup_storage", "vm_backup_storage"),
    ):
        frames = []
        files = sorted((root / "vm_backups" / folder).glob("*.csv"))
        for p in files:
            track(p)
            raw = _read(p)
            header = list(raw.columns)
            version = "v2" if any(c.lower() in ALIASES for c in header) else "v1"
            raw.columns = [ALIASES.get(c.lower(), c.lower()) for c in header]
            raw["_schema_version"] = version
            df = _prepare(raw, p.name)
            frames.append(df)
            ledger.manifest.append(
                dict(
                    run_id=ledger.run_id,
                    entity=entity,
                    file_name=p.name,
                    bytes=p.stat().st_size,
                    row_count=len(df),
                    schema_version=version,
                    header=",".join(header),
                )
            )
        out = pd.concat(frames, ignore_index=True)
        b.tables[name] = out
        b.source_rows[entity] = sum(m["row_count"] for m in ledger.manifest if m["entity"] == entity)
        amount = round(float(num(out["storage_cost_usd"]).sum()), 2) if "storage_cost_usd" in out else None
        if amount is not None:
            b.source_amounts[entity] = amount
        ledger.log_step(
            "bronze",
            entity,
            f"vm-backups/{folder}",
            f"bkp.{name}",
            rows_out=len(out),
            rows_in=len(out),
            amount=amount,
            file_count=len(files),
        )
        if folder == "jobs":
            days = sorted(dt.date(int(p.name[12:16]), int(p.name[16:18]), int(p.name[18:20])) for p in files)
            expected = {days[0] + dt.timedelta(i) for i in range((days[-1] - days[0]).days + 1)}
            for d in sorted(expected - set(days)):
                ledger.log_gap(entity, "MISSING_DAILY_FILE", d.isoformat(), f"backup_jobs_{d:%Y%m%d}.csv not delivered")

    # --- mirrored tables: log what arrived --------------------------------------------------------------
    for entity, name, amount_col in (
        ("cost", "FOCUS_COST", "billedcost"),
        ("cmdb_assets", "ASSETS", None),
        ("cmdb_asset_groups", "ASSET_GROUPS", None),
        ("budget", "BUDGET", "budget_cost"),
        ("license_products", "license_products", None),
        ("license_entitlements", "license_entitlements", None),
        ("license_installations", "installations", None),
    ):
        df = b.tables[name]
        amt = round(float(num(df[amount_col]).sum()), 2) if amount_col else None
        ledger.log_step("bronze", entity, name, name, rows_out=len(df), rows_in=len(df), amount=amt)
    return b
