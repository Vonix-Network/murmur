#!/usr/bin/env python3
"""One-shot, read-only LuckPerms/VSU fleet audit.

The command set is intentionally fixed.  This tool never accepts arbitrary
console commands and never applies permissions.  It combines identity,
resource, artifact, LuckPerms group-file, and (when freshly running) bounded
console evidence into one JSON or human-readable result.
"""
from __future__ import annotations

import argparse
import concurrent.futures
import hashlib
import json
import math
import os
import re
import sys
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Iterable

import pterolib

TOOL_VERSION = "1.0"
EXCLUDED_SERVER_IDS = set(getattr(pterolib, "EXCLUDED_SERVER_IDS", set()))
EXIT_OK = 0
EXIT_DRIFT = 1
EXIT_USAGE = 2
EXIT_SELECTION = 3
EXIT_INCOMPLETE = 4
EXIT_SAFETY = 5
EXIT_INTERNAL = 70

# This is the current safe policy.  Purchased ranks may receive utility later;
# no purchased rank name is invented here.
DEFAULT_POLICY: dict[str, Any] = {
    "version": 1,
    "groups": ["default", "admin", "owner"],
    "default_ordinary": [
        "vsu.command.home",
        "vsu.command.sethome",
        "vsu.command.tpa",
        "vsu.command.back",
        "vsu.command.warp",
        "vsu.command.kit",
        "vsu.command.spawn",
        "vsu.command.nick",
        "vsu.command.message",
        "vsu.command.link",
    ],
    "default_forbidden_prefixes": [
        "vsu.admin.",
        "vsu.mod.",
        "vsu.bypass.",
    ],
    "default_forbidden_exact": ["vsu.command.utility"],
    "future_purchased_rank": {
        "node": "vsu.command.utility",
        "mode": "rank-grant-later",
        "rank": None,
    },
}

CONSOLE_QUERIES = [
    {"id": "listgroups", "command": "lp listgroups", "required_all": ["[lp]"], "required_any": ["showing group entries", "groups:"]},
    {"id": "default-info", "command": "lp group default info", "required_all": ["[lp]", "default"], "required_any": ["meta", "parent", "permission", "group"]},
    {"id": "default-permissions", "command": "lp group default permission info", "required_all": ["[lp]", "default"], "required_any": ["permission", "no permissions", "none"]},
    {"id": "admin-info", "command": "lp group admin info", "required_all": ["[lp]", "admin"], "required_any": ["meta", "parent", "permission", "group", "could not be found"]},
    {"id": "admin-permissions", "command": "lp group admin permission info", "required_all": ["[lp]", "admin"], "required_any": ["permission", "no permissions", "none", "could not be found"]},
    {"id": "owner-info", "command": "lp group owner info", "required_all": ["[lp]", "owner"], "required_any": ["meta", "parent", "permission", "group", "could not be found"]},
    {"id": "owner-permissions", "command": "lp group owner permission info", "required_all": ["[lp]", "owner"], "required_any": ["permission", "no permissions", "none", "could not be found"]},
]
GROUPS = ("default", "admin", "owner")
GROUP_DIRS = (
    "/plugins/LuckPerms/yaml-storage/groups",
    "/luckperms/yaml-storage/groups",
    "/config/luckperms/groups",
    "/config/luckperms/yaml-storage/groups",
)
TOP_DIRS = ("/mods", "/config", "/plugins", "/luckperms")
_SECRET_PATTERNS = (
    re.compile(r"(?i)(authorization\s*:\s*bearer\s+)[^\s,]+"),
    re.compile(r"(?i)(bearer\s+)[^\s,]+"),
    re.compile(r"(?i)([?&](?:token|key|signature|sig|password|secret)=)[^&\s]+"),
    re.compile(r"(?i)(jdbc:[^\s\"']*://[^:\s/@]+:)[^@\s/]+@"),
    re.compile(r"(?i)((?:[\"']?(?:api[_-]?key|access[_-]?token|token|password|secret|jdbc_password)[\"']?\s*[:=]\s*[\"']?))[^\"'\]},\s]+"),
    re.compile(r"(?i)((?:api[_-]?key|access[_-]?token|token|password|secret|jdbc_password)\s*[:=]\s*)[^\s,]+"),
)


@dataclass(frozen=True)
class ServerRef:
    panel: Any
    panel_name: str
    server_id: str
    name: str

    @property
    def selector(self) -> str:
        return f"{self.panel_name}:{self.server_id}"


