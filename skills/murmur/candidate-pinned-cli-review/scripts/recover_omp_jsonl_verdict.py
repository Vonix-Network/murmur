#!/usr/bin/env python3
"""Recover an exact final verdict from an OMP --mode json JSONL transcript.

The transcript is an event stream. This script deliberately ignores internal
thinking and tool events, inspects only final message text, and requires every
matching final object to agree before writing the selected text unchanged.
"""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
from typing import Any


ALLOWED = {"ACCEPT", "REJECT", "BLOCKED"}
DEFAULT_KEYS = {
    "verdict",
    "candidate_commit",
    "candidate_tree",
    "base_commit",
    "checks",
    "findings",
    "unavailable_evidence",
    "files_edited_by_reviewer",
    "effects",
    "summary",
}
FINAL_EVENTS = {"message_end", "turn_end"}


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--transcript", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--candidate-commit", required=True)
    parser.add_argument("--candidate-tree", required=True)
    parser.add_argument("--base-commit", required=True)
    parser.add_argument("--verdict", choices=sorted(ALLOWED))
    parser.add_argument(
        "--required-key",
        action="append",
        dest="required_keys",
        default=[],
        help="Additional verdict key; may be repeated.",
    )
    return parser.parse_args()


def text_parts(event: dict[str, Any]) -> list[str]:
    if event.get("type") not in FINAL_EVENTS:
        return []
    message = event.get("message")
    if not isinstance(message, dict):
        return []
    content = message.get("content")
    if not isinstance(content, list):
        return []
    return [
        part["text"]
        for part in content
        if isinstance(part, dict) and isinstance(part.get("text"), str)
    ]


def canonical(value: dict[str, Any]) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def main() -> int:
    args = parse_args()
    required = DEFAULT_KEYS | set(args.required_keys)
    matches: list[tuple[int, str, dict[str, Any]]] = []
    event_counts: dict[str, int] = {}
    agent_end = 0

    with args.transcript.open(encoding="utf-8", errors="replace") as source:
        for line_number, line in enumerate(source, 1):
            try:
                event = json.loads(line)
            except json.JSONDecodeError:
                continue
            if not isinstance(event, dict):
                continue
            event_type = event.get("type")
            if isinstance(event_type, str):
                event_counts[event_type] = event_counts.get(event_type, 0) + 1
            if event_type == "agent_end":
                agent_end += 1
            for text in text_parts(event):
                try:
                    value = json.loads(text)
                except json.JSONDecodeError:
                    continue
                if not isinstance(value, dict) or not required.issubset(value):
                    continue
                if value.get("verdict") not in ALLOWED:
                    continue
                if args.verdict and value["verdict"] != args.verdict:
                    continue
                if value.get("candidate_commit") != args.candidate_commit:
                    continue
                if value.get("candidate_tree") != args.candidate_tree:
                    continue
                if value.get("base_commit") != args.base_commit:
                    continue
                if value.get("files_edited_by_reviewer") != "NONE":
                    raise SystemExit(
                        "reviewer mutation claim is not NONE for matching verdict"
                    )
                matches.append((line_number, text, value))

    if not matches:
        raise SystemExit("no complete exact-identity OMP verdict found")
    identities = {canonical(value) for _, _, value in matches}
    if len(identities) != 1:
        raise SystemExit("conflicting exact-identity final verdicts")

    _, selected_text, selected = matches[-1]
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(selected_text.rstrip() + "\n", encoding="utf-8")
    read_back = json.loads(args.output.read_text(encoding="utf-8"))
    if read_back != selected:
        raise SystemExit("recovered verdict read-back mismatch")

    transcript_hash = hashlib.sha256(args.transcript.read_bytes()).hexdigest()
    output_hash = hashlib.sha256(args.output.read_bytes()).hexdigest()
    print(f"verdict={selected['verdict']}")
    print(f"matches={len(matches)}")
    print(f"agent_end={agent_end}")
    print(f"event_types={json.dumps(event_counts, sort_keys=True)}")
    print(f"transcript_sha256={transcript_hash}")
    print(f"recovered_sha256={output_hash}")
    print(f"recovered={args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
