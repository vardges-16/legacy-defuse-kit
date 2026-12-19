"""Source-to-target mapping: drift check against the code, and Markdown rendering.

The mapping (``mapping/source_to_target.yaml``) is the single place that says where every Silver column
comes from. ``check_against_code`` fails when it drifts from what the pipeline actually writes:

* a Silver column missing from its Fabric notebook or from the offline replay (``src/ldk/silver.py``);
* a Gold column missing from ``sql/wh_gold/usp_build_gold.sql``;
* a defect id that does not exist in the answer keys.
"""

from __future__ import annotations

import csv
import re
from pathlib import Path

import yaml


def _load(path) -> dict:
    return yaml.safe_load(Path(path).read_text(encoding="utf-8"))


def _has(text: str, word: str) -> bool:
    return re.search(rf"(?<![A-Za-z0-9_]){re.escape(word)}(?![A-Za-z0-9_])", text) is not None


def _defects(root: Path) -> set[str]:
    ids = set()
    for p in (root / "answer-keys").glob("*/answer_key.csv"):
        with p.open(encoding="utf-8") as f:
            ids |= {r["defect_id"] for r in csv.DictReader(f)}
    return ids


def check_against_code(mapping_path, root) -> list[str]:
    root, m = Path(root), _load(mapping_path)
    notebooks = {
        p.parent.name.split(".")[0]: p.read_text(encoding="utf-8")
        for p in (root / "fabric").rglob("notebook-content.py")
    }
    replay = (root / "src/ldk/silver.py").read_text(encoding="utf-8")
    gold_sql = (root / "sql/wh_gold/usp_build_gold.sql").read_text(encoding="utf-8")
    known = _defects(root)
    problems = []
    allowed = {"target", "source", "rule", "dq", "table", "action", "reason", "gap_type", "column"}
    for e in m["entities"]:
        for k in ("columns", "row_rules", "completeness", "gold_rules"):
            for r in e.get(k, []):
                if set(r) - allowed:
                    problems.append(
                        f"{e['entity']}: unexpected keys {sorted(set(r) - allowed)} (unquoted comma in YAML?)"
                    )
        nb = e["silver"]["notebook"]
        if nb not in notebooks:
            problems.append(f"{e['entity']}: notebook {nb} not found")
            continue
        used = [
            d
            for r in e.get("row_rules", []) + e.get("columns", []) + e.get("completeness", []) + e.get("gold_rules", [])
            for d in r.get("dq", [])
        ]
        for g in e.get("gold_rules", []):
            if not (_has(gold_sql, g["table"]) and _has(gold_sql, g["column"])):
                problems.append(f"{e['entity']}: gold rule column {g['table']}.{g['column']} not in usp_build_gold")
        problems += [f"{e['entity']}: defect id {d} not in the answer keys" for d in used if d not in known]
        for c in e["columns"]:
            t = c["target"]
            if not _has(notebooks[nb], t):
                problems.append(f"{e['entity']}.{t}: not written by {nb}")
            if not _has(replay, t):
                problems.append(f"{e['entity']}.{t}: not produced by the offline replay (src/ldk/silver.py)")
    for table, cols in m.get("gold_columns", {}).items():
        if not _has(gold_sql, table):
            problems.append(f"gold {table}: table not built by usp_build_gold")
        problems += [f"gold {table}.{c}: column not in usp_build_gold" for c in cols if not _has(gold_sql, c)]
    return problems


def _tbl(rows, head) -> list[str]:
    esc = lambda x: str(x if x is not None else "").replace("|", "\\|")  # noqa: E731
    return ["| " + " | ".join(head) + " |", "|" + "---|" * len(head)] + [
        "| " + " | ".join(esc(c) for c in r) + " |" for r in rows
    ]


def _dq(ids) -> str:
    return ", ".join(ids or [])