def redact(value: Any) -> Any:
    if isinstance(value, BaseException):
        value = str(value)
    if isinstance(value, str):
        out = value
        for pattern in _SECRET_PATTERNS:
            out = pattern.sub(lambda m: m.group(1) + "[REDACTED]", out)
        return out[:12000]
    if isinstance(value, dict):
        result = {}
        for key, item in value.items():
            original_key = str(key)
            safe_key = str(redact(original_key))
            if re.search(r"(?i)(api.?key|token|secret|password|credential|signed.?url)", original_key):
                result[safe_key] = "[REDACTED]"
            else:
                result[safe_key] = redact(item)
        return result
    if isinstance(value, list):
        return [redact(item) for item in value[:200]]
    return value


def error_text(value: Any) -> str:
    if isinstance(value, dict) and "_error" in value:
        return str(redact(value["_error"]))[:300]
    return str(redact(value))[:300]


def sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8", "replace")).hexdigest()


def paginated_get(panel: Any, path: str, params: dict[str, Any] | None = None,
                  max_pages: int = 100, allow_unpaginated: bool = False) -> tuple[list[dict[str, Any]], str | None]:
    items: list[dict[str, Any]] = []
    base = dict(params or {})
    for page in range(1, max_pages + 1):
        query = dict(base)
        query["page"] = page
        try:
            response = pterolib.api_get(panel, path, params=query)
        except Exception as exc:
            return items, redact(exc)
        if not isinstance(response, dict) or "_error" in response:
            return items, error_text(response)
        data = response.get("data") or []
        if not isinstance(data, list):
            return items, "malformed data list"
        items.extend(x for x in data if isinstance(x, dict))
        meta = response.get("meta")
        if meta is None:
            if allow_unpaginated and page == 1:
                break
            return items, "pagination metadata unavailable"
        if not isinstance(meta, dict):
            return items, "malformed pagination metadata"
        pagination = meta.get("pagination")
        if not isinstance(pagination, dict):
            return items, "pagination metadata unavailable"
        total = pagination.get("total_pages")
        if total is None:
            return items, "pagination total_pages unavailable"
        try:
            total_pages = int(total)
        except (TypeError, ValueError):
            return items, "malformed pagination total_pages"
        if total_pages < 1:
            return items, "contradictory pagination total_pages"
        if page > total_pages:
            return items, "contradictory pagination page"
        if page >= total_pages:
            break
    else:
        return items, "pagination limit exceeded"
    return items, None


def discover_servers() -> tuple[list[ServerRef], list[str]]:
    servers: list[ServerRef] = []
    errors: list[str] = []
    try:
        panels = pterolib.discover_panels()
    except Exception as exc:
        return [], [f"panel discovery failed: {redact(exc)}"]
    if not panels:
        return [], ["no configured Pterodactyl panel"]
    for panel in panels:
        rows, error = paginated_get(panel, "")
        if error:
            errors.append(f"{panel.name}: server listing: {error}")
            continue
        for row in rows:
            attrs = row.get("attributes")
            if not isinstance(attrs, dict):
                errors.append(f"{panel.name}: malformed server attributes")
                continue
            sid = str(attrs.get("identifier") or "")
            if not sid or sid in EXCLUDED_SERVER_IDS:
                continue
            servers.append(ServerRef(panel, panel.name, sid, str(attrs.get("name") or "")))
    return servers, errors


def parse_selector(selector: str) -> tuple[str | None, str]:
    if ":" in selector:
        panel, sid = selector.split(":", 1)
        return panel, sid
    return None, selector


def resolve_selector(selector: str, servers: Iterable[ServerRef]) -> ServerRef:
    panel_name, sid = parse_selector(selector)
    matches = [s for s in servers if s.server_id == sid and (panel_name is None or s.panel_name == panel_name)]
    if sid in EXCLUDED_SERVER_IDS:
        raise ValueError(f"excluded server requested: {selector}")
    if not matches:
        raise LookupError(f"server not found: {selector}")
    if len(matches) > 1:
        raise LookupError("ambiguous server selector; qualify it as panel:id: " + ", ".join(x.selector for x in matches))
    return matches[0]


