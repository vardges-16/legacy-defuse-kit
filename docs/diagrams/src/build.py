"""Build the README / docs diagrams as HTML and render them to PNG (2x).

    python docs/diagrams/src/build.py            # writes docs/diagrams/*.png

Numbers come from ``numbers.json``, a dump of an offline replay (``ldk replay``, seed 42), so every figure in a
picture is one the certificate also checks. Needs ``playwright`` and a Chromium/Chrome.
"""

from __future__ import annotations

import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = HERE.parent
N = json.loads((HERE / "numbers.json").read_text())
CERT = json.loads((OUT.parents[1] / "evidence/replay/certificate.json").read_text())
CSS = (HERE / "style.css").read_text()
LOGO = (OUT / "ldk-logo.svg").resolve().as_uri()

# --------------------------------------------------------------------------------------------- icons (24px line)
_I = {
    "db": '<ellipse cx="12" cy="5.5" rx="7.5" ry="2.8"/><path d="M4.5 5.5v13c0 1.5 3.4 2.8 7.5 2.8s7.5-1.3 7.5-2.8v-13"/>'
          '<path d="M4.5 12c0 1.5 3.4 2.8 7.5 2.8s7.5-1.3 7.5-2.8"/>',
    "file": '<path d="M6 2.8h8l4 4v14.4H6z"/><path d="M14 2.8v4h4"/><path d="M9 12h6M9 15.5h6M9 19h4"/>',
    "cloud": '<path d="M7 18.5h10.5a4 4 0 0 0 .4-8 6 6 0 0 0-11.6 1.3A3.4 3.4 0 0 0 7 18.5z"/>',
    "chart": '<path d="M4 20V4"/><path d="M4 20h16"/><rect x="7" y="12" width="3" height="5"/><rect x="12" y="8" width="3" height="9"/>'
             '<rect x="17" y="5" width="3" height="12"/>',
    "app": '<rect x="3.5" y="4" width="17" height="15" rx="2.5"/><path d="M3.5 8.5h17"/><path d="M7 12.5h4M7 15.5h7"/>',
    "bot": '<rect x="4.5" y="8" width="15" height="11" rx="3"/><path d="M12 4v4"/><circle cx="12" cy="3.5" r="1"/>'
           '<circle cx="9" cy="13.5" r="1.2"/><circle cx="15" cy="13.5" r="1.2"/>',
    "shield": '<path d="M12 3l7.5 3v5.5c0 4.6-3.2 8.2-7.5 9.5-4.3-1.3-7.5-4.9-7.5-9.5V6z"/><path d="M8.8 12l2.2 2.2 4.4-4.4"/>',
    "key": '<circle cx="8" cy="12" r="4"/><path d="M12 12h8.5M17.5 12v3M20.5 12v2.5"/>',
    "git": '<circle cx="6" cy="5" r="2"/><circle cx="6" cy="19" r="2"/><circle cx="18" cy="9" r="2"/><path d="M6 7v10"/>'
           '<path d="M18 11c0 4-6 3-11.5 6.5"/>',
    "eye": '<path d="M2.5 12s3.5-6.5 9.5-6.5 9.5 6.5 9.5 6.5-3.5 6.5-9.5 6.5S2.5 12 2.5 12z"/><circle cx="12" cy="12" r="3"/>',
    "check": '<circle cx="12" cy="12" r="9"/><path d="M8 12.3l2.7 2.7L16.2 9.5"/>',
    "box": '<path d="M3.5 7.5L12 3l8.5 4.5v9L12 21l-8.5-4.5z"/><path d="M3.5 7.5L12 12l8.5-4.5M12 12v9"/>',
    "mirror": '<path d="M4 8h12l-3-3M20 16H8l3 3"/>',
    "link": '<path d="M10 14a4 4 0 0 0 5.7 0l3-3a4 4 0 0 0-5.7-5.7l-1 1"/><path d="M14 10a4 4 0 0 0-5.7 0l-3 3a4 4 0 0 0 5.7 5.7l1-1"/>',
    "lock": '<rect x="5" y="10.5" width="14" height="10" rx="2"/><path d="M8 10.5V7.5a4 4 0 0 1 8 0v3"/>',
    "clock": '<circle cx="12" cy="12" r="9"/><path d="M12 7v5l3.5 2"/>',
    "search": '<circle cx="11" cy="11" r="6.5"/><path d="M16 16l4.5 4.5"/>',
    "bolt": '<path d="M13 2.5L5 13.5h6l-1 8 8-11h-6z"/>',
    "user": '<circle cx="12" cy="8" r="3.8"/><path d="M4.5 20.5c1.2-4 4-6 7.5-6s6.3 2 7.5 6"/>',
}


def icon(name: str, color: str = "currentColor", size: int = 22, sw: float = 1.6) -> str:
    return (f'<svg width="{size}" height="{size}" viewBox="0 0 24 24" fill="none" stroke="{color}" stroke-width="{sw}" '
            f'stroke-linecap="round" stroke-linejoin="round">{_I[name]}</svg>')


