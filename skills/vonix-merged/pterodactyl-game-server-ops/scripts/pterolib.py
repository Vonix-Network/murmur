"""
pterolib — shared helpers for Pterodactyl fleet tooling.

Single source of truth for:
  * Panel auto-discovery (from ~/.hermes/config.yaml + env-var resolution)
  * REST client wrappers (sync + thread-pool fan-out)
  * Server enumeration with the EXCLUDED_SERVER_IDS rule
  * Common output formatting (table + JSON)

Every fleet tool (fleet-survey, fleet-deploy, boot-verify, fleet-broadcast,
fleet-log-grep) should import from here rather than reinvent panel config.
This is what keeps cross-tool semantics consistent — e.g. one tool's
'panel1' is the same panel as another tool's 'panel1'.

Public API (don't break these signatures without updating every caller):
  - discover_panels() -> list[Panel]
  - list_servers(panel) -> list[Server]
  - api_get(panel, path) -> dict
  - api_post(panel, sid, path, body=None) -> dict
  - api_delete(panel, sid, path) -> dict
  - api_get_text(panel, sid, file_path) -> str            (file contents)
  - all_vonix_servers() -> list[Server]                   (every server across every panel, deduped, excluded ones removed)
  - parallel_map(func, items, max_workers=8) -> list[T]
  - print_table(rows, headers) -> None
  - format_jar_filter(jars, substrings) -> dict[str, list[str]]
"""
from __future__ import annotations

import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import dataclass, field
from typing import Any, Callable, Iterable, TypeVar

UA = "vonix-pterolib/1.0"
DEFAULT_TIMEOUT = 30

# Servers excluded from any fleet sweep (not Vonix-owned).
EXCLUDED_SERVER_IDS = {"fd02e4d8"}  # Cobblemon Journeys


# ─── Data classes ────────────────────────────────────────────────────────────

@dataclass
class Panel:
    name: str                 # MCP-server name from config.yaml (e.g. "pterodactyl", "pterodactyl2")
    url: str                  # base URL with no trailing slash
    key: str                  # resolved client API key
    def __repr__(self): return f"Panel({self.name}, {self.url})"


@dataclass
class Server:
    panel: Panel
    id: str                   # short 8-char identifier
    name: str
    uuid: str = ""
    raw: dict = field(default_factory=dict)


T = TypeVar("T")


# ─── Panel discovery ─────────────────────────────────────────────────────────

def discover_panels(config_path: str | None = None) -> list[Panel]:
    """Return every Pterodactyl panel configured for this Hermes profile.

    Source of truth: `mcp_servers.*` entries in ~/.hermes/config.yaml whose env
    block has BOTH `PTERODACTYL_PANEL_URL` and `PTERODACTYL_CLIENT_API_KEY`.
    The panel `name` is the MCP server's dictionary key.

    `${VAR}` references in the env block are resolved against the current
    process environment. If a referenced var is empty/missing the panel is
    skipped (warned to stderr).

    Returns panels in config-file order; deduplicates by URL.
    """
    if config_path is None:
        config_path = os.path.expanduser("~/.hermes/config.yaml")
    out: list[Panel] = []
    seen_urls: set[str] = set()

    if not os.path.exists(config_path):
        return out

    try:
        import yaml  # type: ignore
    except ImportError:
        print("WARN: pyyaml not installed; cannot discover panels from config.yaml",
              file=sys.stderr)
        return out

    with open(config_path) as f:
        cfg = yaml.safe_load(f) or {}
    mcp = cfg.get("mcp_servers") or {}
    for name, srv_cfg in mcp.items():
        if not isinstance(srv_cfg, dict):
            continue
        env = srv_cfg.get("env") or {}
        if not isinstance(env, dict):
            continue
        url = (env.get("PTERODACTYL_PANEL_URL") or "").rstrip("/")
        raw_key = env.get("PTERODACTYL_CLIENT_API_KEY") or ""
        if not url or not raw_key:
            continue
        key = raw_key
        if key.startswith("${") and key.endswith("}"):
            key = os.environ.get(key[2:-1], "")
        if not key:
            print(f"WARN: panel '{name}' configured but ${{{raw_key}}} not in env",
                  file=sys.stderr)
            continue
        if url in seen_urls:
            continue
        seen_urls.add(url)
        out.append(Panel(name=name, url=url, key=key))
    return out