def resources(ref: ServerRef) -> dict[str, Any]:
    response = pterolib.api_get(ref.panel, f"servers/{ref.server_id}/resources")
    if not isinstance(response, dict) or "_error" in response:
        return {"status": "unavailable", "error": error_text(response)}
    attrs = response.get("attributes")
    if not isinstance(attrs, dict):
        return {"status": "unavailable", "error": "malformed resource attributes"}
    raw = attrs.get("resources")
    if not isinstance(raw, dict):
        return {"status": "unavailable", "error": "malformed resource payload"}
    return {
        "status": "ok",
        "current_state": attrs.get("current_state"),
        "is_suspended": attrs.get("is_suspended"),
        "uptime": raw.get("uptime"),
        "memory_bytes": raw.get("memory_bytes"),
        "disk_bytes": raw.get("disk_bytes"),
        "cpu_absolute": raw.get("cpu_absolute"),
    }


def list_dir(ref: ServerRef, directory: str) -> tuple[list[dict[str, Any]], str | None]:
    return paginated_get(ref.panel, f"servers/{ref.server_id}/files/list", {"directory": directory}, allow_unpaginated=True)


MAX_ARTIFACT_BYTES = 1024 * 1024
MAX_LOG_BYTES = 4 * 1024 * 1024


def read_file(ref: ServerRef, path: str, max_bytes: int = MAX_ARTIFACT_BYTES) -> tuple[str, str | None]:
    """Read at most max_bytes+1 so oversize content fails closed."""
    encoded = urllib.parse.quote(path, safe="")
    url = f"{ref.panel.url}/api/client/servers/{ref.server_id}/files/contents?file={encoded}"
    request = urllib.request.Request(url, headers={
        "Authorization": f"Bearer {ref.panel.key}",
        "Accept": "*/*",
        "User-Agent": getattr(pterolib, "UA", "vonix-fleet-audit/1.0"),
    })
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            raw = response.read(max_bytes + 1)
        if len(raw) > max_bytes:
            return "", f"file exceeds safety cap of {max_bytes} bytes"
        return raw.decode("utf-8", "replace"), None
    except urllib.error.HTTPError as exc:
        body = exc.read(512).decode("utf-8", "replace")
        return "", f"http {exc.code}: {redact(body)}"
    except (urllib.error.URLError, TimeoutError, OSError) as exc:
        return "", redact(exc)


def names(rows: Iterable[dict[str, Any]]) -> list[str]:
    out = []
    for row in rows:
        attrs = row.get("attributes")
        if not isinstance(attrs, dict):
            continue
        if attrs.get("name"):
            out.append(str(attrs["name"]))
    return sorted(set(out), key=str.casefold)


def yaml_or_json(text: str) -> Any:
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        pass
    try:
        import yaml  # type: ignore
        return yaml.safe_load(text)
    except Exception:
        return None


def _node_record(item: Any) -> dict[str, Any] | None:
    if isinstance(item, str):
        key = item
        value: Any = True
        contexts: Any = {}
        expiry: Any = None
    elif isinstance(item, dict):
        key = item.get("permission") or item.get("node") or item.get("key") or item.get("name")
        if not key:
            return None
        value = item.get("value", item.get("true", True))
        contexts = item.get("contexts", {})
        expiry = item.get("expiry")
    else:
        return None
    key = str(key)
    if key != "*" and not key.startswith("vsu."):
        return None
    return {
        "node": key,
        "value": bool(value) if isinstance(value, bool) else value,
        "contexts": redact(contexts),
        "expiry": expiry,
    }


def normalize_group(document: Any, group: str) -> dict[str, Any] | None:
    if not isinstance(document, dict):
        return None
    data = document
    if isinstance(document.get("groups"), dict):
        data = document["groups"].get(group)
    elif isinstance(document.get("groups"), list):
        for item in document["groups"]:
            if isinstance(item, dict) and str(item.get("name")) == group:
                data = item
                break
    if not isinstance(data, dict):
        return None
    declared = data.get("name")
    if declared is not None and str(declared) != group:
        return None
    raw_permissions = data.get("permissions", [])
    if isinstance(raw_permissions, dict):
        raw_permissions = [{"permission": k, "value": v} for k, v in raw_permissions.items()]
    permission_records = [_node_record(item) for item in (raw_permissions or [])]
    permission_records = [x for x in permission_records if x]
    permission_records.sort(key=lambda x: (x["node"], str(x["contexts"]), str(x["expiry"])))
    raw_parents = data.get("parents", data.get("inheritance", [])) or []
    parents: list[str] = []
    for item in raw_parents if isinstance(raw_parents, list) else [raw_parents]:
        if isinstance(item, str):
            parents.append(item)
        elif isinstance(item, dict):
            parent = item.get("group") or item.get("name") or item.get("parent")
            if parent:
                parents.append(str(parent))
    return {"name": group, "parents": sorted(set(parents)), "vsu_permissions": permission_records}


