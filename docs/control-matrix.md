# Control matrix

Each risk the challenge raises, the control that addresses it, where the control is built and the evidence that it
works. **Test** names the check in the run certificate or the pytest test that would fail if the control broke.

| ID | Risk | Control | Built in | Evidence | Test |
|---|---|---|---|---|---|
| C-01 | Rows lost between source and Bronze | Source row and amount control totals compared with Bronze | `nb_reconcile` (Snowflake read-only `LEDGER_READER`), `ldk.reconcile` | `meta_reconciliation`, `reconciliation.csv` | `1 rows: source = bronze`, `1 amount: source = bronze` |
| C-02 | Rows silently dropped in cleansing | rows in = rows out + quarantined + merged, every step | `nb_ledger_utils.log_step`, `ldk.ledger` | `meta_load_ledger`, `load.csv` (`balanced`) | `2 rows: bronze = silver + quarantined + merged`; self-test *Quarantined rows are not logged* |
| C-03 | A row replaced by another (counts still balance) | Every Bronze `_row_hash` found in Silver, quarantine or merge log | same | `quarantined.csv`, `merges.csv` | `2 rows: bronze rows not found anywhere = 0`; self-test *A Silver row hash changes* |
| C-04 | Amounts altered by cleansing or Gold | Amount reconciliation Bronze → Silver and Silver → Gold, tolerance $0.01 | `nb_reconcile`, `ldk.reconcile` | `meta_reconciliation` | `2 amount …`, `3 amount: silver = gold`; self-test *A Gold amount drifts by $100* |
| C-05 | Duplicates counted twice | Content-hash and business-key de-duplication with a survivor | `nb_silver_*`, `ldk.ledger.dedupe` | `meta_merge_log` (`survivor_hash`) | `4 rows after de-duplication = answer key`; contract `*_unique` |
| C-06 | Missing deliveries go unnoticed | File manifest and day/month completeness checks | `nb_bronze_files`, `nb_silver_cost`, `nb_silver_budget` | `meta_file_manifest`, `meta_completeness`, `gaps.csv` | `4 missing Google Cloud day found = answer key`; `test_known_defects_are_handled` |
| C-07 | Bad values reach Gold | Data contracts: CHECK constraints that fail the refresh (MLV) and ODCS rules | `nb_silver_contract`, `contracts/` | MLV data-quality report, `reconciliation.csv` group 5 | 34 `5 contract: …` checks; self-tests *negative budget*, *job written twice* |
| C-08 | Schema drift breaks or skews a load | Header aliases and `_schema_version` per file | `nb_bronze_files`, `ldk.sources` | `meta_file_manifest.schema_version` | `test_source_row_counts` (all 11,098 job rows loaded across both schemas) |
| C-09 | Wrong AI label enters financial data | Closed label set + similarity gate + human review; AI never changes row counts | `nb_ledger_utils.ai_resolve`, `nb_ai_review` | `meta_ai_decisions`, `meta_ai_review_queue`, `meta_ai_scorecard` | `nb_ai_score` precision, recall, F1 vs answer key |
| C-10 | Personal data exposed | Owner name and email hashed in Silver; never in AI prompts | `nb_silver_cmdb`, `ldk.hashing.hash_pii` | contract `no_plain_email` | `test_pii_never_reaches_silver` |
| C-11 | Secrets leaked | Key Vault only; gitleaks on every push and on full history | Key Vault `kv-ldk-2446996`, `.github/workflows/ci.yml` | CI `secrets` job | gitleaks |
| C-12 | Excess privilege through app or agents | Read-only service users; app and agents run on behalf of the user | Fabric App connector, data agent, Foundry agent | item permissions | manual review (see [security](security-and-privacy.md)) |
| C-13 | Evidence edited after the fact | Run certificate sealed with SHA-256 over its content and input hashes | `ldk.certificate` | `certificate.json` | `ldk verify`; self-test *certificate verdict edited after sealing* |
| C-14 | Documentation drifts from the code | S2T mapping, KPI catalogue and dictionary checked against notebooks, SQL and TMDL | `ldk s2t`, `ldk catalog --check` | CI `replay` job | `test_mapping_matches_code`, `test_generated_docs_are_current` |
| C-15 | A failed step goes unnoticed | Run audit marks the pipeline red on any failed step or failed check | `nb_run_audit`, pipeline `if_run_failed` | `meta_pipeline_runs`, `meta_pipeline_activity_runs`, console app | pipeline status |
| C-16 | Lineage can't be shown to an auditor | Purview scan of Snowflake, Azure SQL and Fabric; row lineage by hash | Purview `datatrace`, domain *Legacy Defuse Kit* | Purview lineage view, [lineage](data/lineage.md) | manual |
