# Runbook

Operating the Legacy Defuse Kit in Fabric, plus the offline equivalent of each step.

## Daily run

The pipeline `one_pipeline_to_rule_them_all` (folder `fabric/pl_ldk_end_to_end.DataPipeline`) is scheduled daily.
Every notebook receives `@pipeline().RunId`, so all ledger rows of one run share a `run_id`.

| Step | Activity | What it does |
|---|---|---|
| 1 | `bronze_silver` → `nb_orchestrator` | one Spark session, `runMultiple` DAG: `nb_bronze_files` → `nb_silver_cmdb` → budget and cost in parallel → license and backup (after cost) → `nb_silver_contract` |
| 2 | `gold_build` | `EXEC usp_build_gold` in `wh_gold` |
| 3 | `reconcile` → `nb_reconcile` | 35 checks; reads Snowflake as `LEDGER_READER` (environment `env_ldk_reconcile`) |
| 4 | `ai_score` → `nb_ai_score` | precision / recall / F1 against the answer keys |
| 5 | `run_audit` → `nb_run_audit` | collects activity runs and failed checks into `meta_pipeline_runs`; exit value fails the run |
| 6 | `if_run_failed` | turns the pipeline red if step 5 found a failed step or check |

**Healthy run:** the pipeline is green, the report banner says *Data verified · 9/9 reconciled · 0 rows lost*,
and the console's Overview shows every entity green.

Offline: `make data replay` runs the same steps and exits 1 if the certificate is withheld.

## When something is red

| Symptom | Look at | Likely cause | Action |
|---|---|---|---|
| Reconcile `PENDING` | `meta_reconciliation.note` | Snowflake unreachable, or the `LEDGER_READER` secret is missing or expired | Check the Key Vault secret and the Snowflake user; re-run `reconcile` only |
| `1 rows: source = bronze` FAIL | `meta_load_ledger` (bronze), mirror status | Mirror behind or paused | Wait for the mirror to catch up, or restart it; re-run from step 1 |
| `2 rows …` FAIL | `meta_load_ledger` row with `balanced = false` | A Silver notebook dropped rows without logging them (a bug) | Don't publish. Find the step, fix the notebook, re-run. Never "fix" the ledger |
| `2 rows: bronze rows not found anywhere` > 0 | Bronze vs Silver hashes for the entity | Row content changed after hashing, or a merge wasn't logged | Same as above |
| `3 amount: silver = gold` FAIL | `usp_build_gold` | Join fan-out or filter in Gold | Fix the SQL; re-run `gold_build` and `reconcile` |
| Contract MLV refresh fails | Lakehouse → Materialized lake views → data quality | A value broke a contract (for example, AI value waiting for review leaves `service_category` empty) | Approve or reject in `nb_ai_review`, re-run `nb_silver_cost`, then `nb_silver_contract` |
| New items in the review queue | `meta_ai_review_queue`, console Quality page | AI answers below the 0.6 similarity gate | Review in `nb_ai_review`; approved values become rules |
| New `meta_completeness` gaps | console, report *Allocation & hygiene* | A source didn't deliver a day, month or file | Ask the source owner to re-deliver; nothing is estimated |
| Everything fails at once (SQL, agent, app) | Capacity metrics app | F2 throttled by overlapping heavy jobs | Pause and resume the capacity; don't run the pipeline, Purview scans and agent tests together |
| Notebook fails only in the pipeline | activity error | `%pip` is blocked in pipeline runs, or the child's default lakehouse differs from the parent's | Use the environment `env_ldk_reconcile`; parent default lakehouse `lh_silver` |

## Re-running

- Re-running the whole pipeline is safe: Silver and Gold are rebuilt, and ledger rows are appended under a new `run_id`.
- Re-running a single step is fine as long as every later step runs after it (Gold → reconcile → audit).

## Routine tasks

| Task | How | How often |
|---|---|---|
| Rotate the Snowflake reader password | Snowflake `ALTER USER`, then update the Key Vault secret `snowflake-ledger-reader-pwd`; run `reconcile` | every 90 days |
| Review AI queue | `nb_ai_review` | after each run with new items |
| Purview scan | `datatrace` scan on Snowflake, Azure SQL, Fabric | weekly, outside the pipeline window |
| Re-profile a source after a schema change | `nb_profile_legacy` / `make profile` | on change |
| Refresh generated docs | `make docs` (CI fails if stale) | with every change to mapping or model |
