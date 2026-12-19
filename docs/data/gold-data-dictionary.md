# Gold data dictionary

Tables of the semantic model `sm_finops` (Direct Lake on OneLake). Gold tables are built by `sql/wh_gold/usp_build_gold.sql` in the warehouse `wh_gold`; `meta_*` tables come from the Trust Ledger lakehouse `lh_trust`. Generated from TMDL by `make catalog`. Column lineage back to the sources: [source-to-target mapping](source-to-target.md).

| Table | Kind | Columns | Measures |
|---|---|---|---|
| [dim_application](#dim-application) | dimension | 9 | 0 |
| [dim_cost_center](#dim-cost-center) | dimension | 9 | 0 |
| [dim_date](#dim-date) | dimension | 7 | 0 |
| [dim_product](#dim-product) | dimension | 5 | 0 |
| [dim_scope](#dim-scope) | dimension | 6 | 0 |
| [dim_service](#dim-service) | dimension | 3 | 0 |
| [fact_backup_cost](#fact-backup-cost) | fact | 11 | 2 |
| [fact_backup_job](#fact-backup-job) | fact | 9 | 3 |
| [fact_budget](#fact-budget) | fact | 6 | 6 |
| [fact_budget_vs_actual](#fact-budget-vs-actual) | fact | 5 | 0 |
| [fact_cost](#fact-cost) | fact | 32 | 18 |
| [fact_license_installation](#fact-license-installation) | fact | 13 | 3 |
| [fact_license_position](#fact-license-position) | fact | 6 | 4 |
| [fact_vm_backup_coverage](#fact-vm-backup-coverage) | fact | 10 | 4 |
| [meta_pipeline_runs](#meta-pipeline-runs) | trust | 13 | 3 |
| [meta_trust_summary](#meta-trust-summary) | trust | 17 | 5 |

## dim_application

Source: `[dbo].[dim_application]`

| Column | Type | Visible | Description |
|---|---|---|---|
| `application_code` | string | yes | CMDB owner of scope_key, else application tag by rules (key variants, code suffix, exact name), else gated AI (from cost `Tags + CMDB scope`) |
| `application_id` | string | yes | survivor = lowest asset_id (from cmdb_assets `asset_id`) |
| `application_name` | string | yes | copy (from cmdb_assets `asset_name`) |
| `department` | string | yes | finance name by rules, else gated AI (from cmdb_assets `department`) |
| `cost_center_code` | string | yes | 4-digit finance cost center (leading zeros restored). |
| `criticality` | string | yes |  |
| `lifecycle_status` | string | yes |  |
| `owner_email_hash` | string |  | sha256(lower(trim)) - PII never leaves Bronze (from cmdb_assets `owner_email`) |
| `owner_email_valid` | boolean | yes | email pattern (from cmdb_assets `owner_email`) |

## dim_cost_center

Source: `[dbo].[dim_cost_center]`

| Column | Type | Visible | Description |
|---|---|---|---|
| `cost_center_code` | string | yes | 4-digit finance cost center (leading zeros restored). |
| `cost_center_name` | string | yes |  |
| `department_code` | string | yes | copy (from budget `department_code`) |
| `department_name` | string | yes | most frequent spelling per department_code (from budget `department_name`) |
| `business_code` | string | yes |  |
| `business_name` | string | yes |  |
| `business_unit_code` | string | yes |  |
| `business_unit_name` | string | yes |  |
| `has_application` | boolean | yes |  |

## dim_date

Source: `[dbo].[dim_date]`

| Column | Type | Visible | Description |
|---|---|---|---|
| `date_key` | dateTime | yes | Calendar date (from charge_date or job_date); joins dim_date. |
| `year` | int64 | yes |  |
| `month_no` | int64 | yes |  |
| `month_start` | dateTime | yes | First day of the month; joins dim_date.month_start. |
| `month_name` | string | yes |  |
| `quarter_no` | int64 | yes |  |
| `is_weekend` | int64 | yes |  |

## dim_product

Source: `[dbo].[dim_product]`

| Column | Type | Visible | Description |
|---|---|---|---|
| `product_id` | int64 | yes | copy (from license_products `product_id`) |
| `product_name` | string | yes | copy (from license_products `product_name`) |
| `product_family` | string | yes |  |
| `edition` | string | yes |  |
| `license_metric` | string | yes |  |

## dim_scope

Source: `[dbo].[dim_scope]`

| Column | Type | Visible | Description |
|---|---|---|---|
| `scope_key` | string | yes | Azure: resource group from ResourceId, else x_ResourceGroupName; Google Cloud: SubAccountId; lower-case (from cost `ResourceId, x_ResourceGroupName, SubAccountId`) |
| `provider` | string | yes | copy (from cost `ProviderName`) |
| `sub_account_name` | string | yes |  |
| `application_code` | string | yes | CMDB owner of scope_key, else application tag by rules (key variants, code suffix, exact name), else gated AI (from cost `Tags + CMDB scope`) |
| `is_shadow_it` | boolean | yes | scope_key not in silver_cmdb_scopes (from cost `derived`) |
| `cmdb_status` | string | yes | copy (from cmdb_assets `status`) |

## dim_service

Source: `[dbo].[dim_service]`

| Column | Type | Visible | Description |
|---|---|---|---|
| `provider` | string | yes | copy (from cost `ProviderName`) |
| `service_name` | string | yes | copy; non-standard names -> gated ai.classify (AI path only) (from cost `ServiceName`) |
| `service_category` | string | yes | copy; empty -> from service name (AI path only) (from cost `ServiceCategory`) |

## fact_backup_cost

Source: `[dbo].[fact_backup_cost]`

| Column | Type | Visible | Description |
|---|---|---|---|
| `month_start` | dateTime |  | First day of the month; joins dim_date.month_start. |
| `vm_name` | string | yes | lower(trim), drop .zontique.local (from vm_backup_jobs `vm_name`) |
| `resource_group` | string | yes | resource group from the id, lower-case (from vm_backup_jobs `vm_resource_id`) |
| `application_code` | string |  | CMDB owner of scope_key, else application tag by rules (key variants, code suffix, exact name), else gated AI (from cost `Tags + CMDB scope`) |
| `cost_center_code` | string |  | 4-digit finance cost center (leading zeros restored). |
| `vm_in_cmdb` | boolean | yes | resource group known to the CMDB (from vm_backup_jobs `derived`) |
| `protection_state` | string | yes |  |
| `retained_storage_gb` | double | yes | numeric (from vm_backup_storage `retained_storage_gb`) |
| `storage_cost_usd` | double | yes | numeric (from vm_backup_storage `storage_cost_usd`) |
| `is_orphaned` | boolean | yes | ProtectionStopped and no VM cost line since the month started (from vm_backup_storage `derived`) |
| `_row_hash` | string |  | sha256 of '\|\|'-joined values, '<null>' for nulls (lineage key) (from cost `all data columns`) |

## fact_backup_job

Source: `[dbo].[fact_backup_job]`

| Column | Type | Visible | Description |
|---|---|---|---|
| `job_id` | string | yes | copy (from vm_backup_jobs `job_id`) |
| `date_key` | dateTime |  | Calendar date (from charge_date or job_date); joins dim_date. |
| `vm_name` | string | yes | lower(trim), drop .zontique.local (from vm_backup_jobs `vm_name`) |
| `application_code` | string |  | CMDB owner of scope_key, else application tag by rules (key variants, code suffix, exact name), else gated AI (from cost `Tags + CMDB scope`) |
| `policy_name` | string | yes |  |
| `status` | string | yes | copy (from vm_backup_jobs `status`) |
| `backup_size_gb` | double | yes | header alias (schema drift) + numeric (from vm_backup_jobs `backup_size_gb \| BackupSizeGB`) |
| `error_code` | string | yes |  |
| `_row_hash` | string |  | sha256 of '\|\|'-joined values, '<null>' for nulls (lineage key) (from cost `all data columns`) |

## fact_budget

Source: `[dbo].[fact_budget]`

| Column | Type | Visible | Description |
|---|---|---|---|
| `month_start` | dateTime |  | First day of the month; joins dim_date.month_start. |
| `cost_center_code` | string |  | 4-digit finance cost center (leading zeros restored). |
| `fiscal_year` | int64 | yes | integer (from budget `fiscal_year`) |
| `budget_cost` | double | yes |  |
| `amount_scaled_x1000` | boolean |  | true when the x1000 fix applied (from budget `derived`) |
| `_row_hash` | string |  | sha256 of '\|\|'-joined values, '<null>' for nulls (lineage key) (from cost `all data columns`) |

## fact_budget_vs_actual

Source: `[dbo].[fact_budget_vs_actual]`

| Column | Type | Visible | Description |
|---|---|---|---|
| `month_start` | dateTime | yes | First day of the month; joins dim_date.month_start. |
| `cost_center_code` | string | yes | 4-digit finance cost center (leading zeros restored). |
| `budget_cost` | double | yes |  |
| `actual_cost` | double | yes |  |
| `variance` | double | yes |  |

## fact_cost

Source: `[dbo].[fact_cost]`

| Column | Type | Visible | Description |
|---|---|---|---|
| `date_key` | dateTime |  | Calendar date (from charge_date or job_date); joins dim_date. |
| `billing_period_start` | dateTime | yes |  |
| `provider` | string | yes | copy (from cost `ProviderName`) |
| `billing_account_name` | string | yes |  |
| `sub_account_id` | string | yes | copy; the join key, stable when the subscription is renamed (from cost `SubAccountId`) |
| `sub_account_name` | string | yes |  |
| `scope_key` | string |  | Azure: resource group from ResourceId, else x_ResourceGroupName; Google Cloud: SubAccountId; lower-case (from cost `ResourceId, x_ResourceGroupName, SubAccountId`) |
| `resource_id` | string | yes | copy (from cost `ResourceId`) |
| `resource_name` | string | yes | copy (from cost `ResourceName`) |
| `resource_type` | string | yes |  |
| `region_id` | string | yes |  |
| `service_name` | string | yes | copy; non-standard names -> gated ai.classify (AI path only) (from cost `ServiceName`) |
| `service_category` | string | yes | copy; empty -> from service name (AI path only) (from cost `ServiceCategory`) |
| `charge_category` | string | yes | copy (from cost `ChargeCategory`) |
| `charge_frequency` | string | yes |  |
| `pricing_category` | string | yes |  |
| `commitment_discount_name` | string | yes |  |
| `application_code` | string |  | CMDB owner of scope_key, else application tag by rules (key variants, code suffix, exact name), else gated AI (from cost `Tags + CMDB scope`) |
| `cost_center_code` | string |  | 4-digit finance cost center (leading zeros restored). |
| `allocation_method` | string | yes | CMDB_SCOPE \| TAG_RULE \| NO_RESOURCE (commitment / credit) \| UNALLOCATED (from cost `derived`) |
| `billed_cost` | double | yes | strict numeric parse (invoice view) (from cost `BilledCost`) |
| `effective_cost` | double | yes | strict numeric parse (chargeback view) (from cost `EffectiveCost`) |
| `list_cost` | double | yes | strict numeric parse (from cost `ListCost`) |
| `contracted_cost` | double | yes |  |
| `consumed_quantity` | double | yes |  |
| `consumed_unit` | string | yes |  |
| `is_shadow_it` | boolean | yes | scope_key not in silver_cmdb_scopes (from cost `derived`) |
| `is_zombie_spend` | boolean | yes | CMDB status Deleted and charge_date after the deletion date (from cost `derived`) |
| `tag_missing` | boolean | yes |  |
| `tag_app_conflict` | boolean | yes |  |
| `tag_cc_conflict` | boolean | yes |  |
| `_row_hash` | string |  | sha256 of '\|\|'-joined values, '<null>' for nulls (lineage key) (from cost `all data columns`) |

## fact_license_installation

Source: `[dbo].[fact_license_installation]`

| Column | Type | Visible | Description |
|---|---|---|---|
| `installation_id` | int64 | yes | copy (from license_installations `installation_id`) |
| `host_name` | string | yes |  |
| `product_id` | int64 |  | copy (from license_products `product_id`) |
| `product_method` | string | yes | SOURCE \| RULE \| AI \| UNRESOLVED (from license_installations `derived`) |
| `cores` | int64 | yes | numeric, empty -> VM size cores (from license_installations `core_count`) |
| `license_model` | string | yes |  |
| `environment` | string | yes |  |
| `install_date` | dateTime | yes |  |
| `last_seen_date` | dateTime | yes |  |
| `host_in_cloud` | boolean | yes | host has VM cost lines in FOCUS (from license_installations `derived`) |
| `vm_deleted_still_seen` | boolean | yes |  |
| `double_licensing` | boolean | yes | BYOL Windows/SQL on a VM that also pays PAYG license charges (from license_installations `derived`) |
| `_row_hash` | string |  | sha256 of '\|\|'-joined values, '<null>' for nulls (lineage key) (from cost `all data columns`) |

## fact_license_position

Source: `[dbo].[fact_license_position]`

| Column | Type | Visible | Description |
|---|---|---|---|
| `product_id` | int64 |  | copy (from license_products `product_id`) |
| `byol_cores_installed` | int64 | yes |  |
| `cores_entitled_active` | int64 | yes |  |
| `cores_expired` | int64 | yes |  |
| `core_shortfall` | int64 | yes |  |
| `annual_entitlement_cost` | double | yes |  |

## fact_vm_backup_coverage

Source: `[dbo].[fact_vm_backup_coverage]`

| Column | Type | Visible | Description |
|---|---|---|---|
| `vm_name` | string | yes | lower(trim), drop .zontique.local (from vm_backup_jobs `vm_name`) |
| `resource_group` | string | yes | resource group from the id, lower-case (from vm_backup_jobs `vm_resource_id`) |
| `application_code` | string |  | CMDB owner of scope_key, else application tag by rules (key variants, code suffix, exact name), else gated AI (from cost `Tags + CMDB scope`) |
| `last_cost_date` | dateTime | yes |  |
| `env_class` | string | yes |  |
| `has_backup_policy` | boolean | yes |  |
| `last_success` | dateTime | yes |  |
| `jobs` | int64 | yes |  |
| `failed_jobs` | int64 | yes |  |
| `is_unprotected_prod` | boolean | yes |  |

## meta_pipeline_runs

Source: `[dbo].[meta_pipeline_runs]`

| Column | Type | Visible | Description |
|---|---|---|---|
| `run_id` | string | yes |  |
| `pipeline_name` | string | yes |  |
| `trigger_type` | string | yes |  |
| `started_at` | dateTime | yes |  |
| `ended_at` | dateTime | yes |  |
| `duration_s` | double | yes |  |
| `status` | string | yes | copy (from vm_backup_jobs `status`) |
| `failed_steps` | string | yes |  |
| `skipped_steps` | string | yes |  |
| `ledger_rows` | int64 | yes |  |
| `reconcile_checks` | int64 | yes |  |
| `reconcile_fail` | int64 | yes |  |
| `audited_at` | dateTime |  |  |

## meta_trust_summary

Source: `[dbo].[meta_trust_summary]`

| Column | Type | Visible | Description |
|---|---|---|---|
| `run_id` | string | yes |  |
| `checked_at` | dateTime | yes |  |
| `entity` | string | yes |  |
| `status` | string | yes | copy (from vm_backup_jobs `status`) |
| `source_rows` | int64 | yes |  |
| `bronze_rows` | int64 | yes |  |
| `silver_rows` | int64 | yes |  |
| `quarantined_rows` | int64 | yes |  |
| `merged_rows` | int64 | yes |  |
| `lost_rows` | int64 | yes |  |
| `bronze_amount` | double | yes |  |
| `silver_amount` | double | yes |  |
| `gold_amount` | double | yes |  |
| `checks_pass` | int64 | yes |  |
| `checks_fail` | int64 | yes |  |
| `checks_pending` | int64 | yes |  |
| `silver_run_id` | string |  |  |
