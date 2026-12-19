# Judging criteria → evidence

Where each criterion of the hackathon rubric is met, so a reviewer can check it in minutes.

| Criterion (points) | Judges ask | Evidence in this repository |
|---|---|---|
| **Business value (25)** | A meaningful customer problem, clear impact? | [Executive summary](executive-summary.md): $2.58M reconciled to the cent (the legacy report showed $1.90M); $210.7k shadow IT, $25.3k zombie spend and 4 double-licensed VMs found; 91.9 % of spend owned. [KPI catalogue](data/kpi-catalogue.md): 48 described measures. Cost: one F2 |
| **Technical excellence (20)** | Sound, enterprise-ready design? | [Architecture](architecture.md), [14 ADRs](adr/README.md), [control matrix](control-matrix.md) (16 controls, each with a test), [security](security-and-privacy.md), Key Vault, read-only users, delegated access, Purview |
| **Solution quality (25)** | Does it work; could it serve a customer? | [Offline replay](offline-replay.md): 86/86 checks, certificate ISSUED, 9/9 planted failures caught; 44 tests and CI on every push; [runbook](runbook.md); [extending guide](extending.md); [limitations](limitations.md) stated plainly |
| **Innovation (15)** | A fresh approach, distinctive use of Fabric? | Row-hash Trust Ledger (proves *which* rows, not only how many); gated AI Functions that can't change row counts; materialized lake views as failing contracts; a Fabric App trust console; a data agent plus Foundry agent that answer "did anything get lost?"; a sealed run certificate |
| **Presentation & demo (15)** | A clear story in 5–10 minutes? | [Demo script](demo-script.md), slide deck, logo and diagrams in [`docs/diagrams`](diagrams) |