# ─── HTTP layer ──────────────────────────────────────────────────────────────

def _request(method: str, url: str, key: str, body: dict | None = None,
             extra_headers: dict | None = None,
             timeout: int = DEFAULT_TIMEOUT,
             data_bytes: bytes | None = None,
             content_type: str | None = None) -> tuple[int, bytes, dict]:
    """Low-level. Returns (status, body_bytes, response_headers)."""
    headers = {
        "Authorization": f"Bearer {key}",
        "Accept": "application/json",
        "User-Agent": UA,
    }
    if extra_headers:
        headers.update(extra_headers)
    payload: bytes | None = None
    if data_bytes is not None:
        payload = data_bytes
        if content_type:
            headers["Content-Type"] = content_type
    elif body is not None:
        headers["Content-Type"] = "application/json"
        payload = json.dumps(body).encode("utf-8")
    req = urllib.request.Request(url, headers=headers, method=method, data=payload)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status, r.read(), dict(r.headers)
    except urllib.error.HTTPError as e:
        return e.code, e.read() or b"", dict(e.headers or {})


def api_get(panel: Panel, path: str, params: dict | None = None,
            timeout: int = DEFAULT_TIMEOUT) -> dict:
    """GET /api/client/<path>. Path may be 'servers' or 'servers/<sid>/...'.
    Returns parsed JSON (or a dict with `_error` / `_status` on non-2xx)."""
    url = f"{panel.url}/api/client/{path.lstrip('/')}"
    if params:
        url += "?" + urllib.parse.urlencode(params)
    status, body, _ = _request("GET", url, panel.key, timeout=timeout)
    if 200 <= status < 300:
        try:
            return json.loads(body.decode("utf-8")) if body else {}
        except json.JSONDecodeError as e:
            return {"_error": f"json: {e}", "_status": status}
    return {"_error": body.decode("utf-8", "replace")[:300], "_status": status}


def api_post(panel: Panel, path: str, body: dict | None = None,
             timeout: int = DEFAULT_TIMEOUT) -> dict:
    url = f"{panel.url}/api/client/{path.lstrip('/')}"
    status, raw, _ = _request("POST", url, panel.key, body=body, timeout=timeout)
    if 200 <= status < 300:
        try:
            return json.loads(raw.decode("utf-8")) if raw else {}
        except json.JSONDecodeError:
            return {"_raw": raw.decode("utf-8", "replace"), "_status": status}
    return {"_error": raw.decode("utf-8", "replace")[:300], "_status": status}


def api_delete(panel: Panel, path: str, body: dict | None = None,
               timeout: int = DEFAULT_TIMEOUT) -> dict:
    url = f"{panel.url}/api/client/{path.lstrip('/')}"
    status, raw, _ = _request("POST" if body else "DELETE", url, panel.key,
                              body=body, timeout=timeout)
    if 200 <= status < 300:
        return {} if not raw else json.loads(raw.decode("utf-8"))
    return {"_error": raw.decode("utf-8", "replace")[:300], "_status": status}


def api_get_text(panel: Panel, sid: str, file_path: str,
                 timeout: int = DEFAULT_TIMEOUT) -> tuple[str, str | None]:
    """Pull file contents. Returns (text, error_or_None).

    NOTE: large files (>256 KB) get capped server-side. For full content use
    the download-url endpoint and then a raw http fetch.
    """
    p = urllib.parse.quote(file_path, safe="")
    url = f"{panel.url}/api/client/servers/{sid}/files/contents?file={p}"
    status, raw, hdrs = _request("GET", url, panel.key, timeout=timeout,
                                 extra_headers={"Accept": "*/*"})
    if 200 <= status < 300:
        return raw.decode("utf-8", "replace"), None
    return "", f"http {status}: {raw[:200].decode('utf-8', 'replace')}"


