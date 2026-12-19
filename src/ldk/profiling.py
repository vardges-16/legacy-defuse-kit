"""Data profiling of the five legacy systems, as delivered (before any cleansing).

For every table and column: inferred type, nulls, distinct values, how many values do not fit the
inferred type, min and max, and the most frequent values. Personal data (owner names and emails) is
never printed: only counts. Output: one Markdown page per system plus ``profile.json`` for tools.
"""

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd

from .parsing import num, parse_date, parse_ts

PII = {"owner_name", "owner_email"}
SYSTEMS = {
    "snowflake-cost": ("Snowflake COST - FOCUS 1.2 billing exports", {"FOCUS_COST": "snowflake/cost/*.csv"}),
    "snowflake-cmdb": (
        "Snowflake CMDB - ServiceNow-style asset register",
        {"ASSETS": "snowflake/cmdb/assets.csv", "ASSET_GROUPS": "snowflake/cmdb/asset_groups.csv"},
    ),
    "snowflake-fin": ("Snowflake FIN - budget plan", {"BUDGET": "snowflake/fin/financial_budget.csv"}),
    "azure-sql-license": (
        "Azure SQL - license inventory",
        {
            "license_products": "azure_sql/license_products.csv",
            "license_entitlements": "azure_sql/license_entitlements.csv",
            "installations": "azure_sql/installations.csv",
        },
    ),
    "vm-backups": (
        "Azure Backup report files (OneLake shortcut)",
        {"backup_jobs": "vm_backups/jobs/*.csv", "backup_storage": "vm_backups/storage/*.csv"},
    ),
}


def _read(root: Path, pattern: str) -> tuple[pd.DataFrame, int, list[str]]:
    files = sorted(root.glob(pattern))
    frames, headers = [], set()
    for f in files:
        df = pd.read_csv(f, dtype=str, keep_default_na=False, na_values=[""])
        headers.add(tuple(df.columns))
        df.columns = [c.lower() for c in df.columns]
        frames.append(df)
    variants = [", ".join(h) for h in headers] if len(headers) > 1 else []
    return pd.concat(frames, ignore_index=True), len(files), variants


def _kind(s: pd.Series) -> tuple[str, pd.Series]:
    """Inferred type and the values that do not fit it."""
    v = s.dropna()
    if v.empty:
        return "empty", v
    if (num(v).notna().mean()) >= 0.95:
        return "number", v[num(v).isna()]
    ts = parse_ts(v)
    if ts.notna().mean() >= 0.95:
        iso = v.str.match(r"^\d{4}-\d{2}-\d{2}")
        return ("timestamp" if v.str.len().max() > 10 else "date"), v[ts.isna() | ~iso]
    d, _ = parse_date(v)
    if d.notna().mean() >= 0.95:
        return "date", v[d.isna() | ~v.str.match(r"^\d{4}-\d{2}-\d{2}$")]
    if v.str.startswith("{").mean() >= 0.95:
        return "json", v[~v.str.startswith("{")]
    return "text", v.iloc[0:0]


def profile_column(name: str, s: pd.Series) -> dict:
    kind, bad = _kind(s)
    v = s.dropna()
    out = {
        "column": name,
        "type": kind,
        "nulls": int(s.isna().sum()),
        "null_pct": round(100 * s.isna().mean(), 2),
        "distinct": int(v.nunique()),
        "nonconforming": int(len(bad)),
        "examples_nonconforming": [],
        "top": [],
    }
    if name in PII:
        out["pii"] = True
        if name == "owner_email":
            out["nonconforming"] = int((~v.str.match(r"^[^@\s]+@[^@\s]+\.[a-z]{2,}$")).sum())
        return out
    out["examples_nonconforming"] = [str(x)[:40] for x in pd.unique(bad)[:3]]
    if kind == "number":
        n = num(v)
        out.update(
            min=float(n.min()),
            max=float(n.max()),
            sum=round(float(n.sum()), 2),
            negatives=int((n < 0).sum()),
            zeros=int((n == 0).sum()),
        )
        if name.endswith(("_code", "_id", "cost_center")) and v.str.len().nunique() > 1:
            out["code_lengths"] = sorted(int(x) for x in v.str.len().unique())
    elif kind in ("date", "timestamp"):
        t = parse_ts(v)
        cut = 19 if kind == "timestamp" else 10
        out.update(min=str(t.min())[:cut], max=str(t.max())[:cut])
    if out["distinct"] <= 50 or kind == "text":
        vc = v.value_counts().head(5)
        out["top"] = [[str(k)[:40], int(c)] for k, c in vc.items()]
    if kind == "text":
        lens = v.str.len()
        out["case_variants"] = int(v.nunique() - v.str.strip().str.lower().nunique())
        out.update(min_len=int(lens.min()), max_len=int(lens.max()))
    return out


