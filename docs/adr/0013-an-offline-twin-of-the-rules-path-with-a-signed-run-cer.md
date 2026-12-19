# ADR-0013: An offline twin of the rules path, with a signed run certificate

**Status:** Accepted

## Context

After the hackathon the Fabric capacity is gone, so nobody can re-run the pipeline or re-check its claims. Notebooks also can't be unit-tested in CI.

## Decision

`src/ldk` re-implements the deterministic path (Bronze → Silver → Gold → reconciliation) in pandas from the same rules, without touching the notebooks. `ldk replay` issues a certificate (inputs' SHA-256, 86 checks, self-test, own SHA-256 seal) that is ISSUED only if every check passes. CI regenerates the data and runs it on every push.

## Consequences

Anyone can reproduce the proof in about 30 s, and every check has been shown to fail when it should. It is a twin, not the system: AI steps don't run offline, and the S2T drift gate keeps the twin and the notebooks from diverging silently.

**See also:** `docs/offline-replay.md`
