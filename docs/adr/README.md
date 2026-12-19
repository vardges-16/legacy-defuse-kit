# Architecture decision records

Short records of the decisions that shaped the Legacy Defuse Kit (context → decision → consequences).
The running log with dates is in the project's *decisions and status* page; these are the ones worth defending.

| # | Decision | Status |
|---|---|---|
| 0001 | [Mirror the sources, don't copy them](0001-mirror-the-sources-don-t-copy-them.md) | Accepted |
| 0002 | [FOCUS 1.2 as the cost model; EffectiveCost for spend, BilledCost for invoices](0002-focus-1-2-as-the-cost-model-effectivecost-for-spend-bil.md) | Accepted |
| 0003 | [Medallion with a separate Trust lakehouse](0003-medallion-with-a-separate-trust-lakehouse.md) | Accepted |
| 0004 | [Row hash on every Bronze row; quarantine or merge, never drop](0004-row-hash-on-every-bronze-row-quarantine-or-merge-never.md) | Accepted |
| 0005 | [Gold in a Warehouse built by one T-SQL procedure, tables only](0005-gold-in-a-warehouse-built-by-one-t-sql-procedure-tables.md) | Accepted |
| 0006 | [One Direct Lake semantic model](0006-one-direct-lake-semantic-model.md) | Accepted |
| 0007 | [Rules first, AI only for what rules can't resolve, behind a gate](0007-rules-first-ai-only-for-what-rules-can-t-resolve-behind.md) | Accepted |
| 0008 | [PII is hashed in Silver and never sent to AI](0008-pii-is-hashed-in-silver-and-never-sent-to-ai.md) | Accepted |
| 0009 | [Completeness gaps are flagged, never filled](0009-completeness-gaps-are-flagged-never-filled.md) | Accepted |
| 0010 | [Data contracts as materialized lake views that fail, plus ODCS files](0010-data-contracts-as-materialized-lake-views-that-fail-plu.md) | Accepted |
| 0011 | [Secrets in Key Vault, read-only service users, delegated access](0011-secrets-in-key-vault-read-only-service-users-delegated.md) | Accepted |
| 0012 | [Trust console as a Fabric App, not a second report](0012-trust-console-as-a-fabric-app-not-a-second-report.md) | Accepted |
| 0013 | [An offline twin of the rules path, with a signed run certificate](0013-an-offline-twin-of-the-rules-path-with-a-signed-run-cer.md) | Accepted |
| 0014 | [Docs are generated where possible and gated in CI](0014-docs-are-generated-where-possible-and-gated-in-ci.md) | Accepted |
