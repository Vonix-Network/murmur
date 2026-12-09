#!/usr/bin/env python3
"""Recover the final exact-identity JSON verdict from a Codex transcript."""

from __future__ import annotations

import argparse
import json
from pathlib import Path


REQUIRED_KEYS = {
    "verdict",
    "candidate_id",
    "candidate_commit",
    "artifact_sha256",
    "checks",
    "findings",
    "unavailable_evidence",
}
ALLOWED_VERDICTS = {"ACCEPT", "REJECT", "BLOCKED"}


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--transcript", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--candidate-id", required=True)
    parser.add_argument("--candidate-commit")
    parser.add_argument("--artifact-sha256")
    parser.add_argument("--verdict", choices=sorted(ALLOWED_VERDICTS), default="ACCEPT")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    text = args.transcript.read_text(encoding="utf-8", errors="replace")
    decoder = json.JSONDecoder()
    matches: list[tuple[int, int, dict]] = []

    for start, char in enumerate(text):
        if char != "{":
            continue
        try:
            obj, consumed = decoder.raw_decode(text, start)
        except json.JSONDecodeError:
            continue
        if not isinstance(obj, dict) or not REQUIRED_KEYS.issubset(obj):
            continue
        if obj.get("verdict") not in ALLOWED_VERDICTS:
            continue
        if obj.get("verdict") != args.verdict:
            continue
        if obj.get("candidate_id") != args.candidate_id:
            continue
        if args.candidate_commit and obj.get("candidate_commit") != args.candidate_commit:
            continue
        if args.artifact_sha256 and obj.get("artifact_sha256") != args.artifact_sha256:
            continue
        matches.append((start, start + consumed, obj))

    if not matches:
        raise SystemExit("no complete exact-identity verdict object found")

    start, end, verdict = matches[-1]
    raw = text[start:end]
    recovered = json.loads(raw)
    if recovered != verdict:
        raise SystemExit("verdict read-back mismatch")

    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(raw.rstrip() + "\n", encoding="utf-8")
    json.loads(args.output.read_text(encoding="utf-8"))

    print(f"recovered={args.output}")
    print(f"verdict={verdict['verdict']}")
    print(f"candidate_id={verdict['candidate_id']}")
    print(f"candidate_commit={verdict['candidate_commit']}")
    print(f"matches={len(matches)}")
    print(f"source_span={start}:{end}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
