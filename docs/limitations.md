# Limitations register

What this solution does not do (yet), stated plainly. Each item has an impact and a way forward.

| ID | Limitation | Impact | Mitigation / next step |
|---|---|---|---|
| L-01 | The Fabric capacity and the Snowflake trial ended after the hackathon | The live pipeline, report, app and agents can't be demonstrated; screenshots aren't kept | The [offline replay](offline-replay.md) reproduces the deterministic path and its proof; the Fabric items are in `fabric/` (Git integration) and can be redeployed with the steps in the README |
| L-02 | Data is synthetic (seed 42) with planted defects | Real estates have defects nobody planted | Profiling first (`nb_profile_legacy`, `ldk profile`), then rules; the answer-key checks only apply to the generated data |
| L-03 | AI steps aren't reproducible offline | AI precision, recall and F1 (100 % in Fabric) can't be re-measured without Fabric | Logged decisions stay in `meta_ai_decisions`; the replay leaves AI values `UNRESOLVED` and states this |
| L-04 | Attributed spend is 91.9 % against a 95 % target | 8.1 % of spend (7 shadow-IT scopes) has no owner | These scopes aren't in the CMDB; the fix is an owner decision, not a data rule. The report lists them per scope |
| L-05 | Gold is rebuilt in full on each run (`usp_build_gold`) | Fine for 275k cost lines; slow for enterprise volumes | Incremental loads keyed on `_row_hash`, or partition by billing period |
| L-06 | One capacity (F2) runs everything | Heavy use (pipeline + Purview scan + agent tests together) throttled the capacity once | Schedule scans away from the run; separate capacities for dev/prod at scale |
| L-07 | Fabric Apps and materialized lake views were preview features | APIs and behaviour may change | Both are optional: the report carries the trust banner, and the ODCS contracts are also enforced by the replay |
| L-08 | No IaC for Azure resources (Key Vault, storage, Snowflake) | Environment set-up is manual (README steps) | Bicep/Terraform for Azure and Snowflake; Fabric items already deploy via Git integration |
| L-09 | Single environment, no deployment pipeline between dev/test/prod | Changes go straight to the one workspace | Fabric deployment pipelines or fabric-cicd with the same Git folders |
| L-10 | Reconciliation tolerance is $0.01 per entity total | A compensating error under one cent would pass | Row-hash checks catch replaced rows regardless of amounts |
| L-11 | The license position in Gold depends on AI product matching | Offline, the 51 discovery-name installations stay unresolved, so the replay's core totals per product are incomplete | Shown only from the Fabric run; not used in the replay's accuracy checks |
| L-12 | The answer keys estimate data that was never delivered (missing day, deleted budget months) | Two accuracy checks compare only what can be known | Documented in each check's note and in [offline replay](offline-replay.md) |