def parse_group_text(text: str, group: str) -> dict[str, Any] | None:
    return normalize_group(yaml_or_json(text), group)


def collect_artifacts(ref: ServerRef) -> dict[str, Any]:
    result: dict[str, Any] = {
        "status": "ok",
        "directories": {},
        "mods": {"luckperms": [], "vsu": []},
        "groups": {g: {"status": "unavailable", "sources": []} for g in GROUPS},
        "errors": [],
    }
    for directory in TOP_DIRS:
        rows, error = list_dir(ref, directory)
        if error:
            result["directories"][directory] = {"status": "unavailable", "error": error}
            result["errors"].append(f"{directory}: {error}")
        else:
            listed = names(rows)
            result["directories"][directory] = {"status": "ok", "entries": listed[:200]}
            if directory == "/mods":
                result["mods"]["luckperms"] = [x for x in listed if "luckperms" in x.lower()]
                result["mods"]["vsu"] = [x for x in listed if "vonix_server_util" in x.lower() or re.search(r"(?:^|[-_])vsu(?:[-_.]|$)", x.lower())]
    for directory in GROUP_DIRS:
        rows, error = list_dir(ref, directory)
        if error:
            continue
        for filename in names(rows):
            group = Path(filename).stem.lower()
            if group not in GROUPS or not filename.lower().endswith((".yml", ".yaml", ".json")):
                continue
            path = directory.rstrip("/") + "/" + filename
            text, read_error = read_file(ref, path)
            evidence = result["groups"][group]
            if read_error:
                result["errors"].append(f"{ref.selector} {path}: {read_error}")
                continue
            parsed = parse_group_text(text, group)
            if parsed is None:
                evidence["status"] = "unparsed"
                result["errors"].append(f"{ref.selector} {path}: unsupported LuckPerms group format")
                continue
            evidence["status"] = "present"
            evidence["sources"].append({"path": path, "sha256": sha256_text(text), "group": parsed})
    for group in GROUPS:
        sources = result["groups"][group]["sources"]
        if sources:
            # Multiple backends are evidence, not a reason to silently choose.
            fingerprints = {json.dumps(x["group"], sort_keys=True) for x in sources}
            result["groups"][group]["consistent_sources"] = len(fingerprints) == 1
            if len(fingerprints) != 1:
                result["errors"].append(f"{ref.selector} group {group}: conflicting artifact sources")
    if result["errors"]:
        result["status"] = "incomplete"
    return redact(result)


def effective_group(evidence: dict[str, Any], group: str) -> dict[str, Any] | None:
    item = (evidence.get("groups") or {}).get(group) or {}
    sources = item.get("sources") or []
    if not sources:
        return None
    return (sources[0].get("group") or {})


def permission_map(group: dict[str, Any] | None) -> dict[str, Any]:
    return {str(x["node"]): x.get("value") for x in (group or {}).get("vsu_permissions", []) if isinstance(x, dict) and x.get("node")}


def expiry_active(record: dict[str, Any]) -> bool:
    expiry = record.get("expiry")
    if expiry in (None, "", 0, "0"):
        return True
    try:
        return float(expiry) > time.time()
    except (TypeError, ValueError):
        return False


def active_unscoped(record: dict[str, Any]) -> bool:
    return record.get("value") is True and expiry_active(record) and record.get("contexts") in (None, {}, [], "")


def active_grant(record: dict[str, Any]) -> bool:
    return record.get("value") is True and expiry_active(record)


def permission_records(group: dict[str, Any] | None) -> list[dict[str, Any]]:
    return [x for x in (group or {}).get("vsu_permissions", []) if isinstance(x, dict) and x.get("node")]


def group_chain(artifacts: dict[str, Any], group: str, seen: set[str] | None = None) -> list[str]:
    seen = set() if seen is None else set(seen)
    if group in seen:
        return []
    seen.add(group)
    document = effective_group(artifacts, group)
    if document is None:
        return []
    chain = [group]
    for parent in document.get("parents", []):
        chain.extend(group_chain(artifacts, str(parent), seen))
    return chain


def chain_records(artifacts: dict[str, Any], group: str) -> list[dict[str, Any]]:
    records: list[dict[str, Any]] = []
    for name in group_chain(artifacts, group):
        records.extend(permission_records(effective_group(artifacts, name)))
    return records