def upload_file(panel: Panel, sid: str, local_path: str,
                remote_dir: str = "/mods",
                timeout: int = 300) -> tuple[bool, str]:
    """Two-step Pterodactyl upload: signed URL → multipart PUT.
    Returns (ok, message)."""
    # Step 1: signed URL
    j = api_get(panel, f"servers/{sid}/files/upload", timeout=timeout)
    signed = (j.get("attributes") or {}).get("url") if isinstance(j, dict) else None
    if not signed:
        return False, f"failed to get signed URL: {j}"
    # Step 2: multipart upload
    fname = os.path.basename(local_path)
    upload_url = f"{signed}&directory={urllib.parse.quote(remote_dir)}"
    # Build a minimal multipart body so we have no python-side dep on requests
    import uuid as _uuid
    boundary = "----vonix" + _uuid.uuid4().hex
    with open(local_path, "rb") as f:
        file_bytes = f.read()
    parts = [
        f"--{boundary}\r\n".encode(),
        f'Content-Disposition: form-data; name="files"; filename="{fname}"\r\n'.encode(),
        b"Content-Type: application/java-archive\r\n\r\n",
        file_bytes,
        f"\r\n--{boundary}--\r\n".encode(),
    ]
    body = b"".join(parts)
    status, raw, _ = _request(
        "POST", upload_url, panel.key,
        data_bytes=body, content_type=f"multipart/form-data; boundary={boundary}",
        timeout=timeout,
    )
    if 200 <= status < 300:
        return True, f"uploaded {fname} ({len(file_bytes)} bytes)"
    return False, f"upload failed http {status}: {raw[:200].decode('utf-8', 'replace')}"


def delete_files(panel: Panel, sid: str, remote_dir: str,
                 filenames: list[str], timeout: int = 60) -> tuple[bool, str]:
    """Delete files in a directory. Pterodactyl wants a 'root' + 'files' list."""
    body = {"root": remote_dir, "files": filenames}
    r = api_post(panel, f"servers/{sid}/files/delete", body=body, timeout=timeout)
    if "_error" in r:
        return False, f"delete: {r['_error']}"
    return True, f"deleted {len(filenames)} file(s)"


def send_console(panel: Panel, sid: str, command: str) -> tuple[bool, str]:
    r = api_post(panel, f"servers/{sid}/command", body={"command": command})
    if "_error" in r:
        return False, r["_error"]
    return True, "ok"


def power_action(panel: Panel, sid: str, action: str) -> tuple[bool, str]:
    r = api_post(panel, f"servers/{sid}/power", body={"signal": action})
    if "_error" in r:
        return False, r["_error"]
    return True, action


# ─── Enumeration ─────────────────────────────────────────────────────────────


def list_databases(panel: Panel, sid: str) -> list[dict]:
    """List MySQL databases attached to a server. Returns each attribute block."""
    r = api_get(panel, f"servers/{sid}/databases")
    if "_error" in r:
        return []
    return [d.get("attributes", {}) for d in r.get("data", [])]


def create_database(panel: Panel, sid: str, database: str,
                    remote: str = "%", timeout: int = DEFAULT_TIMEOUT) -> tuple[bool, dict]:
    """Create a MySQL database on a server. Returns (ok, attributes|error).
    `remote` = ACL host: %, 172.18.0.%, or a specific wings public IP.
    """
    r = api_post(panel, f"servers/{sid}/databases",
                 body={"database": database, "remote": remote}, timeout=timeout)
    if "_error" in r:
        return False, r
    return True, r.get("attributes", {})


def delete_database(panel: Panel, sid: str, db_id: str) -> tuple[bool, str]:
    """Delete a MySQL database by its client-side ID (returned in list_databases)."""
    r = api_delete(panel, f"servers/{sid}/databases/{db_id}")
    if isinstance(r, dict) and "_error" in r:
        return False, r.get("_error", "")[:200]
    return True, "deleted"


