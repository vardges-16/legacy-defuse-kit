"""Command line: ``ldk replay | verify | selftest | profile | s2t``."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def _replay(a):
    from .replay import run, write_evidence
    from .selftest import selftest

    r = run(a.data, a.answer_keys)
    extra = None
    if not a.skip_selftest:
        st = selftest(r)
        extra = {"self_test": st}
    path = write_evidence(r, a.out, extra)
    from .reconcile import as_frame

    df = as_frame(r.checks)
    for _, c in df.iterrows():
        print(f"{c['status']:8} {c['entity']:22} {c['check']}")
    print(f"\n{(df.status == 'PASS').sum()}/{len(df)} checks PASS -> {r.verdict}  ({r.seconds}s)")
    if extra:
        caught = sum(1 for t in extra["self_test"] if t["caught"])
        print(f"self-test: {caught}/{len(extra['self_test'])} planted defects caught")
    print(f"certificate: {path}")
    return 0 if r.verdict == "ISSUED" else 1


def _verify(a):
    from .certificate import verify

    ok, stated, actual = verify(a.file)
    print(("OK      " if ok else "TAMPERED"), stated if ok else f"stated {stated} != actual {actual}")
    return 0 if ok else 1


def _profile(a):
    from .profiling import run_profile

    run_profile(a.data, a.out)
    return 0


def _s2t(a):
    from .s2t import check_against_code, render

    problems = check_against_code(a.mapping, ROOT)
    for p in problems:
        print("DRIFT", p)
    if a.render:
        from .s2t import render_dq

        render(a.mapping, a.render)
        render_dq(a.mapping, Path(a.render).with_name("dq-rules.md"), ROOT, ROOT / "evidence/replay/evidence")
    return 1 if problems else 0


def _catalog(a):
    from .catalog import run

    stale = run(ROOT, Path(a.out), check=a.check)
    for f in stale:
        print("STALE", f, "- run `make catalog`")
    return 1 if stale else 0


def main(argv=None) -> int:
    p = argparse.ArgumentParser(prog="ldk", description=__doc__)
    sub = p.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("replay", help="rebuild Bronze, Silver and Gold offline, reconcile, issue a certificate")
    r.add_argument("--data", default=str(ROOT / "data/generated"))
    r.add_argument("--answer-keys", default=str(ROOT / "answer-keys"))
    r.add_argument("--out", default=str(ROOT / "evidence/latest"))
    r.add_argument("--skip-selftest", action="store_true")
    r.set_defaults(fn=_replay)
    v = sub.add_parser("verify", help="recompute a certificate's fingerprint")
    v.add_argument("file")
    v.set_defaults(fn=_verify)
    pr = sub.add_parser("profile", help="profile the five legacy systems")
    pr.add_argument("--data", default=str(ROOT / "data/generated"))
    pr.add_argument("--out", default=str(ROOT / "docs/data/profiling"))
    pr.set_defaults(fn=_profile)
    s = sub.add_parser("s2t", help="check the source-to-target mapping against the notebooks")
    s.add_argument("--mapping", default=str(ROOT / "mapping/source_to_target.yaml"))
    s.add_argument("--render", default=None, help="write the mapping as Markdown to this file")
    s.set_defaults(fn=_s2t)
    c = sub.add_parser("catalog", help="KPI catalogue and Gold data dictionary from the semantic model")
    c.add_argument("--out", default=str(ROOT / "docs/data"))
    c.add_argument("--check", action="store_true", help="fail if the committed files are out of date")
    c.set_defaults(fn=_catalog)
    a = p.parse_args(argv)
    return a.fn(a)


if __name__ == "__main__":
    sys.exit(main())