def resolve_unscoped(artifacts: dict[str, Any], group: str, node: str) -> tuple[bool | None, bool]:
    """Resolve direct-to-inherited precedence for one unscoped node."""
    for name in group_chain(artifacts, group):
        matches = [
            record for record in permission_records(effective_group(artifacts, name))
            if str(record.get("node")) == node and expiry_active(record) and record.get("contexts") in (None, {}, [], "")
        ]
        if matches:
            values = {record.get("value") is True for record in matches}
            if len(values) != 1:
                return None, True
            return next(iter(values)), False
    return None, False


def is_broad_vsu(node: str) -> bool:
    return node == "*" or node == "vsu.*" or (node.startswith("vsu.") and node.endswith(".*"))


def evaluate_policy(artifacts: dict[str, Any], policy: dict[str, Any]) -> list[dict[str, Any]]:
    findings: list[dict[str, Any]] = []
    expected_groups = set(policy.get("groups", GROUPS))
    required_forbidden_exact = set(policy.get("default_forbidden_exact", [])) | {"vsu.command.utility"}
    required_forbidden_prefixes = set(policy.get("default_forbidden_prefixes", [])) | {"vsu.admin.", "vsu.mod.", "vsu.bypass."}
    for group in expected_groups:
        item = (artifacts.get("groups") or {}).get(group) or {}
        if item.get("status") != "present":
            findings.append({"code": "GROUP_EVIDENCE_MISSING", "severity": "incomplete", "group": group, "detail": item.get("status", "unknown")})
    for group in expected_groups:
        document = effective_group(artifacts, group)
        for parent in (document or {}).get("parents", []):
            if str(parent) not in expected_groups and effective_group(artifacts, str(parent)) is None:
                findings.append({"code": "UNKNOWN_INHERITED_GROUP", "severity": "incomplete", "group": group, "parent": str(parent)})
    default_group = effective_group(artifacts, "default")
    if default_group is not None:
        records = chain_records(artifacts, "default")
        all_nodes = {str(record["node"]) for record in records if record.get("node")}
        for node in policy.get("default_ordinary", []):
            resolved, conflict = resolve_unscoped(artifacts, "default", node)
            if conflict:
                findings.append({"code": "PERMISSION_NODE_CONFLICT", "severity": "incomplete", "node": node})
            elif resolved is not True:
                findings.append({"code": "DEFAULT_ORDINARY_NOT_EFFECTIVE", "severity": "drift", "node": node})
        for node in sorted(all_nodes):
            if not is_broad_vsu(node):
                continue
            resolved, conflict = resolve_unscoped(artifacts, "default", node)
            if conflict:
                findings.append({"code": "PERMISSION_NODE_CONFLICT", "severity": "incomplete", "node": node})
            elif any(str(r.get("node")) == node and active_grant(r) and r.get("contexts") not in (None, {}, [], "") for r in records) or resolved is True or (resolved is None and any(str(r.get("node")) == node and active_grant(r) for r in records)):
                findings.append({"code": "DEFAULT_BROAD_VSU_GRANTED", "severity": "drift", "node": node})
        for node in required_forbidden_exact:
            resolved, conflict = resolve_unscoped(artifacts, "default", node)
            if conflict:
                findings.append({"code": "PERMISSION_NODE_CONFLICT", "severity": "incomplete", "node": node})
            elif any(str(r.get("node")) == node and active_grant(r) and r.get("contexts") not in (None, {}, [], "") for r in records) or resolved is True or (resolved is None and any(str(r.get("node")) == node and active_grant(r) for r in records)):
                findings.append({"code": "DEFAULT_PRIVILEGED_GRANTED", "severity": "drift", "node": node})
        for node in sorted(all_nodes):
            if is_broad_vsu(node) or not any(node.startswith(prefix) for prefix in required_forbidden_prefixes):
                continue
            resolved, conflict = resolve_unscoped(artifacts, "default", node)
            if conflict:
                findings.append({"code": "PERMISSION_NODE_CONFLICT", "severity": "incomplete", "node": node})
            elif any(str(r.get("node")) == node and active_grant(r) and r.get("contexts") not in (None, {}, [], "") for r in records) or resolved is True or (resolved is None and any(str(r.get("node")) == node and active_grant(r) for r in records)):
                findings.append({"code": "DEFAULT_PRIVILEGED_PREFIX_GRANTED", "severity": "drift", "node": node})
    return findings


def log_boundary(text: str) -> dict[str, Any]:
    tail = text[-65536:]
    return {"length": len(text), "tail_sha256": sha256_text(tail), "tail_lines": len(tail.splitlines())}