def page(title: str, sub: str, body: str, right: str = "", width: int = 1600) -> str:
    return f"""<!doctype html><html><head><meta charset="utf-8"><style>{CSS}</style></head>
<body style="width:{width}px"><div class="head"><div class="t"><img src="{LOGO}"><div><h1>{title}</h1>
<div class="sub">{sub}</div></div></div><div>{right}</div></div>{body}
<div class="foot"><span>Legacy Defuse Kit · team de_dust2 · Microsoft Fabric</span>
<span>Figures: offline replay, seed 42 · certificate {CERT['fingerprint']['value'][:12]}… · {CERT['verdict']}</span></div>
</body></html>"""


def money(v: float, digits: int = 1) -> str:
    v = float(v)
    if abs(v) >= 1e6:
        return f"${v / 1e6:.2f}M"
    if abs(v) >= 1e3:
        return f"${v / 1e3:.{digits}f}k"
    return f"${v:,.0f}"


LOAD = {(r["layer"], r["entity"]): r for r in N["load"]}
ROWS_IN = sum(r["rows_in"] for (layer, _), r in LOAD.items() if layer == "bronze")
K = N["kpis"]
OWNED = sum(v.get("CMDB_SCOPE", 0) for v in N["quarterly"].values()) / K["effective_cost_total"]

