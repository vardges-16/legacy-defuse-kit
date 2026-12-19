# Source-to-target mapping

Generated from [`mapping/source_to_target.yaml`](../../mapping/source_to_target.yaml) by `make s2t`. Do not edit by hand: CI fails when the YAML and the code drift apart.

Layers: **Source** (legacy system) → **Bronze** (as delivered, plus `_row_hash`, `_source_file`, `_ingested_at`) → **Silver** (typed, de-duplicated, attributed; bad rows quarantined with a reason) → **Gold** (`wh_gold` star schema). `dq` lists the planted defects (see [DQ rules](dq-rules.md)) each rule handles.

## Overview

| Entity | Source | Load | Silver | Gold |
|---|---|---|---|---|
| [cost](#cost) | Snowflake `ZONTIQUE_LEGACY.COST.FOCUS_COST` | Fabric Mirroring | `lh_silver.dbo.silver_cost` | `fact_cost`, `dim_scope`, `dim_service`, `fact_budget_vs_actual` |
| [budget](#budget) | Snowflake `ZONTIQUE_LEGACY.FIN.BUDGET` | Fabric Mirroring | `lh_silver.dbo.silver_budget` | `fact_budget`, `dim_cost_center`, `fact_budget_vs_actual` |
| [cmdb_assets](#cmdb-assets) | Snowflake `ZONTIQUE_LEGACY.CMDB.ASSETS` | Fabric Mirroring | `lh_silver.dbo.silver_cmdb_applications + lh_silver.dbo.silver_cmdb_scopes` | `dim_application`, `dim_scope` |
| [cmdb_asset_groups](#cmdb-asset-groups) | Snowflake `ZONTIQUE_LEGACY.CMDB.ASSET_GROUPS` | Fabric Mirroring | `lh_silver.dbo.silver_cmdb_asset_groups` | - |
| [vm_backup_jobs](#vm-backup-jobs) | Azure Backup reports `vm-backups/jobs/backup_jobs_YYYYMMDD.csv` | OneLake shortcut | `lh_silver.dbo.silver_backup_jobs` | `fact_backup_job`, `fact_vm_backup_coverage` |
| [vm_backup_storage](#vm-backup-storage) | Azure Backup reports `vm-backups/storage/backup_storage_YYYYMM.csv` | OneLake shortcut | `lh_silver.dbo.silver_backup_storage` | `fact_backup_cost` |
| [license_products](#license-products) | Azure SQL `dbo.license_products` | Fabric Mirroring | `lh_silver.dbo.silver_license_products` | `dim_product` |
| [license_entitlements](#license-entitlements) | Azure SQL `dbo.license_entitlements` | Fabric Mirroring | `lh_silver.dbo.silver_license_entitlements` | `fact_license_position` |
| [license_installations](#license-installations) | Azure SQL `dbo.installations` | Fabric Mirroring | `lh_silver.dbo.silver_license_installations` | `fact_license_installation`, `fact_license_position` |

## cost

- **Source:** Snowflake `ZONTIQUE_LEGACY.COST.FOCUS_COST` (FOCUS 1.2 export (69 monthly files)), via Fabric Mirroring
- **Bronze:** `lh_bronze.COST.FOCUS_COST (mirrored database shortcut)`
- **Silver:** `lh_silver.dbo.silver_cost` written by `nb_silver_cost`; grain: one billing line; key: `_row_hash`
- **Gold:** `wh_gold.dbo.fact_cost`, `wh_gold.dbo.dim_scope`, `wh_gold.dbo.dim_service`, `wh_gold.dbo.fact_budget_vs_actual`

**Row rules** (every Bronze row ends in Silver, the quarantine or the merge log):

| Rule | Action | Reason code | dq |
|---|---|---|---|
| same content (all columns but x_ExportRunId) delivered again | merge | `EXPORT_RERUN` | C01 |
| ChargePeriodStart unreadable | quarantine | `DATE_UNREADABLE` |  |
| BilledCost and EffectiveCost both unreadable | quarantine | `AMOUNT_UNREADABLE` |  |

**Columns:**

| Target | Source | Rule | dq |
|---|---|---|---|
| `charge_date` | ChargePeriodStart | parse ISO / MM/dd/yyyy HH:mm -> date | C11 |
| `provider` | ProviderName | copy |  |
| `sub_account_id` | SubAccountId | copy; the join key, stable when the subscription is renamed | C12 |
| `scope_key` | ResourceId, x_ResourceGroupName, SubAccountId | Azure: resource group from ResourceId, else x_ResourceGroupName; Google Cloud: SubAccountId; lower-case | C10 |
| `resource_id` | ResourceId | copy |  |
| `resource_name` | ResourceName | copy |  |
| `service_name` | ServiceName | copy; non-standard names -> gated ai.classify (AI path only) | C06 |
| `service_category` | ServiceCategory | copy; empty -> from service name (AI path only) | C06 |
| `charge_category` | ChargeCategory | copy |  |
| `application_code` | Tags + CMDB scope | CMDB owner of scope_key, else application tag by rules (key variants, code suffix, exact name), else gated AI | C02, C03, C04 |
| `cost_center` | silver_cmdb_applications.cost_center | lookup by application_code (CMDB wins over the cost-center tag) | C05 |
| `allocation_method` | derived | CMDB_SCOPE \| TAG_RULE \| NO_RESOURCE (commitment / credit) \| UNALLOCATED |  |
| `billed_cost` | BilledCost | strict numeric parse (invoice view) |  |
| `effective_cost` | EffectiveCost | strict numeric parse (chargeback view) |  |
| `list_cost` | ListCost | strict numeric parse |  |
| `is_shadow_it` | derived | scope_key not in silver_cmdb_scopes | C08 |
| `is_zombie_spend` | derived | CMDB status Deleted and charge_date after the deletion date | C07 |
| `_row_hash` | all data columns | sha256 of '\|\|'-joined values, '<null>' for nulls (lineage key) |  |

**Completeness:** a provider with no usage lines on a day → `MISSING_DAY` (C09)

## budget

- **Source:** Snowflake `ZONTIQUE_LEGACY.FIN.BUDGET` (table), via Fabric Mirroring
- **Bronze:** `lh_bronze.FIN.BUDGET (mirrored database shortcut)`
- **Silver:** `lh_silver.dbo.silver_budget` written by `nb_silver_budget`; grain: cost center x month; key: `cost_center_code, budget_month`
- **Gold:** `wh_gold.dbo.fact_budget`, `wh_gold.dbo.dim_cost_center`, `wh_gold.dbo.fact_budget_vs_actual`

**Row rules** (every Bronze row ends in Silver, the quarantine or the merge log):

| Rule | Action | Reason code | dq |
|---|---|---|---|
| budget_cost unreadable | quarantine | `AMOUNT_UNREADABLE` |  |
| budget_cost < 0 | quarantine | `NEGATIVE_AMOUNT` | B04 |
| budget_month unreadable | quarantine | `MONTH_UNREADABLE` |  |
| same cost center and month twice | merge | `DUPLICATE` | B01 |

**Columns:**

| Target | Source | Rule | dq |
|---|---|---|---|
| `cost_center_code` | cost_center_code | left-pad to 4 digits | B02 |
| `department_code` | department_code | copy |  |
| `department_name` | department_name | most frequent spelling per department_code | B08 |
| `department_name_raw` | department_name | copy (audit) |  |
| `fiscal_year` | fiscal_year | integer |  |
| `budget_month` | budget_month | yyyy-MM-dd, MM/dd/yyyy -> first of month | B06 |
| `budget_cost_source` | budget_cost | numeric as delivered (reconciles with Bronze) |  |
| `budget_cost_usd` | budget_cost | x1000 when amount*1000 / cost-center-year median is within [0.5, 2] | B03 |
| `amount_scaled_x1000` | derived | true when the x1000 fix applied | B03 |
| `cc_has_application` | silver_cmdb_applications | cost center owns at least one application | B07 |
| `_row_hash` | all data columns | lineage key |  |

**Completeness:** cost center without a line for a month of the plan → `MISSING_MONTH` (B05)

## cmdb_assets

- **Source:** Snowflake `ZONTIQUE_LEGACY.CMDB.ASSETS` (table), via Fabric Mirroring
- **Bronze:** `lh_bronze.CMDB.ASSETS (mirrored database shortcut)`
- **Silver:** `lh_silver.dbo.silver_cmdb_applications + lh_silver.dbo.silver_cmdb_scopes` written by `nb_silver_cmdb`; grain: one application / one cloud scope
- **Gold:** `wh_gold.dbo.dim_application`, `wh_gold.dbo.dim_scope`

**Row rules** (every Bronze row ends in Silver, the quarantine or the merge log):

| Rule | Action | Reason code | dq |
|---|---|---|---|
| application name equal after removing case, spaces and punctuation | merge | `DUPLICATE` | M01 |
| scope name equal after lower-casing | merge | `DUPLICATE` | M04 |

**Columns:**

| Target | Source | Rule | dq |
|---|---|---|---|
| `application_id` (silver_cmdb_applications) | asset_id | survivor = lowest asset_id |  |
| `application_name` (silver_cmdb_applications) | asset_name | copy |  |
| `application_code` (silver_cmdb_applications) | application_code | upper-case |  |
| `department` (silver_cmdb_applications) | department | finance name by rules, else gated AI | M02 |
| `cost_center` (silver_cmdb_applications) | cost_center | left-pad to 4 digits | M11 |
| `owner_email_hash` (silver_cmdb_applications) | owner_email | sha256(lower(trim)) - PII never leaves Bronze | M09 |
| `owner_email_valid` (silver_cmdb_applications) | owner_email | email pattern | M09 |
| `created_date` (silver_cmdb_applications) | created_date | ISO / dd/MM / MM/dd -> date | M03 |
| `last_modified_utc` (silver_cmdb_applications) | last_modified_utc | ISO with Z or +00:00 -> timestamp | M12 |
| `scope_id` (silver_cmdb_scopes) | asset_id | survivor = lower-case name first |  |
| `scope_name` (silver_cmdb_scopes) | asset_name | lower(trim) |  |
| `application_code` (silver_cmdb_scopes) | asset_name, asset_group_id | code in the scope name, else the group's application | M05, M06 |
| `mapping_source` (silver_cmdb_scopes) | derived | NAME (no group) \| NAME (stale group) \| NAME = GROUP \| GROUP \| UNRESOLVED | M05, M06 |
| `mapping_stale` (silver_cmdb_scopes) | mapping_last_verified | older than 18 months before 2026-10-31 | M10 |
| `cmdb_status` (silver_cmdb_scopes) | status | copy | M08 |
| `app_lifecycle` (silver_cmdb_scopes) | silver_cmdb_applications.lifecycle_status | lookup | M07 |

## cmdb_asset_groups

- **Source:** Snowflake `ZONTIQUE_LEGACY.CMDB.ASSET_GROUPS` (table), via Fabric Mirroring
- **Bronze:** `lh_bronze.CMDB.ASSET_GROUPS (mirrored database shortcut)`
- **Silver:** `lh_silver.dbo.silver_cmdb_asset_groups` written by `nb_silver_cmdb`; grain: one group per application
- **Gold:** none (reference data)

**Row rules** (every Bronze row ends in Silver, the quarantine or the merge log):

| Rule | Action | Reason code | dq |
|---|---|---|---|
| second group for the same application (keep the one scopes use) | merge | `DUPLICATE` | M13 |

**Columns:**

| Target | Source | Rule | dq |
|---|---|---|---|
| `asset_group_id` | asset_group_id | copy |  |
| `application_id` | application_asset_id | copy |  |

## vm_backup_jobs

- **Source:** Azure Backup reports `vm-backups/jobs/backup_jobs_YYYYMMDD.csv` (CSV, one file a day), via OneLake shortcut
- **Bronze:** `lh_bronze.bkp.backup_jobs (nb_bronze_files)`
- **Silver:** `lh_silver.dbo.silver_backup_jobs` written by `nb_silver_backup`; grain: one job; key: `job_id`
- **Gold:** `wh_gold.dbo.fact_backup_job`, `wh_gold.dbo.fact_vm_backup_coverage`

**Row rules** (every Bronze row ends in Silver, the quarantine or the merge log):

| Rule | Action | Reason code | dq |
|---|---|---|---|
| job_id repeated in a later file | merge | `FILE_OVERLAP` | D06 |
| status Completed with size <= 0 | quarantine | `COMPLETED_WITH_SIZE_LE_0` | D05 |

**Columns:**

| Target | Source | Rule | dq |
|---|---|---|---|
| `job_id` | job_id | copy |  |
| `vm_name` | vm_name | lower(trim), drop .zontique.local | D04 |
| `resource_group` | vm_resource_id | resource group from the id, lower-case |  |
| `application_code` | silver_cmdb_scopes | lookup by resource_group |  |
| `vm_in_cmdb` | derived | resource group known to the CMDB | D02 |
| `job_start` | job_start_utc | ISO / dd.MM.yyyy HH:mm -> timestamp | D09 |
| `backup_size_gb` | backup_size_gb \| BackupSizeGB | header alias (schema drift) + numeric | D07 |
| `status` | status | copy |  |

**Gold rules:** `fact_vm_backup_coverage.is_unprotected_prod`: prod VM with no successful job since 2026-10-25 (D03)

**Completeness:** daily file missing → `MISSING_DAILY_FILE` (D08)

## vm_backup_storage

- **Source:** Azure Backup reports `vm-backups/storage/backup_storage_YYYYMM.csv` (CSV, one file a month), via OneLake shortcut
- **Bronze:** `lh_bronze.bkp.backup_storage (nb_bronze_files)`
- **Silver:** `lh_silver.dbo.silver_backup_storage` written by `nb_silver_backup`; grain: VM x month
- **Gold:** `wh_gold.dbo.fact_backup_cost`

**Columns:**

| Target | Source | Rule | dq |
|---|---|---|---|
| `month` | month | yyyy-MM -> first of month |  |
| `vm_name` | vm_name | lower(trim), drop .zontique.local | D04 |
| `storage_cost_usd` | storage_cost_usd | numeric |  |
| `retained_storage_gb` | retained_storage_gb | numeric |  |
| `is_orphaned` | derived | ProtectionStopped and no VM cost line since the month started | D01 |

## license_products

- **Source:** Azure SQL `dbo.license_products` (table), via Fabric Mirroring
- **Bronze:** `lh_bronze.dbo.license_products (mirrored database shortcut)`
- **Silver:** `lh_silver.dbo.silver_license_products` written by `nb_silver_license`; grain: product
- **Gold:** `wh_gold.dbo.dim_product`

**Columns:**

| Target | Source | Rule | dq |
|---|---|---|---|
| `product_id` | product_id | copy |  |
| `product_name` | product_name | copy |  |

## license_entitlements

- **Source:** Azure SQL `dbo.license_entitlements` (table), via Fabric Mirroring
- **Bronze:** `lh_bronze.dbo.license_entitlements (mirrored database shortcut)`
- **Silver:** `lh_silver.dbo.silver_license_entitlements` written by `nb_silver_license`; grain: entitlement
- **Gold:** `wh_gold.dbo.fact_license_position`

**Columns:**

| Target | Source | Rule | dq |
|---|---|---|---|
| `entitlement_id` | entitlement_id | integer |  |
| `quantity_cores` | quantity | integer |  |
| `unit_cost_usd` | unit_cost_usd | decimal |  |
| `is_expired` | end_date | end_date before 2026-10-31 | D08 |

## license_installations

- **Source:** Azure SQL `dbo.installations` (table (discovery tool feed)), via Fabric Mirroring
- **Bronze:** `lh_bronze.dbo.installations (mirrored database shortcut)`
- **Silver:** `lh_silver.dbo.silver_license_installations` written by `nb_silver_license`; grain: installation
- **Gold:** `wh_gold.dbo.fact_license_installation`, `wh_gold.dbo.fact_license_position`

**Row rules** (every Bronze row ends in Silver, the quarantine or the merge log):

| Rule | Action | Reason code | dq |
|---|---|---|---|
| same host, product, date, cores, model and environment | merge | `DUPLICATE` | D04 |

**Columns:**

| Target | Source | Rule | dq |
|---|---|---|---|
| `installation_id` | installation_id | copy |  |
| `product_id` | product_id, raw_product_name | source id, else exact name, else gated ai.classify | D01 |
| `product_method` | derived | SOURCE \| RULE \| AI \| UNRESOLVED | D01 |
| `cores` | core_count | numeric, empty -> VM size cores | D05 |
| `host_in_cloud` | derived | host has VM cost lines in FOCUS | D02, D03 |
| `double_licensing` | derived | BYOL Windows/SQL on a VM that also pays PAYG license charges | D06 |

**Gold rules:** `fact_license_position.core_shortfall`: BYOL cores installed minus active entitled cores; > 0 is over-deployment (D07)

## Gold columns

| Table | Columns |
|---|---|
| `fact_cost` | `date_key`, `provider`, `sub_account_id`, `scope_key`, `application_code`, `cost_center`, `allocation_method`, `billed_cost`, `effective_cost`, `is_shadow_it`, `is_zombie_spend` |
| `fact_budget` | `month_start`, `cost_center_code`, `fiscal_year`, `budget_cost`, `amount_scaled_x1000`, `_row_hash` |
| `fact_budget_vs_actual` | `month_start`, `cost_center_code`, `budget_cost`, `actual_cost`, `variance` |
| `fact_backup_cost` | `month_start`, `vm_name`, `resource_group`, `application_code` |
| `fact_backup_job` | `job_id`, `date_key`, `vm_name`, `application_code`, `policy_name` |
| `fact_license_position` | `product_id`, `byol_cores_installed`, `cores_entitled_active`, `cores_expired`, `core_shortfall`, `annual_entitlement_cost` |
| `dim_application` | `application_code`, `application_id`, `application_name`, `department`, `cost_center_code` |