def parse_console_delta(before: str, after: str, query: dict[str, Any]) -> dict[str, Any]:
    before_len = len(before)
    if len(after) < before_len:
        return {"status": "conflict", "reason": "log rotated or truncated", "lines": []}
    if len(after) == before_len:
        return {"status": "no-output", "reason": "no post-boundary bytes", "lines": []}
    if not after.startswith(before):
        return {"status": "conflict", "reason": "log changed before the pinned boundary", "lines": []}
    delta = after[before_len:]
    lines = [redact(x) for x in delta.splitlines() if x.strip()]
    required_all = [str(token).lower() for token in query.get("required_all", [])]
    required_any = [str(token).lower() for token in query.get("required_any", [])]
    matched = any(
        all(token in line.lower() for token in required_all)
        and (not required_any or any(token in line.lower() for token in required_any))
        for line in lines
    )
    return {"status": "executed" if matched else "unmatched-output", "reason": None if matched else "post-boundary output did not match query", "lines": lines[:20], "bytes": len(delta.encode("utf-8", "replace"))}


def collect_console(ref: ServerRef, timeout_seconds: float, poll_seconds: float) -> dict[str, Any]:
    output: dict[str, Any] = {"status": "ok", "queries": [], "errors": []}
    initial = resources(ref)
    if initial.get("status") != "ok":
        return {"status": "incomplete", "reason": f"fresh state unavailable: {initial.get('error', 'unknown')}", "queries": []}
    if initial.get("current_state") != "running":
        return {"status": "skipped", "reason": f"state={initial.get('current_state')}", "queries": []}
    for query in CONSOLE_QUERIES:
        before, error = read_file(ref, "/logs/latest.log", MAX_LOG_BYTES)
        if error:
            output["queries"].append({"id": query["id"], "command": query["command"], "status": "boundary-unavailable", "error": error})
            continue
        boundary = log_boundary(before)
        sent, send_error = pterolib.send_console(ref.panel, ref.server_id, query["command"])
        record: dict[str, Any] = {"id": query["id"], "command": query["command"], "transport_ack": bool(sent), "boundary": boundary}
        if not sent:
            record.update({"status": "transport-failed", "error": redact(send_error)})
            output["queries"].append(record)
            continue
        deadline = time.monotonic() + timeout_seconds
        result: dict[str, Any] = {"status": "timeout", "lines": []}
        while time.monotonic() < deadline:
            time.sleep(poll_seconds)
            state_check = resources(ref)
            if state_check.get("status") != "ok":
                result = {"status": "state-recheck-unavailable", "reason": state_check.get("error", "unknown"), "lines": []}
                break
            if state_check.get("current_state") != "running":
                result = {"status": "state-transition", "reason": f"state={state_check.get('current_state')}", "lines": []}
                break
            after, read_error = read_file(ref, "/logs/latest.log", MAX_LOG_BYTES)
            if read_error:
                result = {"status": "read-failed", "reason": read_error, "lines": []}
                break
            result = parse_console_delta(before, after, query)
            if result["status"] in {"executed", "unmatched-output", "conflict"}:
                break
        record["evidence"] = result
        output["queries"].append(record)
        if result.get("status") in {"state-recheck-unavailable", "state-transition"}:
            break
    statuses = [x.get("evidence", {}).get("status", x.get("status")) for x in output["queries"]]
    if any(x in {"timeout", "no-output", "unmatched-output", "state-recheck-unavailable", "state-transition", "boundary-unavailable", "read-failed", "conflict", "transport-failed"} for x in statuses):
        output["status"] = "incomplete"
    return redact(output)


def audit_server(ref: ServerRef, policy: dict[str, Any], console_mode: str,
                 console_timeout: float, console_poll: float,
                 console_semaphore: threading.Semaphore | None = None) -> dict[str, Any]:
    state = resources(ref)
    artifacts = collect_artifacts(ref)
    result: dict[str, Any] = {
        "selector": ref.selector,
        "id": ref.server_id,
        "name": ref.name,
        "panel": ref.panel_name,
        "state": state,
        "artifacts": artifacts,
        "policy_findings": evaluate_policy(artifacts, policy),
    }
    should_console = console_mode == "all" or (console_mode in {"auto", "target"} and state.get("current_state") == "running")
    if console_mode == "never" or (console_mode == "target" and state.get("current_state") != "running") or not should_console:
        result["console"] = {"status": "skipped", "reason": f"console_mode={console_mode}, state={state.get('current_state')}"}
    else:
        if console_semaphore is None:
            result["console"] = collect_console(ref, console_timeout, console_poll)
        else:
            with console_semaphore:
                result["console"] = collect_console(ref, console_timeout, console_poll)
    return redact(result)


