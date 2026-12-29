"""Architecture diagram v2 (dark): every Fabric item, the pipeline, the Trust Ledger and governance.

    python docs/diagrams/src/arch.py      # writes docs/diagrams/01_architecture.png

Layout is HTML/CSS; connectors are drawn by a small script after layout, from element to element, so
they always land on the boxes. Icons: official Microsoft Fabric icons + Fluent UI icons (see icons/NOTICE.md).
"""

from __future__ import annotations

import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = HERE.parent
ICONS = HERE / "icons"
FLUENT = json.loads((ICONS / "fluent.json").read_text())
CERT = json.loads((OUT.parents[1] / "evidence/replay/certificate.json").read_text())
LOGO = (OUT / "ldk-logo.svg").resolve().as_uri()


def fi(name: str, size: int = 34) -> str:
    """Fabric item icon (img, so gradient ids never clash)."""
    return f'<img src="{(ICONS / (name + ".svg")).as_uri()}" style="width:{size}px;height:{size}px">'


def fl(name: str, color: str = "#C9D4E8", size: int = 20) -> str:
    i = FLUENT[name]
    return (f'<svg width="{size}" height="{size}" viewBox="0 0 {i["w"]} {i["h"]}" style="color:{color};flex:none">'
            f'{i["body"]}</svg>')


