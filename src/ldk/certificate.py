"""Run certificate: one JSON file that states what a run proved, and a SHA-256 fingerprint of it.

The fingerprint is taken over the canonical JSON (sorted keys, no whitespace) without the ``fingerprint``
field. Anyone can recompute it (``ldk verify <file>``); changing any input hash, count, check or verdict
changes the fingerprint.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path


def canonical(doc: dict) -> bytes:
    body = {k: v for k, v in doc.items() if k != "fingerprint"}
    return json.dumps(body, sort_keys=True, separators=(",", ":"), default=str).encode("utf-8")


def seal(doc: dict) -> dict:
    doc = dict(doc)
    doc["fingerprint"] = {"algorithm": "sha256", "value": hashlib.sha256(canonical(doc)).hexdigest()}
    return doc


def verify(path: str | Path) -> tuple[bool, str, str]:
    doc = json.loads(Path(path).read_text(encoding="utf-8"))
    stated = doc.get("fingerprint", {}).get("value", "")
    actual = hashlib.sha256(canonical(doc)).hexdigest()
    return stated == actual, stated, actual


def inputs_digest(inputs: dict[str, str]) -> str:
    return hashlib.sha256("\n".join(f"{k}={v}" for k, v in sorted(inputs.items())).encode()).hexdigest()
