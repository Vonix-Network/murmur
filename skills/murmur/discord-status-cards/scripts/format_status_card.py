#!/usr/bin/env python3
"""Format control-plane status into Discord-friendly markdown or Venary embed JSON.

Usage:
  format_status_card.py --input status.json --format markdown
  format_status_card.py --input status.txt  --format venary --channel-id 123 --out /tmp/card.json
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

COLORS = {
    "green": "#2ECC71",
    "yellow": "#F1C40F",
    "red": "#E74C3C",
    "blue": "#3498DB",
    "orange": "#E67E22",
    "purple": "#7C3AED",
}

ACCEPTED = {"accepted", "accept", "yes", "true", "pass", "passed", "ok", "healthy"}
NOT_ACCEPTED = {
    "not_accepted",
    "not accepted",
    "rejected",
    "reject",
    "denied",
    "fail",
    "failed",
    "no",
    "false",
}


def _clip(s: str, n: int) -> str:
    s = (s or "").strip()
    if len(s) <= n:
        return s
    if n <= 1:
        return "…"
    return s[: n - 1].rstrip() + "…"


def _norm(s: Optional[str]) -> str:
    return re.sub(r"\s+", " ", (s or "").strip())


def _boolish_accept(val: Any) -> Optional[bool]:
    if val is None:
        return None
    if isinstance(val, bool):
        return val
    t = str(val).strip().lower().replace("-", "_")
    t2 = t.replace("_", " ")
    if t in ACCEPTED or t2 in ACCEPTED:
        return True
    if t in NOT_ACCEPTED or t2 in NOT_ACCEPTED:
        return False
    if "not accepted" in t2:
        return False
    if t2 == "accepted":
        return True
    return None


def parse_plain_text(text: str) -> Dict[str, Any]:
    """Best-effort parse of the GrokBuild / parent-pin chip dump."""
    data: Dict[str, Any] = {"kind": "grokbuild_completion"}
    lines = [ln.rstrip() for ln in text.splitlines()]
    # Title: first non-empty line that isn't a label
    for ln in lines:
        s = ln.strip().lstrip("·:•- ").strip()
        if not s:
            continue
        if s.lower() in {
            "process",
            "branch",
            "candidate pin",
            "worker result",
            "independent sol",
            "acceptance",
        }:
            continue
        if "completion" in s.lower() or "parent pin" in s.lower() or "grokbuild" in s.lower():
            data["title"] = re.sub(r"\s*\(parent pin\)\s*", "", s, flags=re.I).strip()
            if "parent pin" in s.lower():
                data["scope"] = "parent pin"
            break
        data.setdefault("title", s)
        break

    # Label/value pairs — tolerate "Label\n: value" or "Label: value"
    label = None
    buf: List[str] = []

    def flush() -> None:
        nonlocal label, buf
        if not label:
            buf = []
            return
        val = _norm(" ".join(buf))
        val = val.lstrip("·:• ").strip()
        key = label.lower().strip(" :")
        if key == "process":
            m = re.search(r"(proc_[a-f0-9]+)", val, re.I)
            if m:
                data["process_id"] = m.group(1)
            m = re.search(r"exit\s+(-?\d+)", val, re.I)
            if m:
                data["exit_code"] = int(m.group(1))
        elif key == "branch":
            data["branch"] = val.strip("` ")
        elif key == "candidate pin":
            m = re.match(r"([0-9a-f]{7,40})\s*(?:\((.+)\))?\s*$", val, re.I)
            if m:
                data["candidate_pin"] = m.group(1)
                if m.group(2):
                    data["candidate_summary"] = m.group(2).strip()
            else:
                parts = val.split(None, 1)
                data["candidate_pin"] = parts[0]
                if len(parts) > 1:
                    data["candidate_summary"] = parts[1].strip("() ")
        elif key == "worker result":
            # "self-report candidate_complete"
            low = val.lower()
            if "self-report" in low:
                data["worker_result_kind"] = "self-report"
            m = re.search(r"(candidate_complete|complete|failed|error|success)", low)
            if m:
                data["worker_result"] = m.group(1)
            else:
                data["worker_result"] = val
        elif key == "independent sol":
            # "reject (already ran on this same digest)"
            m = re.match(r"([a-z_]+)\s*(?:\((.+)\))?\s*$", val, re.I)
            if m:
                data["sol_verdict"] = m.group(1).lower()
                if m.group(2):
                    data["sol_reason"] = m.group(2).strip()
            else:
                data["sol_verdict"] = val
        elif key == "acceptance":
            data["acceptance"] = val.lower().replace(" ", "_")
        label = None
        buf = []

    label_re = re.compile(
        r"^(Process|Branch|Candidate pin|Worker RESULT|Independent Sol|Acceptance)\s*:?\s*(.*)$",
        re.I,
    )
    for ln in lines:
        raw = ln.strip()
        if not raw:
            continue
        m = label_re.match(raw)
        if m:
            flush()
            label = m.group(1)
            rest = m.group(2).strip()
            buf = [rest] if rest else []
            continue
        # bare label line
        if raw.lower().rstrip(":") in {
            "process",
            "branch",
            "candidate pin",
            "worker result",
            "independent sol",
            "acceptance",
        }:
            flush()
            label = raw.rstrip(":")
            buf = []
            continue
        if label:
            buf.append(raw)
    flush()
    return data


def load_input(path: Path) -> Dict[str, Any]:
    text = path.read_text(encoding="utf-8")
    stripped = text.lstrip()
    if path.suffix.lower() == ".json" or stripped.startswith("{"):
        try:
            obj = json.loads(text)
            if not isinstance(obj, dict):
                raise ValueError("JSON root must be an object")
            return obj
        except json.JSONDecodeError:
            if path.suffix.lower() == ".json":
                raise
    return parse_plain_text(text)


def derive_outcome(data: Dict[str, Any]) -> Tuple[str, str, str, str]:
    """Return (color_key, status_line, why, next)."""
    accepted = _boolish_accept(data.get("acceptance"))
    sol = _norm(str(data.get("sol_verdict") or "")).lower()
    sol_reason = _norm(str(data.get("sol_reason") or ""))
    exit_code = data.get("exit_code")
    worker = _norm(str(data.get("worker_result") or "")).lower()
    worker_kind = _norm(str(data.get("worker_result_kind") or "")).lower()
    authority = bool(data.get("needs_authority") or data.get("authority_needed"))
    kind = _norm(str(data.get("kind") or "grokbuild_completion")).lower()

    why = _norm(str(data.get("human_why") or ""))
    nxt = _norm(str(data.get("human_next") or ""))

    # Hard process failure
    if exit_code not in (None, 0, "0"):
        color = "red"
        status = f"Process failed · exit {exit_code}"
        why = why or "The worker process exited non-zero."
        nxt = nxt or "Inspect logs for this process and re-run only after the root cause is fixed."
        return color, status, why, nxt

    if kind == "deploy_readiness" and accepted is True:
        return (
            "green",
            "Ready / healthy",
            why or "Checks passed for the declared scope.",
            nxt or "Proceed only with pinned effect authority if this changes production.",
        )

    if accepted is True:
        color = "green"
        status = "Accepted"
        why = why or "Acceptance criteria were met for this pin."
        nxt = nxt or "Record the pin; do not treat acceptance as deploy authority unless explicitly granted."
        return color, status, why, nxt

    # Sol reject/skip-same-digest is usually "candidate parked", not catastrophic
    same_digest = bool(re.search(r"same digest|already ran|already reviewed", sol_reason, re.I))
    sol_reject = sol in {"reject", "rejected", "fail", "failed", "no"}

    if authority or str(data.get("acceptance") or "").lower() in {"authority_needed", "needs_authority"}:
        color = "orange"
        status = "Owner authority required"
        why = why or "This action still needs a pinned human decision."
        nxt = nxt or "Owner must explicitly authorize the effect (deploy/publish/billing/destructive)."
        return color, status, why, nxt

    if sol_reject and same_digest:
        color = "yellow"
        status = "Candidate only · not accepted"
        why = why or "Independent Sol already reviewed this same digest (no new check)."
        if worker and "candidate" in worker:
            status = "Candidate ready · not accepted"
        if worker_kind == "self-report":
            status = "Candidate ready · worker self-report only"
        nxt = nxt or (
            "Parent review is still open. Do not treat the worker self-report as truth; "
            "acceptance needs the independent gate path and authority rules."
        )
        return color, status, why, nxt

    if sol_reject:
        color = "red"
        status = "Independent verifier rejected"
        why = why or (sol_reason and f"Sol reject: {sol_reason}") or "Independent Sol rejected this candidate."
        nxt = nxt or "Resolve the Sol findings before asking for acceptance again."
        return color, status, why, nxt

    if accepted is False or (worker and "candidate" in worker):
        color = "yellow"
        status = "Candidate only · not accepted"
        if worker_kind == "self-report":
            status = "Candidate ready · worker self-report only"
        why = why or "Worker produced a candidate; acceptance has not been granted."
        nxt = nxt or "Run / await independent verification, then decide accept or rework."
        return color, status, why, nxt

    # Default info
    color = "blue"
    status = _norm(str(data.get("status") or "In progress"))
    why = why or _norm(str(data.get("summary") or "Status update."))
    nxt = nxt or "No action required unless this card marks a blocker."
    return color, status, why, nxt


def humanize_worker(data: Dict[str, Any]) -> str:
    wr = _norm(str(data.get("worker_result") or ""))
    wk = _norm(str(data.get("worker_result_kind") or ""))
    if not wr and not wk:
        return "—"
    parts = []
    if wk:
        parts.append(wk)
    if wr:
        pretty = wr.replace("_", " ")
        parts.append(pretty)
    return " · ".join(parts)


def build_fields(data: Dict[str, Any], status: str, why: str, nxt: str) -> List[Dict[str, Any]]:
    fields: List[Dict[str, Any]] = [
        {"name": "Status", "value": _clip(status, 1024), "inline": False},
        {"name": "Why", "value": _clip(why, 1024), "inline": False},
        {"name": "Next", "value": _clip(nxt, 1024), "inline": False},
    ]

    branch = _norm(str(data.get("branch") or ""))
    pin = _norm(str(data.get("candidate_pin") or data.get("pin") or ""))
    summary = _norm(str(data.get("candidate_summary") or ""))
    proc = _norm(str(data.get("process_id") or ""))
    exit_code = data.get("exit_code")
    worker = humanize_worker(data)
    sol = _norm(str(data.get("sol_verdict") or ""))
    sol_reason = _norm(str(data.get("sol_reason") or ""))
    acceptance = _norm(str(data.get("acceptance") or "")).replace("_", " ")

    tech_bits = []
    if branch:
        fields.append({"name": "Branch", "value": f"`{_clip(branch, 200)}`", "inline": True})
    if pin:
        pin_val = f"`{pin}`"
        if summary:
            pin_val += f"\n{_clip(summary, 200)}"
        fields.append({"name": "Candidate", "value": pin_val, "inline": True})
    if proc or exit_code is not None:
        p = proc or "—"
        ec = f"exit {exit_code}" if exit_code is not None else ""
        fields.append(
            {
                "name": "Process",
                "value": f"`{_clip(p, 80)}`" + (f" · {ec}" if ec else ""),
                "inline": True,
            }
        )
    if worker and worker != "—":
        tech_bits.append(f"worker: {worker}")
    if sol:
        s = sol
        if sol_reason:
            s += f" ({sol_reason})"
        tech_bits.append(f"sol: {s}")
    if acceptance:
        tech_bits.append(f"acceptance: {acceptance}")

    if tech_bits:
        fields.append(
            {
                "name": "Technical",
                "value": _clip(" · ".join(tech_bits), 1024),
                "inline": False,
            }
        )

    for extra in data.get("extra_fields") or []:
        if not isinstance(extra, dict):
            continue
        name = _clip(str(extra.get("name") or "Note"), 256)
        value = _clip(str(extra.get("value") or "—"), 1024)
        inline = bool(extra.get("inline", False))
        fields.append({"name": name, "value": value, "inline": inline})

    return fields[:25]


def build_title(data: Dict[str, Any], status: str) -> str:
    base = _norm(str(data.get("title") or "Status"))
    scope = _norm(str(data.get("scope") or ""))
    accepted = _boolish_accept(data.get("acceptance"))
    if accepted is True:
        headline = f"{base} — accepted"
    elif accepted is False:
        # Prefer short human outcome
        if "candidate" in status.lower():
            headline = f"{base} — candidate not accepted"
        elif "reject" in status.lower():
            headline = f"{base} — rejected"
        else:
            headline = f"{base} — not accepted"
    else:
        headline = base
    if scope and scope.lower() not in headline.lower():
        # Keep scope subtle in title only if short
        if len(scope) <= 24:
            headline = f"{headline} ({scope})"
    return _clip(headline, 256)


def build_description(data: Dict[str, Any]) -> str:
    desc = _norm(str(data.get("description") or ""))
    if desc:
        return _clip(desc, 4096)
    kind = _norm(str(data.get("kind") or ""))
    if kind == "grokbuild_completion":
        return "Control-plane completion card. Worker result is a **candidate**, not acceptance."
    return ""


def to_embed(data: Dict[str, Any]) -> Dict[str, Any]:
    color_key, status, why, nxt = derive_outcome(data)
    color = data.get("color") or COLORS[color_key]
    if isinstance(color, int):
        color = f"#{color:06X}"
    color = str(color)
    if not color.startswith("#"):
        color = COLORS.get(color.lower(), color)

    fields = build_fields(data, status, why, nxt)
    embed: Dict[str, Any] = {
        "title": build_title(data, status),
        "color": color,
        "fields": fields,
        "footer": _clip(str(data.get("footer") or "Vonix • Control plane"), 2048),
    }
    desc = build_description(data)
    if desc:
        embed["description"] = desc
    return embed


def to_markdown(data: Dict[str, Any]) -> str:
    color_key, status, why, nxt = derive_outcome(data)
    title = build_title(data, status)
    icon = {
        "green": "✅",
        "yellow": "🟡",
        "red": "🛑",
        "blue": "ℹ️",
        "orange": "🟠",
        "purple": "🟣",
    }.get(color_key, "•")

    lines = [
        f"**{icon} {title}**",
        f"**Status:** {status}",
        f"**Why:** {why}",
        f"**Next:** {nxt}",
    ]
    branch = _norm(str(data.get("branch") or ""))
    pin = _norm(str(data.get("candidate_pin") or data.get("pin") or ""))
    summary = _norm(str(data.get("candidate_summary") or ""))
    proc = _norm(str(data.get("process_id") or ""))
    if branch or pin or proc:
        lines.append("")
        if branch:
            lines.append(f"Branch: `{branch}`")
        if pin:
            bit = f"Candidate: `{pin}`"
            if summary:
                bit += f" — {summary}"
            lines.append(bit)
        if proc:
            ec = data.get("exit_code")
            lines.append(f"Process: `{proc}`" + (f" · exit {ec}" if ec is not None else ""))
    tech = humanize_worker(data)
    sol = _norm(str(data.get("sol_verdict") or ""))
    sol_reason = _norm(str(data.get("sol_reason") or ""))
    acc = _norm(str(data.get("acceptance") or "")).replace("_", " ")
    crumbs = []
    if tech and tech != "—":
        crumbs.append(tech)
    if sol:
        crumbs.append(sol + (f" ({sol_reason})" if sol_reason else ""))
    if acc:
        crumbs.append(f"acceptance: {acc}")
    if crumbs:
        lines.append(f"_Technical: {' · '.join(crumbs)}_")
    return "\n".join(lines)


def validate_embed(embed: Dict[str, Any]) -> None:
    total = len(embed.get("title") or "") + len(embed.get("description") or "") + len(
        (embed.get("footer") or "") if isinstance(embed.get("footer"), str) else ""
    )
    fields = embed.get("fields") or []
    if len(fields) > 25:
        raise SystemExit("embed has more than 25 fields")
    for f in fields:
        total += len(f.get("name") or "") + len(f.get("value") or "")
        if len(f.get("name") or "") > 256 or len(f.get("value") or "") > 1024:
            raise SystemExit(f"field over limit: {f.get('name')}")
    if total > 6000:
        raise SystemExit(f"embed text total {total} exceeds 6000")


def main(argv: Optional[List[str]] = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--input", "-i", required=True, help="JSON status object or plain-text dump")
    ap.add_argument(
        "--format",
        "-f",
        choices=["markdown", "venary", "embed"],
        default="markdown",
        help="markdown (chat), venary (channel send body), embed (embed object only)",
    )
    ap.add_argument("--channel-id", help="Required for --format venary")
    ap.add_argument("--content", default="", help="Optional plain content alongside embed")
    ap.add_argument("--out", "-o", help="Write output to file (default: stdout)")
    args = ap.parse_args(argv)

    data = load_input(Path(args.input))
    embed = to_embed(data)
    validate_embed(embed)

    if args.format == "markdown":
        out = to_markdown(data) + "\n"
    elif args.format == "embed":
        out = json.dumps(embed, indent=2, ensure_ascii=False) + "\n"
    else:
        if not args.channel_id and not data.get("channel_id"):
            raise SystemExit("--channel-id is required for --format venary")
        body = {
            "channel_id": str(args.channel_id or data.get("channel_id")),
            "embed": embed,
        }
        content = args.content or data.get("content")
        if content:
            body["content"] = str(content)[:2000]
        out = json.dumps(body, indent=2, ensure_ascii=False) + "\n"

    if args.out:
        Path(args.out).write_text(out, encoding="utf-8")
    else:
        sys.stdout.write(out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