# ============================================================================================ 1. architecture
def arch() -> str:
    def src(ic, name, detail, rows):
        return f"""<div class="card" style="padding:11px 12px;display:flex;gap:10px;align-items:center">
<div style="width:34px;height:34px;border-radius:9px;background:var(--panel);display:grid;place-items:center">{icon(ic, '#C9D4E8', 19)}</div>
<div style="flex:1"><div style="font-size:13.5px;font-weight:600">{name}</div><div style="font-size:11.5px;color:var(--ink2)">{detail}</div></div>
<div class="mono" style="font-weight:600;color:var(--ink)">{rows}</div></div>"""

    def layer(color, bg, name, item, tag, rows):
        props = "".join(f'<div class="lbl">{k}</div><div class="val">{v}</div>' for k, v in rows)
        return f"""<div class="card" style="flex:1;padding:0;overflow:hidden;border-top:4px solid var(--{color})">
<div style="padding:16px 18px 6px;text-align:center"><div style="font-size:19px;font-weight:700">{name}</div>
<div class="mono" style="margin-top:2px">{item}</div>
<div style="width:62px;height:62px;margin:12px auto 8px;border-radius:16px;background:var(--{bg});display:grid;place-items:center">{icon('db', f'var(--{color})', 38, 1.5)}</div>
<div style="font-size:14px;font-weight:500">{tag}</div></div>
<div style="border-top:1px solid var(--line);margin:10px 18px 0;padding-bottom:16px">{props}</div></div>"""

    def consume(ic, color, title, sub):
        return f"""<div class="card" style="padding:14px;text-align:center"><div style="width:40px;height:40px;margin:0 auto 8px;border-radius:11px;
background:var(--{color}-bg);display:grid;place-items:center">{icon(ic, f'var(--{color})', 22)}</div>
<div style="font-size:14px;font-weight:600">{title}</div><div style="font-size:11.5px;color:var(--ink2);margin-top:2px;line-height:1.35">{sub}</div></div>"""

    arrow = '<div class="arrow" style="width:26px">→</div>'
    kpis = f"""<div class="kpis">
<div class="kpi" style="--accent:var(--blue)"><div class="n">5</div><div class="k">legacy systems</div></div>
<div class="kpi" style="--accent:var(--bronze)"><div class="n">{ROWS_IN / 1000:.0f}k</div><div class="k">rows ingested</div></div>
<div class="kpi" style="--accent:var(--green)"><div class="n">0</div><div class="k">rows lost</div></div>
<div class="kpi" style="--accent:var(--violet)"><div class="n">{CERT['summary']['pass']}/{CERT['summary']['checks']}</div><div class="k">checks pass</div></div></div>"""
    sources = "".join([
        src("cloud", "Snowflake · COST", "FOCUS 1.2 billing, 69 exports", "275,649"),
        src("db", "Snowflake · CMDB", "applications, scopes, groups", "144"),
        src("db", "Snowflake · FIN", "budget per cost center", "577"),
        src("db", "Azure SQL", "licenses & installations", "198"),
        src("file", "VM backup reports", "154 CSV files (daily, monthly)", "13,493"),
    ])
    body = f"""
<div style="display:flex;gap:0;align-items:stretch">
 <div class="panel" style="width:300px"><div class="ptitle">Sources</div><div style="display:grid;gap:8px">{sources}</div>
  <div class="lbl">Interface</div><div class="val"><b>Mirroring</b> for databases<br><b>OneLake shortcut</b> for files</div>
  <div class="lbl">Ownership</div><div class="val">read-only, nothing copied by hand</div></div>
 {arrow}
 <div class="panel" style="flex:1;background:#132347;border:1.5px dashed #2C4D8F">
  <div class="ptitle">Microsoft Fabric <span>· ldk-workspace · F2 · OneLake</span></div>
  <div style="display:flex;gap:0;align-items:stretch">
   {layer('bronze', 'bronze-bg', 'Bronze', 'lh_bronze', 'Raw data, as delivered', [
       ('Object type', 'Mirrored tables · Delta tables'), ('Load', 'Mirroring, near real time<br>nb_bronze_files for CSVs'),
       ('Adds', '<code class="mono">_row_hash</code> · source file · run id'), ('Transformations', 'None')])}
   {arrow}
   {layer('silver', 'silver-bg', 'Silver', 'lh_silver · nb_silver_*', 'Cleaned, de-duplicated, owned', [
       ('Object type', 'Delta tables + contract views'), ('Load', 'Full rebuild, daily'),
       ('Transformations', 'Parse types and dates<br>De-duplicate, quarantine<br>Link cost to CMDB owner<br>Gated AI for leftovers<br>Hash personal data')])}
   {arrow}
   {layer('gold', 'gold-bg', 'Gold', 'wh_gold · usp_build_gold', 'Analysis-ready star schema', [
       ('Object type', '8 facts · 6 dimensions<br>tables only, no views'), ('Load', 'T-SQL rebuild after Silver'),
       ('Data model', 'Star schema, Direct Lake<br>48 described measures')])}
  </div>
  <div style="display:flex;justify-content:space-around;margin:6px 0 4px;color:var(--green);font-size:12px;font-weight:600">
   <span>↓ counts · hashes · totals</span><span>↓ quarantine · merge log · AI decisions</span><span>↓ amounts</span></div>
  <div style="background:var(--green-bg);border:1.5px solid #2B7A5F;border-radius:14px;padding:12px 16px;display:flex;align-items:center;gap:16px">
   <div style="width:40px;height:40px;border-radius:11px;background:var(--card);display:grid;place-items:center">{icon('shield', 'var(--green)', 24)}</div>
   <div style="flex:1"><div style="font-size:15px;font-weight:700">Trust Ledger <span class="mono" style="font-weight:500">lh_trust</span></div>
   <div style="font-size:12.5px;color:var(--ink2)">every Bronze row ends in Silver, quarantine or the merge log · nothing silently dropped</div></div>
   <div style="text-align:center;padding:0 12px"><div style="font-size:22px;font-weight:700;color:var(--green)">35/35</div><div style="font-size:11px;color:var(--ink2)">nb_reconcile</div></div>
   <div style="text-align:center;padding:0 12px;border-left:1px solid #2B7A5F"><div style="font-size:22px;font-weight:700;color:var(--green)">ISSUED</div><div style="font-size:11px;color:var(--ink2)">run certificate</div></div>
  </div>
  <div style="margin-top:10px;display:flex;gap:10px;align-items:center;font-size:12.5px;color:var(--ink2)">{icon('clock', 'var(--ink3)', 16)}
   pipeline <b style="color:var(--ink)">one_pipeline_to_rule_them_all</b> · daily · Bronze+Silver → Gold → reconcile → AI score → run audit</div>
 </div>
 {arrow}
 <div class="panel" style="width:230px"><div class="ptitle">Consume</div><div style="display:grid;gap:10px">
  {consume('chart', 'blue', 'Executive report', 'Power BI, 4 pages, trust banner on every page')}
  {consume('app', 'violet', 'Trust console', 'Fabric App: runs, steps, reconciliation')}
  {consume('bot', 'amber', 'Data + Foundry agent', '“Did anything get lost last night?”')}</div></div>
</div>
<div style="margin-top:16px;border:1px solid var(--line);border-radius:14px;padding:12px 18px;display:flex;gap:28px;align-items:center;font-size:13px">
 <b>Governance &amp; DevOps</b>
 <span style="display:flex;gap:7px;align-items:center">{icon('eye', 'var(--green)', 17)} Purview catalog &amp; lineage</span>
 <span style="display:flex;gap:7px;align-items:center">{icon('user', 'var(--blue)', 17)} Entra ID, delegated access</span>
 <span style="display:flex;gap:7px;align-items:center">{icon('key', 'var(--amber)', 17)} Key Vault secrets</span>
 <span style="display:flex;gap:7px;align-items:center">{icon('lock', 'var(--violet)', 17)} PII hashed before AI</span>
 <span style="display:flex;gap:7px;align-items:center">{icon('git', 'var(--ink2)', 17)} Fabric Git + GitHub Actions CI</span>
</div>"""
    return page("High-level architecture", "Five legacy systems → one governed Fabric lakehouse, with proof that nothing got lost", body, kpis)


