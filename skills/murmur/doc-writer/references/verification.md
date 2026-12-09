<!-- part of the murmur merged skill 'doc-writer' (cluster OC6); extracted verbatim from the merged body for on-demand loading -->

## Verification

- Run the generator twice; second run should be stable/idempotent except timestamps.
- Parse `workspaces.json` and confirm `missing_agents == 0` when that is the goal.
- Open `index.html` in a browser and check console errors.
- Report uncommitted scope clearly; do not mass-commit/push across many repos without explicit instruction.

# Script: changelog_audit.py

```python
#!/usr/bin/env python3
"""
CHANGELOG drift audit.

Cross-references version-bump commits in git history against entries in
CHANGELOG.md and surfaces gaps. Also validates that the file is ordered
monotonically (newest first).

Usage:
    python3 changelog_audit.py [--changelog CHANGELOG.md]
                               [--version-file gradle.properties]

If --version-file is given, only commits that touched that file count as
version bumps (high precision, low recall — best for projects where the
version lives in one canonical file).

If omitted, falls back to scanning every commit subject for an X.Y.Z
pattern (low precision, surfaces noise from MC version mentions, library
upgrades, etc. — eyeball the gaps before backfilling).

Exit codes:
    0  audit clean (no gaps, monotonic ordering)
    1  gaps found OR ordering broken
    2  CHANGELOG.md not found
"""

from __future__ import annotations
import argparse
import re
import subprocess
import sys
from pathlib import Path


# Match stable X.Y.Z and prerelease X.Y.Z-rc.N forms when not surrounded by
# other digits/dots. (?<![\d.]) avoids matching the ".2" in "1.18.2.1";
# (?![\d.]) avoids matching "1.0" in "1.0.0".
VERSION_RE = re.compile(r"(?<![\d.])(\d+\.\d+\.\d+(?:-[0-9A-Za-z.-]+)?)(?![\d.])")
# Accept both ASCII and typographic release separators. The project uses an em dash.
HEADER_RE = re.compile(r"^## \[([0-9][0-9A-Za-z.-]*)\]\s*(?:-|—|–)\s*(\d{4}-\d{2}-\d{2})", re.MULTILINE)


def vt(s: str) -> tuple[tuple[int, ...], int, tuple[tuple[int, object], ...]]:
    """Semver-like comparison key; stable releases sort after prereleases."""
    core, separator, prerelease = s.partition("-")
    numbers = tuple(int(p) for p in core.split("."))
    if not separator:
        return numbers, 1, ()
    tokens = []
    for token in prerelease.split("."):
        tokens.append((0, int(token)) if token.isdigit() else (1, token))
    return numbers, 0, tuple(tokens)


def changelog_versions(path: Path) -> list[tuple[str, str]]:
    if not path.exists():
        print(f"ERROR: {path} not found", file=sys.stderr)
        sys.exit(2)
    return HEADER_RE.findall(path.read_text())


def git_versions(version_file: str | None) -> dict[str, list[tuple[str, str]]]:
    """Map version → list of (sha7, subject) commits that mention it."""
    args = ["git", "log", "--all", "--format=%H %s"]
    if version_file:
        args += ["--", version_file]
    log = subprocess.check_output(args, text=True)
    out: dict[str, list[tuple[str, str]]] = {}
    for line in log.splitlines():
        if not line.strip():
            continue
        sha, _, subj = line.partition(" ")
        for v in VERSION_RE.findall(subj):
            out.setdefault(v, []).append((sha[:7], subj))
    return out


def main() -> int:
    ap = argparse.ArgumentParser(description="Audit CHANGELOG.md against git history.")
    ap.add_argument("--changelog", default="CHANGELOG.md", help="path to changelog (default: CHANGELOG.md)")
    ap.add_argument(
        "--version-file",
        default=None,
        help="restrict to commits that touched this file (gradle.properties, package.json, Cargo.toml, etc.)",
    )
    args = ap.parse_args()

    cl_path = Path(args.changelog)
    entries = changelog_versions(cl_path)
    cl_versions = {v for v, _ in entries}
    git_vs = git_versions(args.version_file)

    rc = 0

    # 1. Gaps: in git but not in CHANGELOG
    gaps = sorted(set(git_vs) - cl_versions, key=vt)
    if gaps:
        rc = 1
        print("=== Versions in git commits but NOT in CHANGELOG ===")
        for v in gaps:
            for sha, subj in git_vs[v]:
                print(f"  {v}  {sha}  {subj}")
        print()
        print("Eyeball false positives before backfilling — MC version mentions,")
        print("library upgrades, and dotted-IP patterns can match the X.Y.Z regex.")
        print()

    # 2. Orphans: in CHANGELOG but no commit mentions them
    orphans = sorted(cl_versions - set(git_vs), key=vt)
    if orphans:
        print("=== Versions in CHANGELOG but no commit mentions them ===")
        for v in orphans:
            print(f"  {v}")
        print("These may be legitimate (squashed history, manual entries) — no action required.")
        print()

    # 3. Ordering
    prev = None
    for v, _ in entries:
        if prev and vt(v) > vt(prev):
            rc = 1
            print(f"OUT OF ORDER: {v} comes after {prev}")
            break
        prev = v

    print(f"Total CHANGELOG entries: {len(entries)}")
    print(f"Total versions mentioned in git: {len(git_vs)}")
    if rc == 0:
        print("Audit clean ✓")

    return rc


if __name__ == "__main__":
    sys.exit(main())
```