def verdict(results: list[dict[str, Any]], discovery_errors: list[str]) -> tuple[str, int]:
    if discovery_errors:
        return "BLOCKED", EXIT_SAFETY
    findings = [f for r in results for f in r.get("policy_findings", [])]
    if any(f.get("severity") == "drift" for f in findings):
        return "DRIFT", EXIT_DRIFT
    incomplete = any(
        f.get("severity") == "incomplete" for f in findings
    ) or any(
        r.get("state", {}).get("status") != "ok"
        or r.get("state", {}).get("current_state") is None
        or r.get("console", {}).get("status") == "incomplete"
        or r.get("artifacts", {}).get("status") == "incomplete"
        or any(q.get("evidence", {}).get("status") == "unmatched-output" for q in r.get("console", {}).get("queries", []))
        for r in results
    )
    if incomplete:
        return "INCOMPLETE", EXIT_INCOMPLETE
    return "PASS", EXIT_OK


def comparison_diffs(target: dict[str, Any], comparisons: Iterable[dict[str, Any]]) -> list[dict[str, Any]]:
    diffs: list[dict[str, Any]] = []
    target_artifacts = target.get("artifacts", {})
    for other in comparisons:
        for group in GROUPS:
            left = effective_group(target_artifacts, group)
            right = effective_group(other.get("artifacts", {}), group)
            if left is None or right is None:
                continue
            if left != right:
                diffs.append({
                    "comparison": other.get("selector"),
                    "group": group,
                    "target_group": left,
                    "comparison_group": right,
                })
    return redact(diffs)


def human_report(document: dict[str, Any]) -> str:
    lines = [
        f"LUCKPERMS VSU FLEET AUDIT v{TOOL_VERSION}",
        f"VERDICT={document['verdict']} EXIT={document['exit_code']}",
        f"TARGET={document['target']} COMPARISONS={len(document['results']) - 1}",
    ]
    for error in document.get("discovery_errors", []):
        lines.append(f"BLOCKER: {error}")
    for item in document["results"]:
        state = item.get("state", {})
        lines.append(f"\n[{item['selector']}] {item['name']} state={state.get('current_state')} suspended={state.get('is_suspended')}")
        mods = item.get("artifacts", {}).get("mods", {})
        lines.append(f"  mods: luckperms={','.join(mods.get('luckperms', [])) or '-'} vsu={','.join(mods.get('vsu', [])) or '-'}")
        for finding in item.get("policy_findings", []):
            lines.append(f"  FINDING {finding.get('severity','?')}: {finding.get('code')} {finding.get('node', finding.get('group',''))}".rstrip())
        console = item.get("console", {})
        lines.append(f"  console: {console.get('status')} queries={len(console.get('queries', []))}")
        for query in console.get("queries", []):
            evidence = query.get("evidence", query)
            lines.append(f"    {query.get('id')}: {evidence.get('status')} transport={query.get('transport_ack', '-')}")
    for diff in document.get("comparison_diffs", []):
        lines.append(f"COMPARISON_DIFF {diff.get('comparison')} group={diff.get('group')}")
    return "\n".join(lines) + "\n"