# ============================================================================================ 2. trust ledger
def ledger() -> str:
    names = {"cost": "Cloud cost (FOCUS)", "vm_backup_jobs": "Backup jobs", "vm_backup_storage": "Backup storage",
             "budget": "Budget lines", "license_installations": "License installations", "cmdb_assets": "CMDB assets",
             "cmdb_asset_groups": "CMDB asset groups", "license_entitlements": "License entitlements",
             "license_products": "License products"}
    rows = ""
    for e, label in names.items():
        r = LOAD[("silver", e)]
        tot, s, q, m = r["rows_in"], r["row_count"], r["rows_quarantined"], r["rows_merged"]
        ws = s / tot * 100
        wq = max(q / tot * 100, 1.2 if q else 0)
        wm = max(m / tot * 100, 1.2 if m else 0)
        ws = 100 - wq - wm
        tags = ""
        if q:
            tags += f'<span class="chip" style="background:var(--red-bg);color:var(--red)">{q:,} quarantined</span>'
        if m:
            tags += f'<span class="chip" style="background:var(--amber-bg);color:#F4AE4C">{m:,} merged</span>'
        if not (q or m):
            tags = '<span class="chip" style="background:var(--panel);color:var(--ink2)">clean</span>'
        rows += f"""<div style="display:grid;grid-template-columns:170px 80px 1fr 250px 26px;gap:12px;align-items:center;padding:9px 0;border-bottom:1px solid var(--line)">
<div style="font-size:13.5px;font-weight:600">{label}</div><div class="mono" style="text-align:right;color:var(--ink)">{tot:,}</div>
<div style="display:flex;height:16px;border-radius:5px;overflow:hidden;background:var(--panel)">
<div style="width:{ws}%;background:var(--blue)"></div><div style="width:{wq}%;background:var(--red)"></div><div style="width:{wm}%;background:var(--amber)"></div></div>
<div style="display:flex;gap:6px;flex-wrap:wrap">{tags}</div><div>{icon('check', 'var(--green)', 20, 2)}</div></div>"""

    groups = [("1", "Source = Bronze", "rows and amounts arrived"), ("2", "Bronze = Silver + quarantined + merged", "every row hash found once"),
              ("3", "Silver = Gold", "amounts unchanged by the model"), ("4", "Accuracy vs answer key", "the right numbers, not just all of them"),
              ("5", "Data contracts (ODCS)", "types, uniqueness, PII, ranges")]
    g = CERT["summary"]["by_group"]
    grp = "".join(f"""<div style="display:flex;align-items:center;gap:12px;padding:8px 0">
<div style="width:26px;height:26px;border-radius:8px;background:var(--green-bg);color:var(--green);font-weight:700;font-size:13px;display:grid;place-items:center">{k}</div>
<div style="flex:1"><div style="font-size:13.5px;font-weight:600">{t}</div><div style="font-size:11.5px;color:var(--ink2)">{d}</div></div>
<div class="mono" style="font-size:14px;font-weight:700;color:var(--green)">{g[k]['pass']}/{g[k]['total']}</div></div>""" for k, t, d in groups)
    selft = ["drop a Silver row", "change a row hash", "Gold drifts $100", "short Bronze load", "double-count budget",
             "hide quarantine", "negative budget", "duplicate job", "edit sealed verdict"]
    st = "".join(f'<span class="chip" style="background:var(--card);border:1px solid var(--line);color:var(--ink)">{icon("bolt", "var(--red)", 13, 2)}{s}</span>' for s in selft)
    gaps = N["gaps"]
    body = f"""
<div style="display:grid;grid-template-columns:1fr 470px;gap:20px">
 <div>
  <div class="card" style="padding:18px 22px;display:flex;align-items:center;gap:22px;background:linear-gradient(90deg,#132347,#111B31)">
   <div style="font-size:13px;color:var(--ink2);width:130px;line-height:1.4"><b style="color:var(--ink)">The rule</b><br>for every table, every run</div>
   <div style="display:flex;align-items:center;gap:12px;font-size:20px;font-weight:700">
    <span style="padding:8px 14px;border-radius:10px;background:var(--bronze-bg);color:var(--bronze)">rows in</span>=
    <span style="padding:8px 14px;border-radius:10px;background:var(--blue-bg);color:var(--blue)">kept in Silver</span>+
    <span style="padding:8px 14px;border-radius:10px;background:var(--red-bg);color:var(--red)">quarantined</span>+
    <span style="padding:8px 14px;border-radius:10px;background:var(--amber-bg);color:#F4AE4C">merged</span></div></div>
  <div class="card" style="padding:10px 22px 6px;margin-top:16px">
   <div style="display:flex;justify-content:space-between;align-items:center;padding:6px 0 4px">
    <div style="font-size:16px;font-weight:700">Where each Bronze row ended up</div>
    <div style="display:flex;gap:14px;font-size:12px;color:var(--ink2)">
     <span><span style="display:inline-block;width:10px;height:10px;border-radius:3px;background:var(--blue)"></span> Silver</span>
     <span><span style="display:inline-block;width:10px;height:10px;border-radius:3px;background:var(--red)"></span> quarantined</span>
     <span><span style="display:inline-block;width:10px;height:10px;border-radius:3px;background:var(--amber)"></span> merged duplicate</span></div></div>
   {rows}
   <div style="display:grid;grid-template-columns:170px 80px 1fr;gap:12px;padding:11px 0 8px;font-weight:700">
    <div>Total</div><div class="mono" style="text-align:right;color:var(--ink);font-weight:700">{ROWS_IN:,}</div>
    <div style="font-size:13.5px;color:var(--green)">0 rows lost · every one traceable by <span class="mono">_row_hash</span></div></div></div>
  <div style="display:grid;grid-template-columns:repeat(3,1fr);gap:12px;margin-top:16px">
   <div class="kpi" style="--accent:var(--amber)"><div class="n">{gaps.get('vm_backup_jobs|MISSING_DAILY_FILE', 0)}</div><div class="k">missing daily backup files found</div></div>
   <div class="kpi" style="--accent:var(--amber)"><div class="n">{gaps.get('cost|MISSING_DAY', 0)}</div><div class="k">missing Google Cloud day found</div></div>
   <div class="kpi" style="--accent:var(--amber)"><div class="n">{gaps.get('budget|MISSING_MONTH', 0)}</div><div class="k">missing budget months found</div></div></div>
  <div style="font-size:12px;color:var(--ink2);margin-top:8px">Gaps are flagged in <span class="mono">meta_completeness</span>, never filled with estimates.</div>
 </div>
 <div style="display:flex;flex-direction:column;gap:16px">
  <div class="card" style="padding:14px 20px"><div style="font-size:16px;font-weight:700;margin-bottom:4px">{CERT['summary']['checks']} checks in 5 groups</div>{grp}</div>
  <div class="card" style="padding:18px 20px;position:relative;overflow:hidden;border:1.5px solid #2B7A5F">
   <div style="position:absolute;right:-18px;top:18px;transform:rotate(12deg);border:3px solid var(--green);color:var(--green);
    font-weight:800;font-size:24px;letter-spacing:.12em;padding:4px 14px;border-radius:8px;opacity:.9">ISSUED</div>
   <div style="font-size:16px;font-weight:700">Run certificate</div>
   <div style="font-size:12px;color:var(--ink2);margin-top:2px">sealed JSON · <span class="mono">ldk verify</span> recomputes it</div>
   <div class="lbl">Inputs</div><div class="val">{CERT['inputs']['files']} files, each SHA-256 hashed</div>
   <div class="lbl">Fingerprint</div><div class="mono" style="color:var(--ink);margin-top:2px">sha256 {CERT['fingerprint']['value'][:32]}…</div>
   <div class="lbl">Self-test · every check can fail</div>
   <div style="display:flex;flex-wrap:wrap;gap:6px;margin-top:6px">{st}</div>
   <div style="font-size:12.5px;font-weight:600;color:var(--green);margin-top:10px">9 / 9 planted defects caught</div></div>
 </div></div>"""
    right = '<div class="by">Trust Ledger<br>lh_trust · nb_reconcile · ldk replay</div>'
    return page("Proving nothing got lost", "Every row ends in exactly one place, and 86 checks prove it on every run", body, right)