# Script: workspace_inventory_dashboard.py

```python
#!/usr/bin/env python3
"""Inventory agent-touched workspaces, ensure root AGENTS.md files, render a static dashboard.

This is a reusable starting point for VPS/workstation organization passes. It is
intentionally conservative about secret hygiene: it reads repository metadata,
manifest files, and git state only. It does not read .env, private keys, live
service secret configs, DB URLs, or Hermes config secrets.

Edit ROOTS and DASH_DIR before use in a different environment.
"""
from __future__ import annotations

import html
import json
import os
import subprocess
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOTS = [Path('/root/DEV'), Path('/var/www'), Path('/opt'), Path('/root/staging')]
DASH_DIR = Path('/root/.hermes/workspace-dashboard')
SKIP_DIRS = {
    '.git', 'node_modules', '.gradle', 'build', 'dist', '.next', '.cache', 'venv', '.venv',
    '__pycache__', 'target', 'out', 'logs', 'log', 'tmp', 'cache', '.m2', '.npm', 'coverage',
    '.turbo', '.parcel-cache', '.pytest_cache', '.mypy_cache', '.ruff_cache'
}
MARKERS = [
    'AGENTS.md', 'CLAUDE.md', 'README.md', 'CHANGELOG.md', 'package.json', 'Cargo.toml',
    'pyproject.toml', 'gradle.properties', 'settings.gradle', 'pom.xml', 'go.mod',
    'docker-compose.yml', 'compose.yml', '.env.example'
]
STRONG_MARKERS = {
    'package.json', 'Cargo.toml', 'pyproject.toml', 'gradle.properties', 'settings.gradle',
    'pom.xml', 'go.mod', 'docker-compose.yml', 'compose.yml'
}


def run(cmd: list[str], timeout: int = 5) -> str:
    try:
        return subprocess.check_output(cmd, text=True, stderr=subprocess.DEVNULL, timeout=timeout).strip()
    except Exception:
        return ''


def git(repo: Path, args: list[str]) -> str:
    return run(['git', '-C', str(repo), *args])


def is_under(path: Path, parent: Path) -> bool:
    try:
        path.resolve().relative_to(parent.resolve())
        return True
    except Exception:
        return False


def safe_manifest_info(path: Path) -> dict[str, Any]:
    info: dict[str, Any] = {}
    pkg = path / 'package.json'
    if pkg.exists():
        try:
            data = json.loads(pkg.read_text(errors='replace'))
            info['package_name'] = data.get('name')
            info['package_scripts'] = sorted((data.get('scripts') or {}).keys())
            info['package_manager'] = data.get('packageManager')
        except Exception as e:
            info['package_error'] = type(e).__name__
    gp = path / 'gradle.properties'
    if gp.exists():
        vals = {}
        for line in gp.read_text(errors='replace').splitlines()[:200]:
            if '=' in line and not line.strip().startswith('#'):
                k, v = line.split('=', 1)
                if k.strip() in {'mod_id', 'mod_name', 'mod_version', 'minecraft_version'}:
                    vals[k.strip()] = v.strip()
        if vals:
            info['gradle'] = vals
    return info


def classify(path: Path, markers: list[str], remote: str, info: dict[str, Any]) -> tuple[str, list[str], bool]:
    p = str(path)
    tags: list[str] = []
    reference_only = False
    name = path.name.lower()
    if '/root/staging/' in p or 'vendor' in name or 'upstream' in name:
        reference_only = True
        tags.append('reference-only')
    if '/.claude/worktrees/' in p:
        tags.append('agent-worktree')
    if 'Vonix-Network' in remote or '/var/www/' in p or '/root/DEV/' in p:
        tags.append('vonix')
    if 'gradle.properties' in markers or 'settings.gradle' in markers or 'pom.xml' in markers:
        category = 'minecraft/java-mod' if ('gradle.properties' in markers or 'settings.gradle' in markers) else 'java'
    elif 'Cargo.toml' in markers:
        category = 'rust-service'
    elif 'pyproject.toml' in markers:
        category = 'python-service'
    elif 'package.json' in markers:
        scripts = set(info.get('package_scripts') or [])
        if any((path / x).exists() for x in ['astro.config.mjs', 'astro.config.ts']):
            category = 'astro-frontend'
        elif any(s in scripts for s in ['dev', 'build', 'start']):
            category = 'node-web-service'
        else:
            category = 'node-project'
    elif 'docker-compose.yml' in markers or 'compose.yml' in markers:
        category = 'compose-stack'
    else:
        category = 'workspace'
    if 'mcp' in name:
        tags.append('mcp')
    if path.is_relative_to(Path('/var/www')) if hasattr(path, 'is_relative_to') else str(path).startswith('/var/www/'):
        tags.append('live-web')
    if reference_only:
        category = 'reference-source'
    return category, sorted(set(tags)), reference_only


def discover() -> list[dict[str, Any]]:
    repos: dict[str, dict[str, Any]] = {}
    marker_dirs: dict[str, Path] = {}
    for root in ROOTS:
        if not root.exists():
            continue
        for dirpath, dirnames, filenames in os.walk(root):
            p = Path(dirpath)
            if p.name == '.nvm':
                dirnames[:] = []
                continue
            has_git = '.git' in dirnames or (p / '.git').is_file()
            dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS and not d.endswith('.egg-info')]
            marker_hits = [m for m in MARKERS if (p / m).exists()]
            if has_git:
                rp = str(p.resolve())
                dirty = git(p, ['status', '--porcelain'])
                info = safe_manifest_info(p)
                remote = git(p, ['remote', 'get-url', 'origin'])
                category, tags, reference_only = classify(p, marker_hits, remote, info)
                repos[rp] = {
                    'path': rp, 'name': p.name, 'kind': 'git', 'remote': remote,
                    'branch': git(p, ['branch', '--show-current']),
                    'head': git(p, ['rev-parse', '--short', 'HEAD']),
                    'dirty_lines': len([x for x in dirty.splitlines() if x]),
                    'last': git(p, ['log', '-1', '--format=%ad %h %s', '--date=short']),
                    'markers': marker_hits, 'has_agents': (p / 'AGENTS.md').exists(),
                    'has_claude': (p / 'CLAUDE.md').exists(), 'category': category,
                    'tags': tags, 'reference_only': reference_only, 'info': info,
                }
            elif marker_hits:
                marker_dirs[str(p.resolve())] = p
    repo_paths = [Path(r) for r in repos]
    root_children = {str(c.resolve()) for root in ROOTS if root.exists() for c in root.iterdir() if c.is_dir()}
    for rp, p in marker_dirs.items():
        if any(is_under(p, r) and p.resolve() != r.resolve() for r in repo_paths):
            continue
        marker_hits = [m for m in MARKERS if (p / m).exists()]
        if not (any((p / m).exists() for m in STRONG_MARKERS) or str(p.resolve()) in root_children):
            continue
        info = safe_manifest_info(p)
        category, tags, reference_only = classify(p, marker_hits, '', info)
        repos[rp] = {
            'path': rp, 'name': p.name, 'kind': 'dir', 'remote': '', 'branch': '', 'head': '',
            'dirty_lines': None, 'last': '', 'markers': marker_hits,
            'has_agents': (p / 'AGENTS.md').exists(), 'has_claude': (p / 'CLAUDE.md').exists(),
            'category': category, 'tags': tags, 'reference_only': reference_only, 'info': info,
        }
    return sorted(repos.values(), key=lambda r: r['path'])


def agent_text(ws: dict[str, Any]) -> str:
    commands = ['Inspect manifests and README before running commands.']
    markers = set(ws['markers'])
    scripts = set((ws.get('info') or {}).get('package_scripts') or [])
    if 'package.json' in markers:
        pm = 'pnpm' if (Path(ws['path']) / 'pnpm-lock.yaml').exists() else 'npm'
        commands = [f'{pm} run {s}' for s in ['build', 'test', 'lint', 'typecheck'] if s in scripts] or [f'{pm} install  # then inspect package.json scripts']
    elif 'Cargo.toml' in markers:
        commands = ['cargo test', 'cargo build --release']
    elif 'pyproject.toml' in markers:
        commands = ['uv run pytest  # if tests exist', 'uv run ruff check .  # if configured']
    elif 'gradle.properties' in markers or 'settings.gradle' in markers:
        commands = ['chmod +x ./gradlew || true', './gradlew build -x test  # prefer project-documented scoped profiles when present']
    command_block = '\n'.join(f'- `{c}`' for c in commands)
    return f'''# AGENTS.md — workspace guide for {ws['name']}
