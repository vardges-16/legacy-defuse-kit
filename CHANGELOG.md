# Changelog

## 1.1.0 — portfolio upgrade (after the hackathon)

Added without changing any Fabric item (`fabric/`, `sql/` untouched):

- `src/ldk`: offline replay of the rules path (Bronze → Silver → Gold), the 35 Trust Ledger checks, 17
  answer-key accuracy checks, 34 data-contract checks, a self-test with 9 planted failures, and a sealed run
  certificate (`ldk replay`, `ldk verify`).
- Data artifacts: profiling of all five systems, source-to-target mapping (YAML + generated Markdown), DQ rules
  catalogue (50 defect types), lineage, ODCS v3 contracts, KPI catalogue and Gold data dictionary generated
  from the semantic model.
- Engineering: 44 pytest tests, GitHub Actions CI (lint, tests, replay, drift gates, gitleaks, link check),
  Makefile.
- Documentation: executive summary, 14 ADRs, control matrix, runbook, security and privacy, responsible AI,
  limitations register, extending guide, demo script, rubric mapping, docs index.

## 1.0.0 — hackathon submission (2026-11)

Fabric solution as built: mirroring and shortcuts, `lh_bronze` / `lh_silver` / `wh_gold` / `lh_trust`,
gated AI Functions, `one_pipeline_to_rule_them_all`, `sm_finops`, `rpt_finops_executive`, `ldk_trust_console`,
`trust-ledger-agent`, `ledger-explainer`, Purview governance.