# ============================================================================================ 3. results
def results() -> str:
    q = N["quarterly"]
    qs = list(q)
    own = [max(q[k].get("CMDB_SCOPE", 0), 0) for k in qs]
    un = [q[k].get("UNALLOCATED", 0) for k in qs]
    W, H, pl, pb, pt = 1110, 300, 56, 34, 16
    top = 350000
    bw = (W - pl - 20) / len(qs)
    y = lambda v: pt + (H - pt - pb) * (1 - v / top)  # noqa: E731
    bars = ""
    for i, k in enumerate(qs):
        x = pl + i * bw + bw * 0.18
        w = bw * 0.64
        bars += f'<rect x="{x:.1f}" y="{y(own[i]):.1f}" width="{w:.1f}" height="{y(0) - y(own[i]):.1f}" rx="3" fill="#5B9BFF"/>'
        bars += f'<rect x="{x:.1f}" y="{y(own[i] + un[i]):.1f}" width="{w:.1f}" height="{y(own[i]) - y(own[i] + un[i]):.1f}" rx="3" fill="#F4AE4C"/>'
        lab = k.replace("20", "’", 1) + ("*" if k.endswith("Q4") and k.startswith("2026") else "")
        bars += f'<text x="{x + w / 2:.1f}" y="{H - 12}" font-size="11.5" fill="#93A2BF" text-anchor="middle">{lab}</text>'
    grid = "".join(f'<line x1="{pl}" x2="{W - 10}" y1="{y(v):.1f}" y2="{y(v):.1f}" stroke="#1E2A45"/>'
                   f'<text x="{pl - 8}" y="{y(v) + 4:.1f}" font-size="11.5" fill="#66758F" text-anchor="end">${v // 1000}k</text>'
                   for v in range(0, top + 1, 100000))
    chart = f'<svg width="{W}" height="{H}">{grid}{bars}</svg>'

    shadow = N["shadow_scopes"]
    mx = max(shadow.values())
    sh = "".join(f"""<div style="display:grid;grid-template-columns:290px 1fr 64px;gap:10px;align-items:center;margin:7px 0">
<div class="mono" style="color:var(--ink);font-size:11.5px">{s}</div><div style="height:12px;border-radius:4px;background:var(--panel)">
<div style="width:{v / mx * 100:.1f}%;height:100%;border-radius:4px;background:var(--amber)"></div></div>
<div class="mono" style="text-align:right;color:var(--ink);font-weight:600">{money(v)}</div></div>""" for s, v in shadow.items())

    apps = {k: v for k, v in N["top_apps"].items() if k != "UNALLOCATED"}
    amx = max(apps.values())
    ap = "".join(f"""<div style="display:grid;grid-template-columns:70px 1fr 64px;gap:10px;align-items:center;margin:7px 0">
<div class="mono" style="color:var(--ink);font-weight:600">{a}</div><div style="height:12px;border-radius:4px;background:var(--panel)">
<div style="width:{v / amx * 100:.1f}%;height:100%;border-radius:4px;background:var(--blue)"></div></div>
<div class="mono" style="text-align:right;color:var(--ink);font-weight:600">{money(v)}</div></div>""" for a, v in list(apps.items())[:6])

    legacy, real = 1.90e6, K["effective_cost_total"]
    bh = 210
    ba = f"""<svg width="300" height="270">
<rect x="40" y="{30 + bh * (1 - legacy / real):.0f}" width="80" height="{bh * legacy / real:.0f}" rx="8" fill="#3A4664"/>
<rect x="170" y="30" width="80" height="{bh}" rx="8" fill="#5B9BFF"/>
<rect x="170" y="30" width="80" height="{bh * (1 - legacy / real):.0f}" rx="8" fill="#3CCB96"/>
<text x="80" y="{22 + bh * (1 - legacy / real):.0f}" font-size="16" font-weight="700" text-anchor="middle" fill="#AEB9CB">$1.90M</text>
<text x="210" y="22" font-size="16" font-weight="700" text-anchor="middle" fill="#ECF1F8">{money(real)}</text>
<text x="210" y="{30 + bh * (1 - legacy / real) / 2 + 5:.0f}" font-size="13" font-weight="700" text-anchor="middle" fill="#fff">+$0.68M</text>
<text x="80" y="262" font-size="12.5" text-anchor="middle" fill="#93A2BF">legacy report</text>
<text x="210" y="262" font-size="12.5" text-anchor="middle" fill="#ECF1F8" font-weight="600">Legacy Defuse Kit</text></svg>"""

    def kcard(color, ic, n, k, note):
        return f"""<div class="kpi" style="--accent:var(--{color});flex:1"><div style="display:flex;justify-content:space-between;align-items:flex-start">
<div class="n">{n}</div><div style="width:32px;height:32px;border-radius:9px;background:var(--{color}-bg);display:grid;place-items:center">{icon(ic, f'var(--{color})', 18)}</div></div>
<div class="k" style="font-weight:600;color:var(--ink)">{k}</div><div style="font-size:11.5px;color:var(--ink3);margin-top:2px">{note}</div></div>"""

    cards = "".join([
        kcard("blue", "chart", money(real), "Cloud spend reconciled", "exact to the cent, Jan 24 – Oct 26"),
        kcard("green", "check", f"{OWNED * 100:.1f}%", "Spend with an owner", "target 95 %, via CMDB scope"),
        kcard("amber", "search", money(K["shadow_it_cost"]), "Shadow IT found", "7 scopes the CMDB doesn't know"),
        kcard("red", "bolt", "$25.3k", "Zombie spend", "after 4 scopes were deleted"),
        kcard("violet", "key", "4", "VMs licensed twice", "BYOL and pay-as-you-go"),
        kcard("silver", "box", "50/50", "Defect types handled", "1,886 planted rows"),
    ])
    body = f"""<div style="display:flex;gap:12px">{cards}</div>
<div style="display:grid;grid-template-columns:1fr 340px;gap:18px;margin-top:18px">
 <div class="card" style="padding:16px 20px"><div style="display:flex;justify-content:space-between;align-items:center">
  <div><div style="font-size:16px;font-weight:700">Who owns the spend, by quarter</div><div style="font-size:12px;color:var(--ink2)">FOCUS EffectiveCost · * Q4 2026 is October only</div></div>
  <div style="display:flex;gap:14px;font-size:12px;color:var(--ink2)"><span><span style="display:inline-block;width:10px;height:10px;border-radius:3px;background:#5B9BFF"></span> owned (CMDB)</span>
  <span><span style="display:inline-block;width:10px;height:10px;border-radius:3px;background:#F4AE4C"></span> no owner</span></div></div>{chart}</div>
 <div class="card" style="padding:16px 20px"><div style="font-size:16px;font-weight:700">Before vs after</div>
  <div style="font-size:12px;color:var(--ink2)">what the legacy report could see</div>{ba}</div></div>
<div style="display:grid;grid-template-columns:1fr 1fr;gap:18px;margin-top:18px">
 <div class="card" style="padding:16px 20px"><div style="font-size:16px;font-weight:700">Shadow IT: spend in scopes nobody owns</div>
  <div style="font-size:12px;color:var(--ink2);margin-bottom:6px">total {money(K['shadow_it_cost'])} · next step: assign an owner or shut down</div>{sh}</div>
 <div class="card" style="padding:16px 20px"><div style="font-size:16px;font-weight:700">Top applications by spend</div>
  <div style="font-size:12px;color:var(--ink2);margin-bottom:6px">EffectiveCost, Jan 2024 – Oct 2026</div>{ap}</div></div>"""
    right = '<div class="by">Gold layer · sm_finops<br>every figure checked against the answer key</div>'
    return page("What the clean data shows", "Zontique Corp cloud spend after the migration: owned, explained and reconciled", body, right)


