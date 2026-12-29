# Documentation

Start with the page for your role.

| If you are… | Read |
|---|---|
| A decision maker | [Executive summary](executive-summary.md) · [Judging criteria → evidence](rubric-mapping.md) |
| An architect | [Architecture as built](architecture.md) · [ADRs](adr/README.md) · [Control matrix](control-matrix.md) · [Limitations](limitations.md) |
| A data engineer | [Source-to-target](data/source-to-target.md) · [DQ rules](data/dq-rules.md) · [Profiling](data/profiling/README.md) · [Lineage](data/lineage.md) · [Data contracts](../contracts) · [Extending](extending.md) |
| An analyst | [KPI catalogue](data/kpi-catalogue.md) · [Gold data dictionary](data/gold-data-dictionary.md) |
| An operator | [Runbook](runbook.md) · [Trust Ledger contract](trust-ledger-contract.md) |
| An auditor or reviewer | [Offline replay and certificate](offline-replay.md) · [Security and privacy](security-and-privacy.md) · [Responsible AI](responsible-ai.md) · [Data-use terms](data-use-terms.md) |
| Presenting | [Demo script](demo-script.md) · [Diagrams](diagrams) |

## Generated vs written by hand

| Generated (`make docs`, checked in CI) | Source |
|---|---|
| `data/source-to-target.md`, `data/dq-rules.md` | `mapping/source_to_target.yaml`, answer keys, replay evidence |
| `data/kpi-catalogue.md`, `data/gold-data-dictionary.md` | `sm_finops` TMDL |
| `data/profiling/*` | generated legacy data (`make profile`) |
| `diagrams/01–04_*.png` | `diagrams/src/build.py` (numbers from an offline replay) |

Everything else is written by hand. The plan as submitted ([blueprint](blueprint.md), [SAD](sad.md)) is kept
unchanged for history; [architecture.md](architecture.md) lists what changed between plan and build.

Other references: [Foundry agent setup](foundry-ledger-explainer.md) · [Data generation spec](data-generation/README.md).
