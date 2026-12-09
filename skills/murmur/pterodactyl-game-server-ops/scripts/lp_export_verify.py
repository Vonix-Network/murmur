#!/usr/bin/env python3
"""lp_export_verify.py — verify LuckPerms group storage on a running server.

The `lp <group> meta info` console echo STRIPS legacy `&` color codes before
printing, so it always looks like the prefix is uncolored even when the stored
value is correct. This script does an authoritative check by running
`lp export <file>` and inspecting the downloaded gzipped JSON.

Usage:
    PTERO_SID=<sid> ./lp_export_verify.py                      # servercheap panel
    ./lp_export_verify.py --sid <sid>                          # explicit
    ./lp_export_verify.py --sid <sid> --panel kineticpanel     # panel2

Env (read from process env or /root/.hermes/.env):
    PTERODACTYL_PANEL_URL           servercheap panel URL
    PTERODACTYL_CLIENT_API_KEY      servercheap client key
    PTERODACTYL_KINETIC_API_KEY     kineticpanel client key
"""
from __future__ import annotations
import argparse, gzip, json, os, sys, time, urllib.parse, urllib.request, urllib.error
from pathlib import Path

UA = 'Mozilla/5.0 Hermes lp-export-verify/1.0'
ENV_FILE = Path('/root/.hermes/.env')
GROUPS_OF_INTEREST = ('default', 'admin', 'owner')


def load_env():
    vals = {}
    if ENV_FILE.exists():
        for line in ENV_FILE.read_text(errors='ignore').splitlines():
            line = line.strip()
            if not line or line.startswith('#') or '=' not in line:
                continue
            k, v = line.split('=', 1)
            vals[k] = v.strip().strip('"').strip("'")
    for k in ('PTERODACTYL_PANEL_URL', 'PTERODACTYL_CLIENT_API_KEY', 'PTERODACTYL_KINETIC_API_KEY'):
        if k not in os.environ and k in vals:
            os.environ[k] = vals[k]


def panel_creds(panel: str) -> tuple[str, str]:
    if panel == 'servercheap':
        return os.environ['PTERODACTYL_PANEL_URL'].rstrip('/'), os.environ['PTERODACTYL_CLIENT_API_KEY']
    if panel == 'kineticpanel':
        return 'https://kineticpanel.net', os.environ['PTERODACTYL_KINETIC_API_KEY']
    raise SystemExit(f'unknown panel: {panel}')


def api(url_root: str, key: str, path: str, method: str = 'GET', data: dict | None = None,
        timeout: int = 30, raw: bool = False):
    body = None
    headers = {'Authorization': f'Bearer {key}', 'Accept': 'application/json', 'User-Agent': UA}
    if data is not None:
        body = json.dumps(data).encode()
        headers['Content-Type'] = 'application/json'
    req = urllib.request.Request(url_root + path, data=body, method=method, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            buf = r.read()
            return buf.decode('utf-8', 'replace') if raw else (json.loads(buf) if buf else {})
    except urllib.error.HTTPError as e:
        return {'_error': f'HTTP {e.code}', '_body': e.read().decode('utf-8', 'replace')[:300]}
    except Exception as e:
        return {'_error': f'{type(e).__name__}: {e}'}


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--sid', default=os.environ.get('PTERO_SID'), help='Pterodactyl short server id')
    ap.add_argument('--panel', default='servercheap', choices=['servercheap', 'kineticpanel'])
    ap.add_argument('--export-name', default='lp-verify.json.gz',
                    help='name passed to `lp export`; LP appends .json.gz again')
    ap.add_argument('--wait', type=float, default=6.0, help='seconds to wait for export to write')
    args = ap.parse_args()

    load_env()
    if not args.sid:
        raise SystemExit('sid required (via --sid or PTERO_SID)')

    url, key = panel_creds(args.panel)
    sid = args.sid

    # 1. Trigger the export.
    r = api(url, key, f'/api/client/servers/{sid}/command', method='POST',
            data={'command': f'lp export {args.export_name}'})
    if isinstance(r, dict) and '_error' in r:
        raise SystemExit(f'send export failed: {r}')
    time.sleep(args.wait)

    # 2. Discover the file — LP appends its own .json.gz so the real name is
    #    lp-verify.json.gz.json.gz. Handle both spellings just in case a future
    #    LP version stops double-suffixing.
    listing = api(url, key, f'/api/client/servers/{sid}/files/list?directory='
                            + urllib.parse.quote('/config/luckperms'))
    if '_error' in listing:
        raise SystemExit(f'listing failed: {listing}')
    candidates = []
    for item in listing.get('data', []):
        a = item['attributes']
        if a.get('is_file') and args.export_name.split('.')[0] in a['name']:
            candidates.append(a['name'])
    candidates.sort(key=len, reverse=True)  # prefer the LP-suffixed one
    if not candidates:
        raise SystemExit('no export file found in /config/luckperms; server may not have flushed yet')
    fname = candidates[0]

    # 3. Fetch via signed download URL — /files/contents 400s on gzip.
    dl = api(url, key, f'/api/client/servers/{sid}/files/download?file='
                       + urllib.parse.quote(f'/config/luckperms/{fname}'))
    if '_error' in dl:
        raise SystemExit(f'signed url failed: {dl}')
    signed = dl['attributes']['url']
    try:
        req = urllib.request.Request(signed, headers={'User-Agent': UA})
        raw = urllib.request.urlopen(req, timeout=45).read()
    except Exception as e:
        raise SystemExit(f'download failed: {e}')

    try:
        data = json.loads(gzip.decompress(raw))
    except Exception as e:
        raise SystemExit(f'gzip/json decode failed: {e} (size={len(raw)})')

    # 4. Print stored nodes for the groups of interest — this is what actually
    #    exists on disk, regardless of what `meta info` echoed.
    groups = data.get('groups', {})
    out = {}
    for g in GROUPS_OF_INTEREST:
        block = groups.get(g)
        if block is None:
            out[g] = {'present': False}
            continue
        summary = {'present': True, 'display_name': None, 'weight': None,
                   'prefix': [], 'parents': []}
        for node in block.get('nodes', []):
            k = node.get('key', '')
            if node.get('type') == 'display_name':
                summary['display_name'] = k.removeprefix('displayname.')
            elif node.get('type') == 'weight':
                summary['weight'] = k.removeprefix('weight.')
            elif node.get('type') == 'prefix':
                summary['prefix'].append(k[len('prefix.'):] if k.startswith('prefix.') else k)
            elif node.get('type') == 'inheritance':
                summary['parents'].append(k.removeprefix('group.'))
        out[g] = summary

    print(json.dumps({
        'sid': sid, 'panel': args.panel, 'export_file': fname,
        'groups': out,
    }, indent=2))


if __name__ == '__main__':
    main()