def profile_table(df: pd.DataFrame, keys: list[str]) -> dict:
    dup_full = int(df.duplicated().sum())
    t = {
        "rows": len(df),
        "columns": len(df.columns),
        "duplicate_rows": dup_full,
        "columns_profile": [profile_column(c, df[c]) for c in df.columns],
    }
    for k in keys:
        if k in df.columns:
            t[f"duplicate_{k}"] = int(df[k].dropna().duplicated().sum())
    return t


KEYS = {
    "FOCUS_COST": [],
    "ASSETS": ["asset_id"],
    "ASSET_GROUPS": ["asset_group_id", "application_asset_id"],
    "BUDGET": [],
    "license_products": ["product_id"],
    "license_entitlements": ["entitlement_id"],
    "installations": ["installation_id"],
    "backup_jobs": ["job_id"],
    "backup_storage": [],
}


def _md_table(rows: list[list], head: list[str]) -> str:
    esc = lambda x: str(x).replace("|", "\\|").replace("\n", " ")  # noqa: E731
    return "\n".join(
        ["| " + " | ".join(head) + " |", "|" + "---|" * len(head)]
        + ["| " + " | ".join(esc(c) for c in r) + " |" for r in rows]
    )


def _render(slug: str, title: str, tables: dict) -> str:
    out = [
        f"# Profile: {title}",
        "",
        "Generated by `ldk profile` from the delivered files (seed 42), before any cleansing. "
        "Personal data is shown as counts only. See [the profiling index](README.md) for how to read it.",
        "",
    ]
    for name, t in tables.items():
        out += [
            f"## {name}",
            "",
            f"- Files: {t['files']}  ·  rows: {t['rows']:,}  ·  columns: {t['columns']}  ·  "
            f"exact duplicate rows: {t['duplicate_rows']:,}",
        ]
        out += [
            f"- Duplicate `{k[10:]}` values: {v:,}"
            for k, v in t.items()
            if k.startswith("duplicate_") and k != "duplicate_rows"
        ]
        if t["header_variants"]:
            out += ["- **Header drift**: files use different headers:"] + [f"  - `{h}`" for h in t["header_variants"]]
        out.append("")
        rows = []
        for c in t["columns_profile"]:
            rng = f"{c.get('min', '')} … {c.get('max', '')}" if "min" in c else ""
            notes = []
            if c.get("pii"):
                notes.append("PII: hashed in Silver")
            if c.get("code_lengths"):
                notes.append(f"code length varies {c['code_lengths']}: leading zeros lost?")
            if c.get("negatives"):
                notes.append(f"{c['negatives']} negative")
            if c.get("zeros") and c["column"] in ("backup_size_gb", "budget_cost"):
                notes.append(f"{c['zeros']} zero")
            if c.get("case_variants"):
                notes.append(f"{c['case_variants']} case/space variants")
            if c["examples_nonconforming"]:
                notes.append("e.g. " + ", ".join(f"`{x}`" for x in c["examples_nonconforming"]))
            top = ", ".join(f"{k} ({n:,})" for k, n in c["top"][:3]) if c["top"] else ""
            rows.append(
                [
                    f"`{c['column']}`",
                    c["type"],
                    f"{c['null_pct']}%",
                    f"{c['distinct']:,}",
                    f"{c['nonconforming']:,}" if c["nonconforming"] else "",
                    rng,
                    top,
                    "; ".join(notes),
                ]
            )
        out += [_md_table(rows, ["Column", "Type", "Null", "Distinct", "Off-type", "Range", "Top values", "Notes"]), ""]
    return "\n".join(out)


def run_profile(data_dir: str | Path, out_dir: str | Path) -> dict:
    root, out = Path(data_dir), Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    result = {}
    for slug, (title, tables) in SYSTEMS.items():
        prof = {}
        for name, pattern in tables.items():
            df, files, variants = _read(root, pattern)
            prof[name] = {"files": files, "header_variants": variants, **profile_table(df, KEYS.get(name, []))}
        result[slug] = {"title": title, "tables": prof}
        (out / f"{slug}.md").write_text(_render(slug, title, prof) + "\n", encoding="utf-8")
        print(f"profiled {slug}: " + ", ".join(f"{n} {t['rows']:,} rows" for n, t in prof.items()))
    (out / "profile.json").write_text(json.dumps(result, indent=1, default=str) + "\n", encoding="utf-8")
    return result