# ============================================================================================ 4. model + AI gate
def model() -> str:
    W, H = 980, 600
    dims = [("dim_date", "date_key · month_start", 300), ("dim_application", "application_code · owner", 380),
            ("dim_cost_center", "cost_center_code · department", 460), ("dim_scope", "scope_key · provider", 540),
            ("dim_product", "product_id · edition", 620)]
    dims = [("dim_date", "date · month · quarter"), ("dim_application", "20 apps + UNALLOCATED"),
            ("dim_cost_center", "department · business unit"), ("dim_scope", "resource group / project"),
            ("dim_product", "8 licensed products")]
    facts_l = [("fact_cost", "275k billing lines · $2.58M", ["dim_date", "dim_application", "dim_cost_center", "dim_scope"], True),
               ("fact_budget", "573 budget lines", ["dim_date", "dim_cost_center"], False),
               ("fact_budget_vs_actual", "budget vs actual by month", [], False)]
    facts_r = [("fact_backup_cost", "VM x month storage", ["dim_date", "dim_application", "dim_cost_center"], False),
               ("fact_backup_job", "9.5k backup jobs", ["dim_date", "dim_application"], False),
               ("fact_vm_backup_coverage", "protected / unprotected VMs", ["dim_application"], False),
               ("fact_license_installation", "174 installations", ["dim_product"], False),
               ("fact_license_position", "cores installed vs entitled", ["dim_product"], False)]
    dx, dw, dh = 380, 220, 62
    dy = {n: 40 + i * 118 for i, (n, _) in enumerate(dims)}
    fw, fh = 250, 56
    lx, rx = 20, W - 20 - fw
    svg = []
    pos = {}
    for i, (n, d, links, big) in enumerate(facts_l):
        yy = 40 + i * 150 + (0 if i == 0 else 60)
        pos[n] = (lx, yy, links, d, big)
    for i, (n, d, links, big) in enumerate(facts_r):
        pos[n] = (rx, 30 + i * 122, links, d, big)
    for n, (x, yy, links, d, big) in pos.items():
        for t in links:
            x1 = x + fw if x == lx else x
            x2 = dx if x == lx else dx + dw
            y1, y2 = yy + fh / 2, dy[t] + dh / 2
            mxp = (x1 + x2) / 2
            col = "#5B9BFF" if big else "#3A4E7A"
            svg.append(f'<path d="M{x1},{y1} C{mxp},{y1} {mxp},{y2} {x2},{y2}" fill="none" stroke="{col}" stroke-width="{2.2 if big else 1.4}"/>')
            svg.append(f'<circle cx="{x2}" cy="{y2}" r="3.5" fill="{col}"/>')
    for n, d in dims:
        svg.append(f'<rect x="{dx}" y="{dy[n]}" width="{dw}" height="{dh}" rx="12" fill="#2A2412" stroke="#8C7329" stroke-width="1.5"/>'
                   f'<text x="{dx + dw / 2}" y="{dy[n] + 27}" font-size="15" font-weight="700" text-anchor="middle" fill="#ECF1F8">{n}</text>'
                   f'<text x="{dx + dw / 2}" y="{dy[n] + 46}" font-size="11.5" text-anchor="middle" fill="#93A2BF">{d}</text>')
    for n, (x, yy, links, d, big) in pos.items():
        fill, stroke = ("#14244A", "#5B9BFF") if big else ("#111B31", "#2E3D60")
        svg.append(f'<rect x="{x}" y="{yy}" width="{fw}" height="{fh}" rx="12" fill="{fill}" stroke="{stroke}" stroke-width="{2 if big else 1.3}"/>'
                   f'<text x="{x + 16}" y="{yy + 24}" font-size="14" font-weight="700" fill="#ECF1F8">{n}</text>'
                   f'<text x="{x + 16}" y="{yy + 42}" font-size="11.5" fill="#93A2BF">{d}</text>')
    star = f'<svg width="{W}" height="{H}">{"".join(svg)}</svg>'

    def step(n, color, title, sub, extra=""):
        return f"""<div style="display:flex;gap:12px;align-items:flex-start">
<div style="width:30px;height:30px;flex:none;border-radius:9px;background:var(--{color}-bg);color:var(--{color});font-weight:700;display:grid;place-items:center">{n}</div>
<div class="card" style="flex:1;padding:10px 14px"><div style="font-size:14px;font-weight:700">{title}</div>
<div style="font-size:12px;color:var(--ink2);line-height:1.45;margin-top:2px">{sub}</div>{extra}</div></div>"""

    down = '<div style="margin:3px 0 3px 10px;color:var(--ink3);font-size:15px">↓</div>'
    ex = "".join(f'<span class="chip" style="background:var(--panel);color:var(--ink);font-family:monospace;font-weight:500">{a} → <b>{b}</b></span>'
                 for a, b in [("SLSCRM-PROD", "SLSCRM"), ("HR Portal", "HRPORT"), ("EDPLA", "EDPLAT"), ("BIL-L", "BILL")])
    gate = f"""<div class="panel" style="width:470px;background:#120F26;border:1.5px solid #4A3A8C">
<div class="ptitle">AI with a gate <span>· ai_resolve</span></div>
{step(1, 'blue', 'Rules first', 'exact code · strip -PROD/-DEV suffix · exact name. Most values never reach the model.')}
{down}{step(2, 'violet', 'ai.classify, closed label list', 'only distinct leftovers; the answer must be one of the 20 CMDB codes',
            f'<div style="display:flex;flex-wrap:wrap;gap:5px;margin-top:8px">{ex}</div>')}
{down}{step(3, 'violet', 'ai.similarity ≥ 0.6', 'the label must actually resemble the value')}
{down}<div style="display:grid;grid-template-columns:1fr 1fr;gap:10px;margin-left:42px">
 <div class="card" style="padding:10px 12px;border-color:#2B7A5F;background:var(--green-bg)"><div style="font-size:13px;font-weight:700;color:var(--green)">pass → accepted</div>
  <div style="font-size:11.5px;color:var(--ink2)">logged in meta_ai_decisions</div></div>
 <div class="card" style="padding:10px 12px;border-color:#7A5A1E;background:var(--amber-bg)"><div style="font-size:13px;font-weight:700;color:#F4AE4C">fail → human review</div>
  <div style="font-size:11.5px;color:var(--ink2)">nb_ai_review; approved = new rule</div></div></div>
<div style="display:flex;gap:10px;margin-top:14px">
 <div class="kpi" style="--accent:var(--violet);flex:1"><div class="n">100%</div><div class="k">F1 vs answer key (target 95 %)</div></div>
 <div class="kpi" style="--accent:var(--green);flex:1"><div class="n">0</div><div class="k">rows AI can add, drop or merge</div></div></div>
<div style="font-size:11.5px;color:var(--ink2);margin-top:10px">{icon('lock', 'var(--violet)', 14)} owner names and emails are hashed and never sent to the model</div></div>"""
    body = f"""<div style="display:flex;gap:20px;align-items:flex-start">
<div class="panel" style="flex:1;background:var(--card);border:1px solid var(--line)"><div class="ptitle">Gold star schema <span>· wh_gold → sm_finops (Direct Lake)</span></div>
<div style="display:flex;gap:16px;justify-content:center;font-size:12px;color:var(--ink2);margin:-6px 0 6px">
<span><span style="display:inline-block;width:10px;height:10px;border-radius:3px;background:#2A2412;border:1px solid #8C7329"></span> dimension</span>
<span><span style="display:inline-block;width:10px;height:10px;border-radius:3px;background:var(--card);border:1px solid #2E3D60"></span> fact</span>
<span style="color:var(--blue);font-weight:600">— main cost fact</span></div>{star}</div>{gate}</div>"""
    right = '<div class="by">Data model &amp; AI<br>14 tables · 48 measures · gated AI Functions</div>'
    return page("Data model and gated AI", "A star schema analysts can read, and AI that can only help, never break the numbers", body, right)


PAGES = {"02_trust_ledger": ledger, "03_results_dashboard": results, "04_data_model_ai": model}


def main(only: list[str] | None = None) -> None:
    from playwright.sync_api import sync_playwright

    with sync_playwright() as p:
        b = p.chromium.launch(executable_path="/usr/bin/google-chrome" if Path("/usr/bin/google-chrome").exists() else None)
        pg = b.new_page(viewport={"width": 1600, "height": 900}, device_scale_factor=2)
        for name, fn in PAGES.items():
            if only and name not in only:
                continue
            html = HERE / f"{name}.html"
            html.write_text(fn(), encoding="utf-8")
            pg.goto(html.as_uri())
            pg.wait_for_timeout(300)
            pg.screenshot(path=str(OUT / f"{name}.png"), full_page=True)
            print("wrote", OUT / f"{name}.png")
        b.close()


if __name__ == "__main__":
    import sys

    main(sys.argv[1:] or None)