def load_policy(path: str | None) -> dict[str, Any]:
    if not path:
        return json.loads(json.dumps(DEFAULT_POLICY))
    raw = Path(path).read_text(encoding="utf-8")
    policy = json.loads(raw)
    if not isinstance(policy, dict):
        raise ValueError("policy must be a JSON object")
    for key in ("groups", "default_ordinary", "default_forbidden_prefixes", "default_forbidden_exact"):
        if key not in policy or not isinstance(policy[key], list):
            raise ValueError(f"policy missing list: {key}")
    if not set(GROUPS).issubset(set(policy["groups"])):
        raise ValueError("policy must include default, admin, and owner groups")
    if set(policy["default_ordinary"]) & ({"vsu.command.utility"} | {node for node in policy["default_forbidden_exact"]}):
        raise ValueError("ordinary policy cannot include a forbidden node")
    future = policy.get("future_purchased_rank") or {}
    if future.get("node") != "vsu.command.utility" or future.get("mode") != "rank-grant-later" or future.get("rank") is not None:
        raise ValueError("future purchased-rank policy must keep utility unset")
    return policy


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--target", required=True, help="server id or qualified panel:id")
    parser.add_argument("--compare", action="append", default=[], help="comparison server id or panel:id; repeatable; default is every other server")
    parser.add_argument("--policy", help="JSON policy file; default is the safe built-in policy")
    parser.add_argument("--format", choices=("human", "json"), default="human")
    parser.add_argument("--json", action="store_true", help="alias for --format json")
    parser.add_argument("--console", choices=("auto", "all", "target", "never"), default="auto")
    parser.add_argument("--max-workers", type=int, default=4)
    parser.add_argument("--console-workers", type=int, default=1)
    parser.add_argument("--console-timeout", type=float, default=6.0)
    parser.add_argument("--console-poll", type=float, default=1.0)
    parser.add_argument("--apply", action="store_true", help=argparse.SUPPRESS)
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    # Reject effects before discovery or any HTTP call.
    if args.apply:
        print("BLOCKED: audit tool is read-only; apply is a separate owner-authorized operation", file=sys.stderr)
        return EXIT_SAFETY
    if args.max_workers < 1 or args.max_workers > 8 or args.console_workers < 1 or args.console_workers > 2:
        parser.error("worker limits must be max-workers 1..8 and console-workers 1..2")
    if not math.isfinite(args.console_timeout) or not 0 < args.console_timeout <= 120:
        parser.error("console-timeout must be finite and in the range (0, 120]")
    if not math.isfinite(args.console_poll) or not 0 < args.console_poll <= 10:
        parser.error("console-poll must be finite and in the range (0, 10]")
    try:
        policy = load_policy(args.policy)
    except Exception as exc:
        print(f"POLICY_ERROR: {redact(exc)}", file=sys.stderr)
        return EXIT_USAGE
    servers, discovery_errors = discover_servers()
    try:
        target = resolve_selector(args.target, servers)
        if args.compare:
            comparisons = [resolve_selector(item, servers) for item in args.compare]
        else:
            comparisons = [item for item in servers if item.selector != target.selector]
        selected = [target] + [x for x in comparisons if x.selector != target.selector]
        if len({x.selector for x in selected}) != len(selected):
            raise LookupError("duplicate comparison selector")
    except (LookupError, ValueError) as exc:
        print(f"SELECTION_ERROR: {redact(exc)}", file=sys.stderr)
        return EXIT_SELECTION if "excluded" not in str(exc) else EXIT_SAFETY
    if not selected:
        print("SELECTION_ERROR: no servers selected", file=sys.stderr)
        return EXIT_SELECTION
    results: list[dict[str, Any]] = []
    console_semaphore = threading.BoundedSemaphore(args.console_workers)
    with concurrent.futures.ThreadPoolExecutor(max_workers=min(args.max_workers, len(selected))) as pool:
        futures = {}
        for ref in selected:
            mode = args.console
            if args.console == "target":
                mode = "target" if ref.selector == target.selector else "never"
            futures[pool.submit(audit_server, ref, policy, mode, args.console_timeout, args.console_poll, console_semaphore)] = ref
        for future in concurrent.futures.as_completed(futures):
            ref = futures[future]
            try:
                results.append(future.result())
            except Exception as exc:
                results.append({
                    "selector": ref.selector,
                    "id": ref.server_id,
                    "name": ref.name,
                    "panel": ref.panel_name,
                    "state": {"status": "unavailable", "error": redact(exc)},
                    "artifacts": {"status": "incomplete", "errors": [redact(exc)]},
                    "policy_findings": [{"code": "AUDIT_WORKER_EXCEPTION", "severity": "incomplete", "detail": redact(exc)}],
                    "console": {"status": "skipped", "reason": "audit worker exception"},
                })
    results.sort(key=lambda x: x["selector"])
    target_result = next((item for item in results if item.get("selector") == target.selector), None)
    comparison_results = [item for item in results if item.get("selector") != target.selector]
    document: dict[str, Any] = {
        "schema": "vonix.luckperms-vsu-audit/v1",
        "tool_version": TOOL_VERSION,
        "target": target.selector,
        "policy": policy,
        "discovery_errors": discovery_errors,
        "results": results,
        "comparison_diffs": comparison_diffs(target_result, comparison_results) if target_result else [],
    }
    document["verdict"], document["exit_code"] = verdict(results, discovery_errors)
    document = redact(document)
    if args.json or args.format == "json":
        print(json.dumps(document, sort_keys=True, indent=2))
    else:
        print(human_report(document), end="")
    return int(document["exit_code"])


if __name__ == "__main__":
    raise SystemExit(main())