CSS = """
:root{--bg:#0A1020;--panel:#0F182C;--panel2:#131E36;--line:#22304F;--ink:#ECF1F8;--mut:#93A2BF;--dim:#64738F;
--bronze:#D9935F;--silver:#AEB9CB;--gold:#E7BE4F;--blue:#5B9BFF;--green:#3CCB96;--violet:#A688FF;--amber:#F4AE4C;--red:#F27B6E}
*{box-sizing:border-box;margin:0;padding:0}
body{width:2400px;background:radial-gradient(1200px 700px at 70% 0%,#13224A 0%,transparent 60%),radial-gradient(900px 600px at 0% 100%,#0F2A2A 0%,transparent 55%),var(--bg);
color:var(--ink);font-family:Inter,system-ui,sans-serif;padding:40px 44px 30px;-webkit-font-smoothing:antialiased;font-feature-settings:"tnum" 1}
.mono{font-family:"JetBrains Mono","DejaVu Sans Mono",monospace}
.head{display:flex;justify-content:space-between;align-items:center;margin-bottom:26px}
.head .t{display:flex;gap:18px;align-items:center}
h1{font-size:34px;font-weight:700;letter-spacing:-.02em}
.sub{color:var(--mut);font-size:16px;margin-top:4px}
.stats{display:flex;gap:10px}
.stat{background:rgba(255,255,255,.04);border:1px solid var(--line);border-radius:12px;padding:9px 16px;min-width:112px}
.stat b{display:block;font-size:22px;font-weight:700;letter-spacing:-.01em}
.stat span{font-size:12px;color:var(--mut)}
.grid{display:grid;grid-template-columns:300px 196px 1fr 300px;gap:34px;position:relative}
.col-title{font-size:11.5px;letter-spacing:.16em;text-transform:uppercase;color:var(--dim);font-weight:700;margin:0 0 10px 2px;display:flex;gap:8px;align-items:center}
.step{display:inline-grid;place-items:center;width:20px;height:20px;border-radius:6px;background:#1C2A4A;color:var(--ink);font-size:11.5px;letter-spacing:0}
.box{background:var(--panel);border:1px solid var(--line);border-radius:14px}
.tile{width:42px;height:42px;border-radius:11px;background:#EEF2F9;display:grid;place-items:center;flex:none}
.tile.dk{background:#1A2643}
.node{display:flex;gap:11px;align-items:center;padding:10px 12px}
.node .n{font-size:13.5px;font-weight:650}
.node .d{font-size:11.5px;color:var(--mut);line-height:1.35}
.cnt{margin-left:auto;font-size:12px;font-weight:600;color:var(--ink);background:#18243F;border-radius:7px;padding:3px 7px}
.chip{display:inline-flex;align-items:center;gap:5px;font-size:11px;font-weight:600;border-radius:999px;padding:3px 9px;background:#18243F;color:var(--mut);white-space:nowrap}
.fabric{border:1.5px solid #2C4D8F;border-radius:20px;padding:16px 18px 18px;background:linear-gradient(180deg,rgba(64,110,220,.10),rgba(64,110,220,.03));position:relative}
.ftitle{display:flex;align-items:center;gap:10px;font-size:15px;font-weight:700;margin-bottom:12px}
.ftitle span{color:var(--mut);font-weight:500}
.pipe{display:flex;align-items:center;gap:0;background:rgba(10,16,32,.55);border:1px solid var(--line);border-radius:12px;padding:8px 10px;margin-bottom:16px}
.act{display:flex;align-items:center;gap:6px;font-size:11.5px;font-weight:600;padding:5px 9px;border-radius:8px;background:#17223D;white-space:nowrap}
.act small{color:var(--dim);font-weight:500}
.sep{flex:1;height:1.5px;background:linear-gradient(90deg,#3A4E7A,#3A4E7A);margin:0 5px;min-width:10px;position:relative}
.sep:after{content:"";position:absolute;right:-1px;top:-3.5px;border:4px solid transparent;border-left:6px solid #3A4E7A}
.layers{display:grid;grid-template-columns:1fr 1.55fr 1fr;gap:26px}
.layer{border-radius:16px;background:var(--panel);border:1px solid var(--line);overflow:hidden}
.lh{display:flex;gap:11px;align-items:center;padding:13px 14px 11px;border-bottom:1px solid var(--line)}
.lh .n{font-size:17px;font-weight:750}
.lh .d{font-size:11.5px;color:var(--mut)}
.lb{padding:11px 14px 13px;display:grid;gap:7px}
.kv{display:flex;gap:8px;align-items:flex-start;font-size:12px;line-height:1.4;color:#CFD8E8}
.kv b{color:var(--ink)}
.tag{font-size:10.5px;letter-spacing:.12em;text-transform:uppercase;color:var(--dim);font-weight:700;margin-top:3px}
.nbrow{display:flex;gap:6px;flex-wrap:wrap}
.nb{display:flex;align-items:center;gap:6px;font-size:11.5px;padding:4px 8px 4px 5px;border-radius:8px;background:#17223D;border:1px solid #23314F}
.gate{border:1px dashed #6E59C9;background:rgba(166,136,255,.08);border-radius:10px;padding:8px 10px;display:flex;gap:9px;align-items:center}
.gate .n{font-size:12.5px;font-weight:700;color:#D6C9FF}
.gate .d{font-size:11px;color:#B9AEDF}
.trust{margin-top:22px;border-radius:16px;border:1.5px solid #2B7A5F;background:linear-gradient(90deg,rgba(60,203,150,.12),rgba(60,203,150,.04));padding:12px 16px;display:grid;grid-template-columns:230px 1fr 280px;gap:18px;align-items:center}
.metas{display:flex;flex-wrap:wrap;gap:6px}
.meta{font-size:11px;padding:3px 8px;border-radius:6px;background:rgba(8,30,24,.6);border:1px solid #23584A;color:#BFEBDB;font-family:"JetBrains Mono",monospace}
.checks{display:grid;grid-template-columns:1fr 1fr 1fr;gap:8px}
.ck{background:rgba(8,30,24,.6);border:1px solid #23584A;border-radius:10px;padding:7px 9px;text-align:center}
.ck b{display:block;font-size:17px;color:var(--green)}
.ck span{font-size:10.5px;color:#9FD7C2}
.serve{display:grid;gap:10px}
.gov{margin-top:22px;display:grid;grid-template-columns:repeat(6,1fr);gap:12px}
.g{display:flex;gap:10px;align-items:center;padding:10px 12px}
.g .n{font-size:12.5px;font-weight:650}
.g .d{font-size:11px;color:var(--mut);line-height:1.3}
.foot{margin-top:16px;display:flex;justify-content:space-between;font-size:11.5px;color:var(--dim)}
svg#wires{position:absolute;left:0;top:0;pointer-events:none;overflow:visible}
.wl{font-size:10.5px;font-weight:600;fill:#8EA0C2;font-family:Inter}
"""