def rotate_database_password(panel: Panel, sid: str, db_id: str) -> tuple[bool, dict]:
    """POST /rotate-password — returns new password in relationships.password.attributes.password."""
    r = api_post(panel, f"servers/{sid}/databases/{db_id}/rotate-password")
    if "_error" in r:
        return False, r
    return True, r.get("attributes", {})


def write_file(panel: Panel, sid: str, remote_path: str, content: str | bytes,
               timeout: int = DEFAULT_TIMEOUT) -> tuple[bool, str]:
    """POST /files/write — write text/binary content to a file on the server.
    Uses pterolib's UA header (Cloudflare rejects default urllib UA with 1010).
    Returns (ok, message).
    """
    import urllib.parse
    if isinstance(content, str):
        content = content.encode("utf-8")
    url_path = f"servers/{sid}/files/write"
    # Reuse _request via a POST with body_bytes
    url = f"{panel.url}/api/client/{url_path}?file=" + urllib.parse.quote(remote_path)
    status, body, _ = _request("POST", url, panel.key, timeout=timeout,
                                data_bytes=content, content_type="text/plain")
    if 200 <= status < 300:
        return True, "written"
    return False, f"HTTP {status}: {body.decode('utf-8','replace')[:200]}"


def list_servers(panel: Panel) -> list[Server]:
    j = api_get(panel, "")
    if "_error" in j:
        print(f"WARN: panel {panel.name}: {j['_error']}", file=sys.stderr)
        return []
    out: list[Server] = []
    for s in j.get("data", []) or []:
        a = s.get("attributes", {})
        sid = a.get("identifier")
        if not sid or sid in EXCLUDED_SERVER_IDS:
            continue
        out.append(Server(panel=panel, id=sid, name=a.get("name", ""),
                          uuid=a.get("uuid", ""), raw=a))
    return out


def all_vonix_servers(panels: list[Panel] | None = None) -> list[Server]:
    if panels is None:
        panels = discover_panels()
    out: list[Server] = []
    for p in panels:
        out.extend(list_servers(p))
    return out


# ─── Concurrency ─────────────────────────────────────────────────────────────

def parallel_map(func: Callable[[Any], T], items: Iterable[Any],
                 max_workers: int = 8) -> list[T]:
    """Run func on items in a thread pool. Returns results in COMPLETION order.
    For ordered output, sort the result list using a key from the item."""
    out: list[T] = []
    items = list(items)
    if not items:
        return out
    with ThreadPoolExecutor(max_workers=max_workers) as pool:
        futures = [pool.submit(func, x) for x in items]
        for fut in as_completed(futures):
            out.append(fut.result())
    return out


# ─── Output helpers ──────────────────────────────────────────────────────────

def print_table(rows: list[list[str]], headers: list[str]) -> None:
    """Plain fixed-width table to stdout. Truncation only when columns get
    wider than 80 chars — these are operator-facing, not log-aggregator."""
    if not rows:
        print("(no rows)")
        return
    widths = [max(len(h), *(len(str(r[i])) for r in rows)) for i, h in enumerate(headers)]
    sep = "  "
    print(sep.join(h.ljust(widths[i]) for i, h in enumerate(headers)))
    print("-" * (sum(widths) + len(sep) * (len(widths) - 1)))
    for r in rows:
        print(sep.join(str(r[i]).ljust(widths[i]) for i in range(len(widths))))


def format_jar_filter(jars: Iterable[str], substrings: list[str]) -> dict[str, list[str]]:
    """Bucket jars by which filter substring they match first (case-insensitive)."""
    out: dict[str, list[str]] = {s: [] for s in substrings}
    for j in jars:
        low = j.lower()
        for s in substrings:
            if s.lower() in low:
                out[s].append(j)
                break
    return out


def emit(out_obj: Any, as_json: bool, table_headers: list[str] | None = None,
         table_rows: list[list[str]] | None = None) -> None:
    """Standard exit emitter — JSON or table. table_* used only when not json."""
    if as_json:
        print(json.dumps(out_obj, indent=2, default=str))
    elif table_headers and table_rows is not None:
        print_table(table_rows, table_headers)
