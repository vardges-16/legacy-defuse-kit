"""KPI catalogue and Gold data dictionary, generated from the semantic model's TMDL files.

The Power BI model ``sm_finops`` (``fabric/06_intelligence/sm_finops.SemanticModel``) is the source: every
measure's ``///`` description, DAX, display folder and format, and every table's columns. ``--check``
fails when the committed Markdown no longer matches the model (docs-drift gate).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

MODEL = Path("fabric/06_intelligence/sm_finops.SemanticModel/definition")


@dataclass
class Table:
    name: str
    source: str = ""
    columns: list[dict] = field(default_factory=list)
    measures: list[dict] = field(default_factory=list)


def _unquote(s: str) -> str:
    s = s.strip()
    return s[1:-1].replace("''", "'") if s.startswith("'") and s.endswith("'") else s


def parse_table(text: str) -> Table:
    lines = text.splitlines()
    t = Table(_unquote(lines[0].split(" ", 1)[1]))
    doc: list[str] = []
    cur: dict | None = None
    for i, raw in enumerate(lines[1:], 1):
        line = raw.rstrip()
        depth = len(line) - len(line.lstrip("\t"))
        s = line.strip()
        if depth == 1 and s.startswith("sourceLineageTag:"):
            t.source = s.split(":", 1)[1].strip()
        if depth == 1 and s.startswith("///"):
            doc.append(s[3:].strip())
            continue
        if depth == 1 and (s.startswith("measure ") or s.startswith("column ")):
            kind, rest = s.split(" ", 1)
            name, _, expr = rest.partition("=")
            cur = {"kind": kind, "name": _unquote(name), "description": " ".join(doc), "expression": expr.strip()}
            doc = []
            if kind == "measure" and not cur["expression"]:
                body = []
                for nxt in lines[i + 1 :]:
                    if len(nxt) - len(nxt.lstrip("\t")) >= 3 and nxt.strip():
                        body.append(nxt.strip())
                    else:
                        break
                cur["expression"] = " ".join(body)
            (t.measures if kind == "measure" else t.columns).append(cur)
            continue
        if depth == 1:
            cur, doc = None, []
        elif depth == 2 and cur is not None and ":" in s:
            k, v = s.split(":", 1)
            if k in ("dataType", "displayFolder", "formatString", "sourceColumn"):
                cur[k] = v.strip()
        elif depth == 2 and cur is not None and s == "isHidden":
            cur["hidden"] = True
    return t


def load(root: Path) -> list[Table]:
    return [parse_table(p.read_text(encoding="utf-8")) for p in sorted((root / MODEL / "tables").glob("*.tmdl"))]


def _esc(s) -> str:
    return str(s or "").replace("|", "\\|").replace("\n", " ")


def render_kpis(tables: list[Table]) -> str:
    ms = [(t.name, m) for t in tables for m in t.measures]
    out = [
        "# KPI catalogue",
        "",
        f"All {len(ms)} measures of the Direct Lake model `sm_finops`, generated from its TMDL by `make catalog`. "
        "Descriptions are the model's own (`///`), so Copilot, the data agent and report users see the same text.",
        "",
        "Cost measures use FOCUS **EffectiveCost** (chargeback view) unless the name says *Billed* "
        "(invoice view, used only to reconcile with the provider's invoice).",
        "",
    ]
    folders: dict[str, list] = {}
    for tname, m in ms:
        folders.setdefault(m.get("displayFolder", "Other"), []).append((tname, m))
    for f in sorted(folders):
        out += [f"## {f}", "", "| Measure | Definition | DAX | Home table |", "|---|---|---|---|"]
        for tname, m in sorted(folders[f], key=lambda x: x[1]["name"]):
            dax = m["expression"] if len(m["expression"]) <= 160 else m["expression"][:157] + "…"
            out.append(f"| **{_esc(m['name'])}** | {_esc(m['description'])} | `{_esc(dax)}` | `{tname}` |")
        out.append("")
    return "\n".join(out)


ALIASES = {
    "date_key": "Calendar date (from charge_date or job_date); joins dim_date.",
    "month_start": "First day of the month; joins dim_date.month_start.",
    "cost_center_code": "4-digit finance cost center (leading zeros restored).",
}


def _rules(root: Path) -> dict[str, str]:
    import yaml

    m = yaml.safe_load((root / "mapping/source_to_target.yaml").read_text(encoding="utf-8"))
    out: dict[str, str] = {}
    for e in m["entities"]:
        for c in e["columns"]:
            out.setdefault(c["target"], f"{c['rule']} (from {e['entity']} `{c['source']}`)")
    return out


def render_dictionary(tables: list[Table], rules: dict[str, str] | None = None) -> str:
    rules = {**(rules or {}), **ALIASES}
    out = [
        "# Gold data dictionary",
        "",
        "Tables of the semantic model `sm_finops` (Direct Lake on OneLake). Gold tables are built by "
        "`sql/wh_gold/usp_build_gold.sql` in the warehouse `wh_gold`; `meta_*` tables come from the Trust Ledger "
        "lakehouse `lh_trust`. Generated from TMDL by `make catalog`. Column lineage back to the sources: "
        "[source-to-target mapping](source-to-target.md).",
        "",
        "| Table | Kind | Columns | Measures |",
        "|---|---|---|---|",
    ]
    for t in tables:
        kind = "fact" if t.name.startswith("fact") else "dimension" if t.name.startswith("dim") else "trust"
        out.append(f"| [{t.name}](#{t.name.replace('_', '-')}) | {kind} | {len(t.columns)} | {len(t.measures)} |")
    for t in tables:
        out += [
            "",
            f"## {t.name}",
            "",
            f"Source: `{t.source or t.name}`",
            "",
            "| Column | Type | Visible | Description |",
            "|---|---|---|---|",
        ]
        for c in t.columns:
            out.append(
                f"| `{c['name']}` | {c.get('dataType', '')} | {'' if c.get('hidden') else 'yes'} | {_esc(c['description'] or rules.get(c['name'], ''))} |"
            )
    return "\n".join(out)


def run(root: Path, out_dir: Path, check: bool = False) -> list[str]:
    tables = load(root)
    files = {
        out_dir / "kpi-catalogue.md": render_kpis(tables) + "\n",
        out_dir / "gold-data-dictionary.md": render_dictionary(tables, _rules(root)) + "\n",
    }
    stale = []
    for p, text in files.items():
        if check:
            if not p.exists() or p.read_text(encoding="utf-8") != text:
                stale.append(str(p))
        else:
            p.write_text(text, encoding="utf-8")
    return stale


def count_measures(root: Path) -> int:
    return sum(len(t.measures) for t in load(root))
