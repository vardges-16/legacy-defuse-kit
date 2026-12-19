# Lineage

Lineage is recorded three ways, and they agree:

1. **Row level, in the data:** every Bronze row gets `_row_hash`, a SHA-256 of its data columns. The hash travels
   to Silver, or to `lh_trust.meta_quarantine` with a reason code, or to `lh_trust.meta_merge_log` with the hash of
   the row that survived. `nb_reconcile` check 2 proves that every Bronze hash is in exactly one of the three.
2. **Table level, in Fabric and Purview:** the workspace lineage view and Purview Unified Catalog (`datatrace`
   scan) show Snowflake / Azure SQL → mirrored databases → `lh_bronze` → `lh_silver` → `wh_gold` → `sm_finops` →
   `rpt_finops_executive`.
3. **Column level, in git:** the [source-to-target mapping](source-to-target.md), checked against the notebooks in CI.

## Table lineage

```mermaid
flowchart LR
  subgraph SRC[Legacy systems]
    SF[(Snowflake<br/>ZONTIQUE_LEGACY<br/>COST · CMDB · FIN)]
    AZ[(Azure SQL<br/>license inventory)]
    FS[/VM backup CSVs<br/>ADLS Gen2/]
  end
  subgraph BR[lh_bronze]
    B1[COST.FOCUS_COST]
    B2[CMDB.ASSETS · ASSET_GROUPS]
    B3[FIN.BUDGET]
    B4[dbo.license_*  · installations]
    B5[bkp.backup_jobs · backup_storage]
  end
  subgraph SI[lh_silver]
    S1[silver_cost]
    S2[silver_cmdb_applications · scopes · asset_groups]
    S3[silver_budget]
    S4[silver_license_*]
    S5[silver_backup_jobs · storage]
  end
  subgraph TR[lh_trust]
    Q[meta_quarantine]
    M[meta_merge_log]
    L[meta_load_ledger · meta_completeness]
    R[meta_reconciliation · run certificate]
  end
  subgraph GO[wh_gold]
    G1[fact_cost · fact_budget_vs_actual]
    G2[dim_application · dim_scope · dim_cost_center]
    G3[fact_license_position]
    G4[fact_backup_cost · fact_vm_backup_coverage]
  end
  SF -- Mirroring --> B1 & B2 & B3
  AZ -- Mirroring --> B4
  FS -- OneLake shortcut + nb_bronze_files --> B5
  B2 --> S2
  B1 --> S1
  S2 --> S1
  B3 --> S3
  S2 --> S3
  B4 --> S4
  S1 --> S4
  B5 --> S5
  S2 --> S5
  S1 --> S5
  S1 & S2 & S3 & S4 & S5 -- usp_build_gold --> GO
  S1 & S3 & S4 & S5 -.-> Q & M & L
  GO --> PBI[sm_finops Direct Lake<br/>rpt_finops_executive]
  L & Q & M --> R
```

Silver notebooks run in dependency order: CMDB first (it owns applications and scopes), then budget, cost,
backups and licenses (these join to CMDB, and backups and licenses also join to cost).

## Column lineage of the headline numbers

```mermaid
flowchart LR
  EC[FOCUS EffectiveCost] -->|strict numeric| ec[silver_cost.effective_cost] --> fc[fact_cost.effective_cost] --> KPI1[Effective cost, Unallocated %]
  RID[FOCUS ResourceId / x_ResourceGroupName / SubAccountId] -->|resource group or project, lower| sk[silver_cost.scope_key]
  AN[CMDB ASSETS.asset_name] -->|lower trim, dedupe| sn[silver_cmdb_scopes.scope_name]
  sk -->|join| sn --> app[silver_cost.application_code] --> KPI2[Cost by application]
  TG[FOCUS Tags JSON] -->|key variants, code rules, gated AI| app
  BC[FIN BUDGET.budget_cost] -->|numeric, x1000 fix| bu[silver_budget.budget_cost_usd] --> fb[fact_budget_vs_actual.budget_cost] --> KPI3[Budget variance]
  ec --> fb
```

## Trace one number back to its source

Every Gold row keeps `_row_hash` (or is an aggregate of Silver rows that do). In the Fabric SQL endpoint:

```sql
-- Where did this Gold cost line come from, and was anything merged into it?
SELECT f.*, m.reason_code, m._row_hash AS merged_duplicate
FROM   wh_gold.dbo.fact_cost f
LEFT JOIN lh_trust.dbo.meta_merge_log m ON m.survivor_hash = f._row_hash
WHERE  f._row_hash = '<hash>';

-- Which Bronze rows never reached Gold, and why?
SELECT entity, reason_code, COUNT(*) AS rows
FROM   lh_trust.dbo.meta_quarantine
WHERE  run_id = '<run>'
GROUP BY entity, reason_code;
```

Offline, the same questions are answered from `evidence/replay/evidence/merges.csv` and `quarantined.csv`.
