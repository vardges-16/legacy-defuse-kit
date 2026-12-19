# Executive summary

**Legacy Defuse Kit** moves Zontique Corp's cloud and IT spend data out of five legacy systems into Microsoft
Fabric. It cleans the data with rules and gated AI, and it proves with a Trust Ledger that not a single row
or cent was lost on the way.

## The problem

Zontique tracks spend in five systems that were never designed to work together:
- FOCUS billing exports in Snowflake
- a CMDB
- a budget plan
- an Azure SQL license inventory
- daily backup report files

Hand-built mappings join them, and the legacy cost report shows **$1.90M of $2.58M** actual spend. The rest has
no owner the report can find. Finance no longer trusts the numbers, and nobody can answer *"what does this
application actually cost?"*

## What the solution found

All figures come from the cleaned Gold layer. Each one was checked against an independent answer key the
pipeline never reads (see [the certificate](../evidence/replay/certificate.json)).

| Finding | Value |
|---|---|
| Total cloud spend, Jan 2024 – Oct 2026 (FOCUS EffectiveCost) | **$2,581,544.80**, exact to the cent |
| Spend attributed to an owning application through the CMDB | **91.9 %** (target 95 %) |
| Spend in 7 cloud scopes the CMDB doesn't know (shadow IT) | **$210,665.85** (8.2 %) |
| Spend that continued after the CMDB marked 4 resource groups *Deleted* (zombie spend) | **$25,341.24** |
| VMs paying for Windows twice (BYOL licence **and** pay-as-you-go charges) | **4** |
| Backup storage still billed for deleted VMs (orphaned backups) | **$367.20** on 3 VMs |
| Planted data defect types handled (1,886 answer-key rows) | **50 / 50**, see the [DQ catalogue](data/dq-rules.md) |
| Rows lost between source and Gold | **0**: every row is in Silver, quarantined with a reason, or merged into a named survivor |

## Why the numbers can be trusted

- **Trust Ledger.** For each of the 9 entities, rows and amounts are reconciled source = Bronze = Silver +
  quarantined + merged = Gold (35 checks). Every Bronze row carries a SHA-256 `_row_hash`, so a missing row is named
  rather than just counted.
- **Accuracy, not only completeness.** 17 further checks compare the results with the answer keys, and 34 more
  enforce the [data contracts](../contracts).
- **Every check can fail.** A self-test plants 9 kinds of defect and shows that each one is caught.
- **Anyone can re-run the proof.** `make data replay` rebuilds everything offline in about 30 s and issues a
  sealed run certificate. CI does the same on every push.
- **AI is gated.** Rules run first. AI Functions only label the leftovers, from a closed list, behind a
  similarity gate and human review. Measured F1 against the answer key: 100 % (target 95 %).
- **Governed.** Purview catalogs and traces every item. Personal data is hashed before Silver, secrets are in
  Key Vault, and the app and agents act as the signed-in user.

## Cost to run

The whole solution ran on one **F2** Fabric capacity. At launch pricing in US West 2 that was $0.36 an hour, or
**$262.80 a month** pay-as-you-go, before OneLake storage at about $0.023 per GB-month. Prices vary by region,
and a 1- or 3-year reservation saves about 41 %. The capacity can be paused outside the daily run.

## Value model (assumptions, to be replaced with the customer's own figures)

| Lever | Basis in this data | Annualised, illustrative |
|---|---|---|
| Shadow-IT spend brought under ownership | $210.7k over 34 months | about $74k/yr now visible to an owner, who can cut it or charge it back |
| Zombie spend stopped | $25.3k after deletion | about $9k/yr |
| Double licensing removed | 4 VMs paying BYOL and PAYG | depends on VM size; flagged per VM |
| Analyst time on reconciliation | assumption: 2 days a month of manual work replaced by the daily run | about 24 days/yr |

Even before any savings, the capacity costs a fraction of the spend it makes visible.

## Where to go next

- [Architecture as built](architecture.md)
- [Offline replay and certificate](offline-replay.md)
- [Control matrix](control-matrix.md)
- [Limitations](limitations.md)
- [5-minute demo script](demo-script.md)