def node(icon_html: str, name: str, detail: str, count: str = "", nid: str = "", dark: bool = False) -> str:
    c = f'<span class="cnt mono">{count}</span>' if count else ""
    return (f'<div class="box node" id="{nid}"><div class="tile{" dk" if dark else ""}">{icon_html}</div>'
            f'<div><div class="n">{name}</div><div class="d">{detail}</div></div>{c}</div>')


SLIDE_CSS = """body{width:2000px;padding:20px 24px 16px}.head,.foot{display:none}.grid{grid-template-columns:262px 172px 1fr 272px;gap:30px}
.pipe{flex-wrap:wrap;row-gap:7px;justify-content:space-between}.sep{flex:0 0 20px}.layers{grid-template-columns:1fr 1.35fr 1fr;gap:22px}.trust{grid-template-columns:200px 1fr 250px}"""


def html(slide: bool = False) -> str:
    S = CERT["summary"]
    sources = "".join([
        node(fl("weather-snowflake-24-regular", "#29B5E8", 24), "Snowflake · COST", "FOCUS 1.2 billing, 69 exports", "275,649", "s_cost", True),
        node(fl("weather-snowflake-24-regular", "#29B5E8", 24), "Snowflake · CMDB", "apps, scopes, groups", "144", "s_cmdb", True),
        node(fl("weather-snowflake-24-regular", "#29B5E8", 24), "Snowflake · FIN", "budget per cost center", "577", "s_fin", True),
        node(fi("sql_database_64_item", 30), "Azure SQL", "licenses, installations", "198", "s_sql"),
        node(fl("document-folder-24-regular", "#F4AE4C", 24), "VM backup reports", "154 CSV files in ADLS", "13,493", "s_bkp", True),
    ])
    ingest = (node(fi("mirrored_generic_database_64_item", 30), "Mirroring", "mir_snowflake<br>mir_license", "", "i_mir")
              + '<div style="height:60px"></div>'
              + node(fi("one_lake_48_color", 28), "OneLake shortcut", "Files/landing/<br>vm-backups", "", "i_sc"))
    pipe_acts = [("pipeline_64_item", "one_pipeline_to_rule_them_all", "daily"), ("notebook_64_item", "bronze_silver", "runMultiple DAG"),
                 ("data_warehouse_64_item", "gold_build", "usp_build_gold"), ("notebook_64_item", "reconcile", "35 checks"),
                 ("notebook_64_item", "ai_score", "P / R / F1"), ("notebook_64_item", "run_audit", "REST API"),
                 (None, "if_run_failed", "pipeline red")]
    pipe = ""
    for i, (ic, n, s) in enumerate(pipe_acts):
        ico = fi(ic, 18) if ic else fl("alert-24-regular", "#F27B6E", 16)
        style = ' style="background:#20305A;border:1px solid #3B5794"' if i == 0 else ""
        pipe += (f'<div class="act"{style}>{ico}{n} <small>{s}</small></div>' + ('<div class="sep"></div>' if i < len(pipe_acts) - 1 else ""))
    nb = lambda n: f'<span class="nb">{fi("notebook_64_item", 16)}{n}</span>'  # noqa: E731
    bronze = f"""<div class="layer" id="l_bronze" style="border-top:3px solid var(--bronze)">
<div class="lh"><div class="tile">{fi('lakehouse_64_item', 32)}</div><div><div class="n">Bronze</div><div class="d mono">lh_bronze</div></div><span class="cnt mono" style="color:var(--bronze)">290,061 rows</span></div>
<div class="lb"><div class="tag">As delivered</div>
<div class="kv">{fl('table-24-regular', '#D9935F', 16)}<span><b>9 tables</b>: 7 mirrored, 2 loaded from files</span></div>
<div class="kv">{fl('fingerprint-24-regular', '#D9935F', 16)}<span><b>_row_hash</b> SHA-256 per row, source file, run id</span></div>
<div class="kv">{fl('document-checkmark-24-regular', '#D9935F', 16)}<span>file manifest · header-drift aliases · missing-file gaps</span></div>
<div class="nbrow" style="margin-top:3px">{nb('nb_bronze_files')}</div></div></div>"""
    silver = f"""<div class="layer" id="l_silver" style="border-top:3px solid var(--silver)">
<div class="lh"><div class="tile">{fi('lakehouse_64_item', 32)}</div><div><div class="n">Silver</div><div class="d mono">lh_silver</div></div><span class="cnt mono">10 tables · 4 contract views</span></div>
<div class="lb"><div class="tag">Cleaned, owned, de-duplicated</div>
<div style="display:grid;grid-template-columns:1fr 1fr;gap:7px 14px">
<div class="kv">{fl('table-24-regular', '#AEB9CB', 16)}<span>types, dates, amounts parsed</span></div>
<div class="kv">{fl('branch-24-regular', '#AEB9CB', 16)}<span>cost linked to CMDB owner</span></div>
<div class="kv">{fl('arrow-sync-24-regular' if 'arrow-sync-24-regular' in FLUENT else 'table-24-regular', '#AEB9CB', 16)}<span>1,819 duplicates merged</span></div>
<div class="kv">{fl('lock-closed-24-regular', '#AEB9CB', 16)}<span>owner PII hashed</span></div></div>
<div class="nbrow" style="margin-top:3px">{nb('cmdb')}{nb('budget')}{nb('cost')}{nb('license')}{nb('backup')}{nb('contract')}</div>
<div class="gate">{fi('copilot_48_color', 26)}<div><div class="n">Fabric AI Functions, gated</div>
<div class="d">rules first · ai.classify from a closed list · ai.similarity ≥ 0.6 · human review</div></div></div></div></div>"""
    gold = f"""<div class="layer" id="l_gold" style="border-top:3px solid var(--gold)">
<div class="lh"><div class="tile">{fi('data_warehouse_64_item', 32)}</div><div><div class="n">Gold</div><div class="d mono">wh_gold</div></div><span class="cnt mono" style="color:var(--gold)">14 tables</span></div>
<div class="lb"><div class="tag">Star schema</div>
<div class="kv">{fl('table-24-regular', '#E7BE4F', 16)}<span><b>8 facts, 6 dimensions</b>, tables only</span></div>
<div class="kv">{fl('code-24-regular', '#E7BE4F', 16)}<span><b>usp_build_gold</b>, one T-SQL procedure</span></div>
<div class="kv">{fl('certificate-24-regular', '#E7BE4F', 16)}<span>Silver amount names kept, so totals reconcile</span></div>
<div class="nbrow" style="margin-top:3px">{''.join(f'<span class="nb" style="padding:3px 8px">{t}</span>' for t in ['fact_cost', 'fact_budget_vs_actual', 'fact_license_position', 'fact_vm_backup_coverage', 'dim_application', 'dim_scope', '+8'])}</div></div></div>"""
    metas = "".join(f'<span class="meta">{m}</span>' for m in ["load_ledger", "quarantine", "merge_log", "completeness", "file_manifest",
                                                               "ai_decisions", "ai_review_queue", "ai_scorecard", "reconciliation", "trust_summary", "pipeline_runs"])
    trust = f"""<div class="trust" id="l_trust">
<div style="display:flex;gap:11px;align-items:center"><div class="tile">{fi('lakehouse_64_item', 32)}</div>
<div><div style="font-size:16px;font-weight:750">Trust Ledger</div><div class="mono" style="font-size:11.5px;color:#9FD7C2">lh_trust · 17 tables</div></div></div>
<div><div style="font-size:12px;color:#BFEBDB;margin-bottom:6px">every Bronze row ends in <b>Silver</b>, <b>quarantine</b> or the <b>merge log</b>: rows in = kept + quarantined + merged</div><div class="metas">{metas}</div></div>
<div class="checks"><div class="ck"><b>35/35</b><span>nb_reconcile</span></div><div class="ck"><b>100%</b><span>AI F1</span></div><div class="ck"><b>{S['pass']}/{S['checks']}</b><span>certificate</span></div></div></div>"""
    serve = "".join([
        node(fi("semantic_model_64_item", 30), "sm_finops", "Direct Lake on OneLake<br>48 described measures", "", "o_sm"),
        node(fi("report_64_item", 30), "Executive report", "4 pages, trust banner", "", "o_rpt"),
        node(fi("fabric_apps_64_item", 30), "Trust console", "Fabric App (React), delegated", "", "o_app"),
        node(fi("data_agent_64_item", 30), "trust-ledger-agent", "Fabric data agent", "", "o_agent"),
        node(fl("bot-sparkle-24-regular", "#A688FF", 24), "ledger-explainer", "Foundry agent, “CFO view”", "", "o_foundry", True),
    ])
    gov = "".join(f'<div class="box g">{ic}<div><div class="n">{n}</div><div class="d">{d}</div></div></div>' for ic, n, d in [
        (fi("purview_48_color", 26), "Microsoft Purview", "scans, lineage, 8 glossary terms"),
        (fl("person-key-20-regular", "#5B9BFF", 24), "Entra ID", "on-behalf-of, item-level shares"),
        (fl("vault-24-regular", "#F4AE4C", 24), "Azure Key Vault", "Snowflake reader secret"),
        (fl("shield-keyhole-24-regular", "#A688FF", 24), "Privacy", "PII hashed, never sent to AI"),
        (fl("branch-24-regular", "#C9D4E8", 24), "Fabric Git integration", "every item versioned in GitHub"),
        (fl("certificate-24-regular", "#3CCB96", 24), "CI + offline replay", "44 tests · sealed certificate"),
    ])
    stats = "".join(f'<div class="stat"><b>{a}</b><span>{b}</span></div>' for a, b in
                    [("5", "legacy systems"), ("29", "Fabric items"), ("14", "notebooks"), ("290k", "rows ingested"), ("0", "rows lost"), (f"{S['pass']}/{S['checks']}", "checks pass")])
    return f"""<!doctype html><html><head><meta charset="utf-8"><style>{CSS}{SLIDE_CSS if slide else ""}</style></head><body>
<div class="head"><div class="t"><img src="{LOGO}" style="width:62px;height:62px"><div><h1>Legacy Defuse Kit · architecture as built</h1>
<div class="sub">Five legacy systems → Microsoft Fabric medallion, cleaned with rules and gated AI, every row accounted for in a Trust Ledger</div></div></div>
<div class="stats">{stats}</div></div>
<div class="grid" id="grid">
 <div><div class="col-title"><span class="step">1</span>Legacy estate</div><div style="display:grid;gap:9px">{sources}</div></div>
 <div><div class="col-title"><span class="step">2</span>Land</div><div style="padding-top:22px">{ingest}</div></div>
 <div><div class="col-title"><span class="step">3</span>Clean · model · prove <span style="color:var(--dim);letter-spacing:.04em;text-transform:none;font-weight:500">inside one workspace</span></div>
  <div class="fabric" id="fabric"><div class="ftitle">{fi('fabric_48_color', 22)}Microsoft Fabric <span>· ldk-workspace · F2 capacity · OneLake</span></div>
   <div class="pipe" id="pipe">{pipe}</div>
   <div class="layers">{bronze}{silver}{gold}</div>{trust}</div></div>
 <div><div class="col-title"><span class="step">4</span>Serve</div><div class="serve">{serve}</div></div>
 <svg id="wires"></svg>
</div>
<div class="col-title" style="margin-top:22px;margin-bottom:-12px"><span class="step">5</span>Govern &amp; ship</div>
<div class="gov">{gov}</div>
<div class="foot"><span>Icons: Microsoft Fabric &amp; Fluent UI (MIT) · generic glyph for Snowflake</span>
<span>Counts from the offline replay, seed 42 · certificate {CERT['fingerprint']['value'][:12]}… {CERT['verdict']}</span></div>
<script>
const g=document.getElementById('grid'),sv=document.getElementById('wires'),G=g.getBoundingClientRect();
sv.setAttribute('width',G.width);sv.setAttribute('height',G.height);
const r=id=>{{const b=document.getElementById(id).getBoundingClientRect();return {{l:b.left-G.left,r:b.right-G.left,t:b.top-G.top,b:b.bottom-G.top,cx:(b.left+b.right)/2-G.left,cy:(b.top+b.bottom)/2-G.top}}}};
let out='<defs>';
for(const [n,c] of [['a','#4F6799'],['g','#3CCB96'],['o','#E7BE4F']]) out+=`<marker id="m${{n}}" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto"><path d="M0,1 L9,5 L0,9 z" fill="${{c}}"/></marker>`;
out+='</defs>';
function curve(a,b,{{col='#4F6799',m='a',dash='',w=1.8,label='',ly=-6}}={{}}){{
 const x1=a.r,y1=a.cy,x2=b.l,y2=b.cy,mx=(x1+x2)/2;
 out+=`<path d="M${{x1}},${{y1}} C${{mx}},${{y1}} ${{mx}},${{y2}} ${{x2-2}},${{y2}}" fill="none" stroke="${{col}}" stroke-width="${{w}}" ${{dash?`stroke-dasharray="${{dash}}"`:''}} marker-end="url(#m${{m}})"/>`;
 if(label) out+=`<text class="wl" x="${{mx}}" y="${{(y1+y2)/2+ly}}" text-anchor="middle">${{label}}</text>`;
}}
function down(a,b,x,col='#3CCB96'){{
 out+=`<path d="M${{x}},${{a.b}} L${{x}},${{b.t-3}}" stroke="${{col}}" stroke-width="1.6" stroke-dasharray="4 4" fill="none" marker-end="url(#mg)"/>`;
}}
for(const s of ['s_cost','s_cmdb','s_fin','s_sql']) curve(r(s),r('i_mir'));
curve(r('s_bkp'),r('i_sc'));
const B=r('l_bronze');
curve(r('i_mir'),{{l:B.l,cy:B.cy-40}});
curve(r('i_sc'),{{l:B.l,cy:B.cy+40}});
curve(B,r('l_silver'),{{w:2.4}});
curve(r('l_silver'),r('l_gold'),{{w:2.4}});
const Gd=r('l_gold'),T=r('l_trust');
for(const id of ['l_bronze','l_silver','l_gold']){{const L=r(id);down(L,T,L.cx);}}
const F=r('fabric');
for(const o of ['o_sm']) curve({{r:F.r,cy:r(o).cy}},r(o),{{col:'#E7BE4F',m:'o',w:2.2}});
const SM=r('o_sm');
for(const o of ['o_rpt','o_app','o_agent','o_foundry']){{const O=r(o);
 out+=`<path d="M${{SM.l-14}},${{SM.cy}} L${{SM.l-14}},${{O.cy}} L${{O.l-2}},${{O.cy}}" fill="none" stroke="#5A6E99" stroke-width="1.4" marker-end="url(#ma)"/>`;}}
sv.innerHTML=out;
</script></body></html>"""


def main() -> None:
    from playwright.sync_api import sync_playwright

    exe = "/usr/bin/google-chrome" if Path("/usr/bin/google-chrome").exists() else None
    with sync_playwright() as p:
        b = p.chromium.launch(executable_path=exe)
        for name, slide, width in (("01_architecture", False, 2400), ("01_architecture_slide", True, 2000)):
            page_file = HERE / f"{name}.html"
            page_file.write_text(html(slide), encoding="utf-8")
            pg = b.new_page(viewport={"width": width, "height": 400}, device_scale_factor=2)
            pg.goto(page_file.as_uri())
            pg.wait_for_timeout(400)
            pg.screenshot(path=str(OUT / f"{name}.png"), full_page=True)
            print("wrote", OUT / f"{name}.png")
        b.close()


if __name__ == "__main__":
    main()
