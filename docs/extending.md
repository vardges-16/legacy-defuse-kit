# Adding a new source or entity

The checklist used for the five systems. Follow it in order: each step produces something the next step needs.

1. **Profile it first.** Add the files or table to `ldk.profiling.SYSTEMS` (offline) and to `nb_profile_legacy`
   (Fabric). Read the page: types, off-type values, duplicates, case variants, header drift, gaps.
2. **Land it in Bronze unchanged.** Use a database through **Mirroring** and files through a **OneLake shortcut**
   plus `nb_bronze_files`. Register the object in `BRONZE` in `nb_ledger_utils`. Every row gets `_row_hash`, and
   files get a manifest row each.
3. **Write the mapping before the notebook.** Add an entity block to `mapping/source_to_target.yaml`: source,
   grain, key, row rules (merge or quarantine, with a reason code), column rules and completeness rules.
   Run `make s2t`. The drift gate fails until the notebook and the replay write those columns.
4. **Write the Silver notebook** with the ledger helpers only: `quarantine`, `dedupe`, `log_step`, `log_gap`,
   and `ai_resolve` for leftovers that need AI. Rows in must equal rows out + quarantined + merged. Hash PII
   with `hash_pii`.
5. **Mirror the rules in `src/ldk/silver.py`** and add the entity to `ENTITIES` in `src/ldk/reconcile.py` (and to
   `ENTITIES` in `nb_reconcile`). That gives the three Trust Ledger check groups.
6. **Write a contract.** Add `contracts/silver_<entity>.odcs.yaml` with the columns and quality rules. Add a
   materialized lake view to `nb_silver_contract` for the rules that must stop a refresh.
7. **Add it to Gold** in `usp_build_gold`. Add the Gold columns to `gold_columns` in the mapping, and the tables
   and measures (with `///` descriptions) to `sm_finops`. Run `make catalog`.
8. **Prove it.** Add the planted defects to the generator and the answer key, a truth check in
   `reconcile.truth_checks`, and a self-test case that breaks the new rule. Then run `make all`.
9. **Govern it.** Purview scan, glossary terms, the data product, and a sensitivity label.
