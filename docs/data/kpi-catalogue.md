# KPI catalogue

All 48 measures of the Direct Lake model `sm_finops`, generated from its TMDL by `make catalog`. Descriptions are the model's own (`///`), so Copilot, the data agent and report users see the same text.

Cost measures use FOCUS **EffectiveCost** (chargeback view) unless the name says *Billed* (invoice view, used only to reconcile with the provider's invoice).

## Allocation

| Measure | Definition | DAX | Home table |
|---|---|---|---|
| **Allocated %** | Share of effective cost assigned to an owner. | `1 - [Unallocated %]` | `fact_cost` |
| **Unallocated %** | Share of effective cost that is unallocated. | `DIVIDE([Unallocated Cost], [Effective Cost])` | `fact_cost` |
| **Unallocated Cost** | Cost that could not be assigned to an application or cost center (no CMDB scope, no usable tag). | `CALCULATE([Effective Cost], fact_cost[allocation_method] = "UNALLOCATED")` | `fact_cost` |

## Backup

| Measure | Definition | DAX | Home table |
|---|---|---|---|
| **Backup Coverage %** | Share of VMs with a backup policy. | `DIVIDE([Protected VMs], [VMs])` | `fact_vm_backup_coverage` |
| **Backup Jobs** | Backup job runs (deduplicated). | `COUNTROWS(fact_backup_job)` | `fact_backup_job` |
| **Backup Storage Cost** | Monthly backup storage cost (vault retention). | `SUM(fact_backup_cost[storage_cost_usd])` | `fact_backup_cost` |
| **Failed Jobs** | Backup jobs that failed. | `CALCULATE([Backup Jobs], fact_backup_job[status] = "Failed")` | `fact_backup_job` |
| **Job Success %** | Share of backup jobs that completed. | `DIVIDE(CALCULATE([Backup Jobs], fact_backup_job[status] IN {"Completed", "CompletedWithWarnings"}), [Backup Jobs])` | `fact_backup_job` |
| **Orphaned Backup Cost** | Backup storage still paid for VMs that no longer exist. | `CALCULATE([Backup Storage Cost], fact_backup_cost[is_orphaned] = TRUE())` | `fact_backup_cost` |
| **Protected VMs** | VMs with a backup policy. | `CALCULATE([VMs], fact_vm_backup_coverage[has_backup_policy] = TRUE())` | `fact_vm_backup_coverage` |
| **Unprotected Prod VMs** | Running production VMs without a successful backup in the last week of data. | `CALCULATE([VMs], fact_vm_backup_coverage[is_unprotected_prod] = TRUE())` | `fact_vm_backup_coverage` |
| **VMs** | Azure VMs seen in the bill. | `COUNTROWS(fact_vm_backup_coverage)` | `fact_vm_backup_coverage` |

## Budget

| Measure | Definition | DAX | Home table |
|---|---|---|---|
| **Actual** | Effective cost that carries a cost center: the actual that is compared with budget. | `CALCULATE([Effective Cost], NOT ISBLANK(fact_cost[cost_center_code]))` | `fact_cost` |
| **Budget** | Approved budget in USD (cleansed: fiscal year mapped to months, x1000 scaling fixed). | `SUM(fact_budget[budget_cost])` | `fact_budget` |
| **Budget Status** | Over or within budget, as text for tables. | `SWITCH(TRUE(), ISBLANK([Budget]), "no budget", [Budget Variance] > 0, "▲ over", "▼ within")` | `fact_budget` |
| **Budget Used %** | Actual as a share of budget. | `DIVIDE([Actual], [Budget])` | `fact_budget` |
| **Budget Variance** | Actual minus budget. Positive = over budget. | `IF(NOT ISBLANK([Budget]) \|\| NOT ISBLANK([Actual]), [Actual] - [Budget])` | `fact_budget` |
| **Budget Variance %** | Variance as a share of budget. | `DIVIDE([Budget Variance], [Budget])` | `fact_budget` |
| **Cost Centers Over Budget** | Number of cost centers whose actual exceeds budget in the current selection. | `COUNTROWS(FILTER(VALUES(dim_cost_center[cost_center_code]), [Budget Variance] > 0))` | `fact_budget` |

## Cost

| Measure | Definition | DAX | Home table |
|---|---|---|---|
| **Annual Run-rate** | Latest month's effective cost times 12. | `[Last Month Cost] * 12` | `fact_cost` |
| **Applications Billed** | Number of CMDB applications with cost. | `CALCULATE(DISTINCTCOUNT(fact_cost[application_code]), fact_cost[application_code] <> "UNALLOCATED")` | `fact_cost` |
| **Billed Cost** | Invoiced cost (FOCUS BilledCost). Use to reconcile with the provider invoice. | `SUM(fact_cost[billed_cost])` | `fact_cost` |
| **Effective Cost** | Amortized cost after discounts and commitments (FOCUS EffectiveCost). Use for chargeback and budgets. | `SUM(fact_cost[effective_cost])` | `fact_cost` |
| **Effective Cost PM** | Effective cost of the previous month. | `CALCULATE([Effective Cost], DATEADD(dim_date[date_key], -1, MONTH))` | `fact_cost` |
| **Last Month Cost** | Effective cost of the latest month with cost data in the current selection. | `VAR lastDay = MAX(fact_cost[date_key]) VAR monthStart = DATE(YEAR(lastDay), MONTH(lastDay), 1) RETURN CALCULATE([Effective Cost], REMOVEFILTERS(dim_date), di…` | `fact_cost` |
| **List Cost** | Cost at public list prices. | `SUM(fact_cost[list_cost])` | `fact_cost` |
| **MoM %** | Month-over-month change of effective cost. | `DIVIDE([Effective Cost] - [Effective Cost PM], [Effective Cost PM])` | `fact_cost` |
| **Savings vs List** | Discounts and commitments: list cost minus effective cost. | `[List Cost] - [Effective Cost]` | `fact_cost` |

## Hygiene

| Measure | Definition | DAX | Home table |
|---|---|---|---|
| **At-risk Spend** | Shadow IT plus zombie spend. | `[Shadow IT Cost] + [Zombie Spend]` | `fact_cost` |
| **Shadow IT Cost** | Cost in cloud scopes that are not registered in the CMDB. | `CALCULATE([Effective Cost], fact_cost[is_shadow_it] = TRUE())` | `fact_cost` |
| **Tag Conflict Cost** | Cost where the resource tag disagrees with the CMDB (application or cost center). | `[Effective Cost] - CALCULATE([Effective Cost], fact_cost[tag_app_conflict] = FALSE(), fact_cost[tag_cc_conflict] = FALSE())` | `fact_cost` |
| **Untagged Cost** | Cost on resources without an application tag (allocated through the CMDB scope where possible). | `CALCULATE([Effective Cost], fact_cost[tag_missing] = TRUE())` | `fact_cost` |
| **Zombie Spend** | Cost still running for retired applications. | `CALCULATE([Effective Cost], fact_cost[is_zombie_spend] = TRUE())` | `fact_cost` |

## License

| Measure | Definition | DAX | Home table |
|---|---|---|---|
| **Cores Entitled** | Cores covered by active entitlements. | `SUM(fact_license_position[cores_entitled_active])` | `fact_license_position` |
| **Cores Installed** | BYOL cores installed on cloud hosts. | `SUM(fact_license_position[byol_cores_installed])` | `fact_license_position` |
| **Double-licensed VMs** | VMs paying for a license twice (BYOL and pay-as-you-go). | `CALCULATE(DISTINCTCOUNT(fact_license_installation[host_name]), fact_license_installation[double_licensing] = TRUE())` | `fact_license_installation` |
| **Entitlement Cost** | Annual cost of all license entitlements. | `SUM(fact_license_position[annual_entitlement_cost])` | `fact_license_position` |
| **Ghost Installations** | Installations still reported on VMs that were deleted. | `CALCULATE([Installations], fact_license_installation[vm_deleted_still_seen] = TRUE())` | `fact_license_installation` |
| **Installations** | Software installations (deduplicated). | `COUNTROWS(fact_license_installation)` | `fact_license_installation` |
| **Under-licensed Cores** | Cores installed beyond entitlement (compliance exposure), summed per product. | `SUMX(fact_license_position, MAX(fact_license_position[core_shortfall], 0))` | `fact_license_position` |

## Trust

| Measure | Definition | DAX | Home table |
|---|---|---|---|
| **Data As Of** | Freshness line for report headers. | `"Refreshed " & FORMAT([Last Run Start], "dd mmm yyyy, hh:nn") & " UTC · pipeline " & LOWER([Last Run Status])` | `meta_pipeline_runs` |
| **Data Verified** | One-line trust statement for report headers. | `VAR ok = [Entities Reconciled] VAR n = [Entities Checked] VAR lost = [Rows Lost] RETURN IF(n > 0 && ok = n && lost = 0, "✓ Data verified · " & ok & "/" & n &…` | `meta_trust_summary` |
| **Entities Checked** | Entities in the latest reconciliation. | `VAR t = [Last Check] RETURN CALCULATE(COUNTROWS(meta_trust_summary), REMOVEFILTERS(meta_trust_summary), meta_trust_summary[checked_at] = t)` | `meta_trust_summary` |
| **Entities Reconciled** | Entities whose latest reconciliation passed (source = Bronze = Silver = Gold). | `VAR t = [Last Check] RETURN CALCULATE(COUNTROWS(meta_trust_summary), REMOVEFILTERS(meta_trust_summary), meta_trust_summary[checked_at] = t, meta_trust_summar…` | `meta_trust_summary` |
| **Last Check** | Time of the latest reconciliation. | `CALCULATE(MAX(meta_trust_summary[checked_at]), REMOVEFILTERS(meta_trust_summary))` | `meta_trust_summary` |
| **Last Run Start** | Start of the latest pipeline run. | `CALCULATE(MAX(meta_pipeline_runs[started_at]), REMOVEFILTERS(meta_pipeline_runs))` | `meta_pipeline_runs` |
| **Last Run Status** | Status of the latest pipeline run (Succeeded or Failed). | `VAR t = [Last Run Start] RETURN CALCULATE(SELECTEDVALUE(meta_pipeline_runs[status], "unknown"), REMOVEFILTERS(meta_pipeline_runs), meta_pipeline_runs[started…` | `meta_pipeline_runs` |
| **Rows Lost** | Rows that disappeared between layers in the latest reconciliation. Must be 0. | `VAR t = [Last Check] RETURN CALCULATE(SUM(meta_trust_summary[lost_rows]), REMOVEFILTERS(meta_trust_summary), meta_trust_summary[checked_at] = t) + 0` | `meta_trust_summary` |

