# Demo script (5 minutes)

The live Fabric workspace is gone, so the demo uses the slide deck (story and architecture) and VS Code
(the repository, and the proof re-run live). Timings are cumulative.

| Time | Screen | Say | Show |
|---|---|---|---|
| 0:00 | Slide **intro** | "Five legacy systems, one question finance can't answer: what does this application actually cost?" | Logo, team, title |
| 0:20 | Slide **before** | "The legacy report shows $1.90M. The real spend is $2.58M. A quarter of the money has no owner the report can find, and nobody trusts the numbers." | Legacy report figures |
| 0:50 | Slide **flow** | "Mirroring and a shortcut bring the sources in unchanged. Silver cleans them with rules first, AI second. Gold is a star schema for one Direct Lake model." | Architecture: sources → Bronze → Silver → Gold → report, app, agents |
| 1:30 | Slide **ledger** | "Every Bronze row gets a fingerprint. It ends in exactly one place: Silver, quarantine with a reason, or merged into a named survivor. Then we reconcile rows and dollars at every layer." | rows in = out + quarantined + merged; 35/35 |
| 2:10 | Slide **ai** | "AI only sees what rules couldn't resolve, picks from a closed list, has to pass a similarity gate, and a human reviews the rest. It can't add or drop a row. F1 against the answer key: 100 %." | Gated AI flow |
| 2:40 | **VS Code**: terminal | "The capacity is gone, so here is the proof re-run on my laptop." | `make data replay`: checks scroll, **86/86 PASS → ISSUED**, self-test 9/9 |
| 3:20 | VS Code: `evidence/replay/certificate.json` | "Input hashes, every check, sealed. Change one character…" | Edit `"verdict"`, run `ldk verify` → **TAMPERED**, then undo |
| 3:45 | VS Code: `docs/data/dq-rules.md`, `source-to-target.md` | "Each of the 50 planted defect types has a rule, and the mapping fails CI if it drifts from the notebooks." | Scroll the catalogue |
| 4:10 | Slide **after** | "$2,581,544.80, matching to the cent. 92 % owned. $210k of shadow IT, $25k of zombie spend and 4 double-licensed VMs found." | Findings |
| 4:40 | Slide **outro** | "Trust me becomes here's the proof. Counter-data-loss wins." | Logo |

## Before recording

- Run `make data` beforehand (30 s) so the live `make replay` takes about 30 s on camera.
- Close the terminal history; use a large font (VS Code zoom 150 %).
- Have `certificate.json` already open in a tab, and undo the tamper edit after the take.