def render(mapping_path, out_path, root=None, evidence=None) -> None:
    root = Path(root or Path(mapping_path).resolve().parents[1])
    m = _load(mapping_path)
    out = [
        "# Source-to-target mapping",
        "",
        "Generated from [`mapping/source_to_target.yaml`](../../mapping/source_to_target.yaml) by `make s2t`. "
        "Do not edit by hand: CI fails when the YAML and the code drift apart.",
        "",
        "Layers: **Source** (legacy system) → **Bronze** (as delivered, plus `_row_hash`, `_source_file`, `_ingested_at`) "
        "→ **Silver** (typed, de-duplicated, attributed; bad rows quarantined with a reason) → **Gold** (`wh_gold` star schema). "
        "`dq` lists the planted defects (see [DQ rules](dq-rules.md)) each rule handles.",
        "",
        "## Overview",
        "",
    ]
    out += _tbl(
        [
            [
                f"[{e['entity']}](#{e['entity'].replace('_', '-')})",
                f"{e['source']['system']} `{e['source']['object']}`",
                e["source"]["load"],
                f"`{e['silver']['table']}`",
                ", ".join(f"`{g.split('.')[-1]}`" for g in e["gold"]) or "-",
            ]
            for e in m["entities"]
        ],
        ["Entity", "Source", "Load", "Silver", "Gold"],
    )
    for e in m["entities"]:
        s = e["silver"]
        out += [
            "",
            f"## {e['entity']}",
            "",
            f"- **Source:** {e['source']['system']} `{e['source']['object']}` ({e['source']['format']}), via {e['source']['load']}",
            f"- **Bronze:** `{e['bronze']}`",
            f"- **Silver:** `{s['table']}` written by `{s['notebook']}`; grain: {s['grain']}"
            + (f"; key: `{s['key']}`" if s.get("key") else ""),
            f"- **Gold:** {', '.join(f'`{g}`' for g in e['gold']) or 'none (reference data)'}",
            "",
        ]
        if e.get("row_rules"):
            out += ["**Row rules** (every Bronze row ends in Silver, the quarantine or the merge log):", ""]
            out += _tbl(
                [[r["rule"], r["action"], f"`{r.get('reason', '')}`", _dq(r.get("dq"))] for r in e["row_rules"]],
                ["Rule", "Action", "Reason code", "dq"],
            ) + [""]
        out += ["**Columns:**", ""]
        out += _tbl(
            [
                [
                    f"`{c['target']}`" + (f" ({c['table']})" if c.get("table") else ""),
                    c["source"],
                    c["rule"],
                    _dq(c.get("dq")),
                ]
                for c in e["columns"]
            ],
            ["Target", "Source", "Rule", "dq"],
        )
        if e.get("gold_rules"):
            out += [
                "",
                "**Gold rules:** "
                + "; ".join(f"`{g['table']}.{g['column']}`: {g['rule']} ({_dq(g.get('dq'))})" for g in e["gold_rules"]),
            ]
        if e.get("completeness"):
            out += [
                "",
                "**Completeness:** "
                + "; ".join(f"{g['rule']} → `{g['gap_type']}` ({_dq(g.get('dq'))})" for g in e["completeness"]),
            ]
    out += ["", "## Gold columns", ""]
    out += _tbl(
        [[f"`{t}`", ", ".join(f"`{c}`" for c in cols)] for t, cols in m.get("gold_columns", {}).items()],
        ["Table", "Columns"],
    )
    Path(out_path).parent.mkdir(parents=True, exist_ok=True)
    Path(out_path).write_text("\n".join(out) + "\n", encoding="utf-8")


SYSTEM_OF = {
    "cost": "Snowflake COST",
    "financial": "Snowflake FIN",
    "cmdb": "Snowflake CMDB",
    "license": "Azure SQL license",
    "vm-backups": "VM backup files",
}
ENTITY_OF = {"cost": "cost", "financial": "budget", "license": "license_installations", "vm-backups": "vm_backup_jobs"}


