# Data profiling: the five legacy systems as delivered

Profiling ran **before** any mapping or rule was written. Its findings became the row rules, column rules and
completeness checks in the [source-to-target mapping](../source-to-target.md) and the [DQ rules catalogue](../dq-rules.md).

| System | Page | Tables | Rows |
|---|---|---|---|
| Snowflake COST (FOCUS 1.2, 69 monthly exports) | [snowflake-cost.md](snowflake-cost.md) | FOCUS_COST | 275,649 |
| Snowflake CMDB | [snowflake-cmdb.md](snowflake-cmdb.md) | ASSETS, ASSET_GROUPS | 123 + 21 |
| Snowflake FIN | [snowflake-fin.md](snowflake-fin.md) | BUDGET | 577 |
| Azure SQL license inventory | [azure-sql-license.md](azure-sql-license.md) | license_products, license_entitlements, installations | 8 + 13 + 177 |
| VM backup report files (120 daily + 5 monthly CSVs) | [vm-backups.md](vm-backups.md) | backup_jobs, backup_storage | 11,098 + 2,395 |

Regenerate with `make data profile` (about 40 s). Machine-readable output: [`profile.json`](profile.json).
In Fabric the same profile is produced by `nb_profile_legacy` and Copilot was used to explore it.

## How to read a page

- **Type** is inferred: a column is `number`, `date` or `timestamp` when at least 95 % of its values parse as one.
- **Off-type** counts values that don't fit that type, or dates not in ISO form. These values are what the
  parsing rules must handle.
- **Case/space variants** counts distinct values that collapse once they are trimmed and lower-cased.
- Personal data (`owner_name`, `owner_email`) is never printed, only null and format counts. In Silver these columns
  are SHA-256 hashed, and they are never sent to an AI function.

## What profiling found, and what we did about it

| Finding (profile) | System | Became rule | Defects |
|---|---|---|---|
| 1,668 lines in one export use `MM/dd/yyyy HH:mm` instead of ISO timestamps | COST | multi-format `parse_ts`; quarantine if still unreadable | C11 |
| One export file repeats a whole day with a new `x_ExportRunId` (same content hash) | COST | content-hash de-duplication, `EXPORT_RERUN` merge | C01 |
| Tag keys in 5 spellings (`application`, `Application`, `APP`, `app_code`, …), tag values that are names or typos | COST | canonical keys, code / suffix / name rules, then gated AI | C02-C04 |
| No usage lines for Google Cloud on 2026-09-14 | COST | `MISSING_DAY` completeness gap (flag, never invent) | C09 |
| `cost_center` / `cost_center_code` with 3 and 4 digits | CMDB, FIN | left-pad to 4 digits | M11, B02 |
| Dates as `dd/MM/yyyy`, `MM/dd/yyyy`, `N/A` | CMDB, FIN | multi-format `parse_date`, ambiguity flag | M03, B06 |
| Upper-case duplicates of applications and scopes | CMDB | name-key de-duplication, survivor = lowest id / lower-case name | M01, M04 |
| 21 asset groups for 20 applications | CMDB | one group per application (keep the one scopes use) | M13 |
| 3 exact duplicate budget lines, 1 negative amount, amounts 1000x too small | FIN | merge, `NEGATIVE_AMOUNT` quarantine, x1000 fix with flag | B01, B04, B03 |
| Department names in 20 spellings for 14 codes | FIN, CMDB | most frequent spelling per code; AI for the rest | B08, M02 |
| `product_id` empty on 29 % of installations, discovery names vary | License | exact name rule, then gated `ai.classify` | D01 |
| 1,531 job ids repeated across overlapping daily files | Backups | `FILE_OVERLAP` merge keyed on `job_id` | D06 |
| Header drift: `backup_size_gb` renamed `BackupSizeGB`, new `SOURCE_REGION` | Backups | header aliases + `_schema_version` | D07 |
| `Completed` jobs with size ≤ 0 | Backups | `COMPLETED_WITH_SIZE_LE_0` quarantine | D05 |
| 3 daily files missing (2026-07-27, 2026-09-21, 2026-10-12) | Backups | `MISSING_DAILY_FILE` gap from the file manifest | D08 |
| VM names in 8 spellings (case, `.zontique.local`) | Backups | normalised `vm_name` | D04 |
