# Offline replay and run certificate

The Fabric workspace was a hackathon capacity, and it is gone. This page explains how the repository still
**proves its claims without Fabric**: the deterministic part of the pipeline is replayed on a laptop or in
CI from the same generated data, and the result is a sealed run certificate.

```bash
pip install -e ".[dev]"      # or: make install
make data                    # five legacy systems, seed 42, about 30 s
make replay                  # Bronze -> Silver -> Gold -> 86 checks -> evidence/replay/certificate.json
make verify                  # recompute the certificate's SHA-256 seal
```

## What is replayed

| Pipeline step (Fabric) | Replay (`src/ldk`) | Same rules? |
|---|---|---|
| Mirroring / shortcut → `lh_bronze`, `nb_bronze_files` | `sources.py`: reads the generated files, row hash, file manifest, header-drift aliases, missing-file gaps | yes |
| `nb_silver_cmdb`, `nb_silver_budget`, `nb_silver_cost`, `nb_silver_backup`, `nb_silver_license` (rules) | `silver.py` | yes; Spark semantics kept where they matter (nulls sort first, lower median, `regexp_extract` returns `''`) |
| `ai_resolve` (AI Functions + gate + review) | not replayed: leftovers stay `UNRESOLVED` | AI only labels values; it never adds, drops or merges a row, so every row and amount check is unaffected |
| `usp_build_gold` | `gold.py` | yes, for the tables the checks use |
| `nb_reconcile` (35 checks) | `reconcile.py` group 1–3 | yes; check names identical |
| — | group 4: 17 accuracy checks against `answer-keys/` | new |
| `nb_silver_contract` (MLV CHECKs) | `contracts.py` + `contracts/*.odcs.yaml`: group 5, 34 checks | superset |
| — | `selftest.py`: 9 planted defects, each must be caught | new |

The [source-to-target drift gate](data/source-to-target.md) (`ldk s2t`, run in CI) fails if a mapped Silver
column is written by the notebook but not by the replay, or the other way round. That stops the twin and
the notebooks from drifting apart.

## Results on seed 42

| Group | Checks | Result |
|---|---|---|
| 1 Source = Bronze | 11 | PASS |
| 2 Bronze = Silver + quarantined + merged | 21 | PASS |
| 3 Silver = Gold | 3 | PASS |
| 4 Accuracy against answer keys | 17 | PASS |
| 5 Data contracts | 34 | PASS |
| **Total** | **86** | **certificate ISSUED** |
| Self-test | 9 planted defects | 9 caught |

The Fabric run reported the same 35/35 on groups 1–3 and matched the answer key to the cent.

Two differences between the answer key and the pipeline are by design, and the check notes say so:

1. **Missing Google Cloud day (2026-09-14).** The answer key includes an estimate for the missing day
   ($210.16). The pipeline flags the gap and invents nothing ([ADR-0009](adr/0009-completeness-gaps-are-flagged-never-filled.md)).
   The unallocated-cost check therefore compares the 33 months without a gap, and a separate check proves
   that the gap was found.
2. **Budget.** The key holds the true values of the two deleted budget months and of the negative line.
   The pipeline quarantines or flags those, so the budget check compares the 39 fiscal-year × cost-center
   pairs it can know in full and lists the three it left out.

## The certificate

`evidence/replay/certificate.json` holds:
- the verdict
- counts per check group
- the SHA-256 of every input file and a digest over all of them
- ledger totals and the headline KPIs
- every check with its left value, right value and note
- the self-test results
- a `fingerprint`: the SHA-256 of the canonical JSON of everything above

To verify it, run `ldk verify <file>`. Editing a verdict, a number or an input hash changes the fingerprint.

The verdict is **ISSUED** only when every check passes; otherwise it is **WITHHELD**, and `ldk replay` exits
with code 1, which fails CI.

The evidence CSVs next to the certificate (`load`, `quarantined`, `merges`, `gaps`, `manifest`,
`reconciliation`) have the same columns as the `lh_trust` tables they mirror.

## What the replay does not prove

- AI quality: precision, recall and F1 were measured in Fabric by `nb_ai_score` and aren't reproducible offline.
- Fabric-specific behaviour such as mirroring latency, Direct Lake framing, capacity throttling, Purview
  scans and app permissions.
- Scale: the replay is pandas on one machine. It is fine at 275k rows and is not a performance claim.

See the [limitations register](limitations.md).