def render_dq(mapping_path, out_path, root, evidence_dir=None) -> None:
    """DQ rules catalogue: planted defect -> pipeline rule -> outcome in the last replay."""
    import pandas as pd

    root, m = Path(root), _load(mapping_path)
    handled: dict[str, list[tuple[str, str, str]]] = {}
    for e in m["entities"]:
        for kind, items in (
            ("row", e.get("row_rules", [])),
            ("column", e["columns"]),
            ("gap", e.get("completeness", [])),
            ("gold", e.get("gold_rules", [])),
        ):
            for r in items:
                what = {
                    "column": f"`{r.get('target')}`: {r['rule']}",
                    "gold": f"Gold `{r.get('table')}.{r.get('column')}`: {r['rule']}",
                }.get(kind, r["rule"])
                code = r.get("reason") or r.get("gap_type") or ""
                for d in r.get("dq", []):
                    handled.setdefault(d, []).append((e["entity"], what, code))
    ev = Path(evidence_dir) if evidence_dir else None
    counts: dict[tuple[str, str], int] = {}
    if ev and ev.exists():
        for name, col in (("quarantined", "reason_code"), ("merges", "reason_code"), ("gaps", "gap_type")):
            f = ev / f"{name}.csv"
            if f.exists() and f.stat().st_size > 1:
                df = pd.read_csv(f)
                for (ent, code), n in df.groupby(["entity", col]).size().items():
                    counts[(ent, code)] = int(n)
    rows, missing = [], []
    for p in sorted((root / "answer-keys").glob("*/answer_key.csv")):
        sys_ = p.parent.name
        with p.open(encoding="utf-8") as f:
            recs = list(csv.DictReader(f))
        seen: dict[str, dict] = {}
        for r in recs:
            s = seen.setdefault(
                r["defect_id"],
                {"n": 0, "action": r["expected_action"], "detail": r["detail"], "table": r["table_name"]},
            )
            s["n"] += 1
        for d, s in sorted(seen.items()):
            if d == "FACT":
                continue
            h = (
                handled.get(d)
                if not (sys_ == "vm-backups" and d.startswith("D"))
                else handled.get(d) and [x for x in handled[d] if x[0].startswith("vm_")]
            )
            if sys_ == "license" and d.startswith("D"):
                h = [x for x in handled.get(d, []) if x[0].startswith("license")]
            if not h:
                missing.append(f"{sys_} {d}")
            rule = "<br>".join(f"{x[0]}: {x[1]}" for x in h) if h else "**not mapped**"
            code = ", ".join(sorted({x[2] for x in h if x[2]})) if h else ""
            run = ", ".join(f"{counts[(x[0], x[2])]:,}" for x in (h or []) if (x[0], x[2]) in counts) or (
                "flag column" if h else ""
            )
            detail = re.sub(r"\s+", " ", s["detail"])[:110]
            rows.append(
                [
                    f"{SYSTEM_OF[sys_]}",
                    f"**{d}**",
                    detail,
                    s["action"],
                    f"{s['n']:,}",
                    rule,
                    f"`{code}`" if code else "",
                    run,
                ]
            )
    out = [
        "# Data-quality rules catalogue",
        "",
        "Every defect planted in the legacy data (`answer-keys/*/answer_key.csv`), the pipeline rule that handles it, and what the "
        "last offline replay did. Generated by `make s2t` from the [source-to-target mapping](source-to-target.md) and the "
        "replay evidence in [`evidence/replay/evidence`](../../evidence/replay/evidence).",
        "",
        "- **Planted** counts answer-key rows (a row can stand for a whole file or cost center).",
        "- **This run** counts rows the replay quarantined, merged or logged as a gap with that reason code. "
        "`in-column fix or flag` means the rule corrects a value or sets a Silver flag, without moving the row.",
        "- AI-classify rules run in Fabric only (gated `ai.classify` + `ai.similarity`); the offline replay leaves those values "
        "`UNRESOLVED` and never adds, drops or merges a row because of AI.",
        "",
    ]
    out += _tbl(
        rows,
        [
            "System",
            "Defect",
            "What was planted",
            "Expected",
            "Planted",
            "Pipeline rule",
            "Reason / gap code",
            "This run",
        ],
    )
    if missing:
        out += ["", "Not mapped yet: " + ", ".join(missing)]
    Path(out_path).write_text("\n".join(out) + "\n", encoding="utf-8")
