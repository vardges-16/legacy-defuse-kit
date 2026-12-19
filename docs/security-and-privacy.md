# Security and privacy

## Identity and access

| Who / what | Access | How |
|---|---|---|
| Data team | Workspace member on `ldk-workspace` | Entra ID |
| Report and app viewers | Item-level share of `rpt_finops_executive` and `ldk_trust_console` only; no workspace access | Power BI / Fabric item permissions |
| Fabric App `ldk_trust_console` | Read-only connector to `lh_trust`, **delegated** (each viewer's own permissions) | Fabric Apps |
| Data agent `trust-ledger-agent`, Foundry agent `ledger-explainer` | On behalf of the signed-in user | Fabric data agent, Foundry Fabric tool |
| `LEDGER_READER` (Snowflake) | Read-only role for the source = Bronze check | password in Key Vault `kv-ldk-2446996`, read with `notebookutils.credentials.getSecret` |
| `PURVIEW_SCAN` (Snowflake) | `SNOWFLAKE.OBJECT_VIEWER` for catalog scans | Purview credential |

## Secrets

- No secret in the repository, including its history; gitleaks runs on every push (`.github/workflows/ci.yml`).
- The only runtime secret (the Snowflake reader password) is in Key Vault. It has been rotated once, and
  reconciliation still passed 35/35 afterwards.
- Local configuration (`.env`, `*.local.*`) must never be committed.

## Personal data

| Data | Where | Treatment |
|---|---|---|
| Application owner name and email (CMDB) | Bronze only | SHA-256 of the trimmed, lower-cased value in Silver (`owner_*_hash`), plus an `owner_email_valid` flag |
| Same | AI Functions | **Never sent.** Only tag values, service names, department names and product names reach the model |
| Same | Profiling output | Counts only (null %, invalid format), never values |

Every person and email in the data is synthetic (`zontique.com`), made by `generators/generate_zontique.py`.

## Governance

- **Microsoft Purview** scans Snowflake, Azure SQL and Fabric (`datatrace`). The domain *Legacy Defuse Kit* has
  8 glossary terms, 2 data products with access policies (purpose, 90-day limit, approver, no copies) and an OKR.
- Data-use terms: [data-use-terms.md](data-use-terms.md).
- Sensitivity labels and endorsements are set on the Fabric items.
- Every pipeline run is audited in `meta_pipeline_runs` and `meta_pipeline_activity_runs`.

## Reporting a problem

Open a private security advisory on the GitHub repository. Never put credentials in an issue.
