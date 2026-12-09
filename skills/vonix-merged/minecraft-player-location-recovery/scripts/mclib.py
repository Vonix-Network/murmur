#!/usr/bin/env python3
"""Shared helpers for the two MC player-location CLI tools.

Used by:
  get_spawn_location.py   — read a server's world spawn
  set_player_location.py  — write one player's Pos/Dimension

Nothing here is meant to be run directly.
"""
import glob
import gzip
import hashlib
import io
import json
import os
import re
import ssl
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import uuid as UUID

ENV_PATH = os.path.expanduser('~/.hermes/profiles/oro/.env')
UA = 'vonix-pterodactyl-mcp/1.0'
VENV = os.path.expanduser('~/.hermes/profiles/oro/cache/venvs/mcnbt')
SCRATCH = os.path.expanduser('~/.hermes/profiles/oro/cache/scratch/mpe')

PANELS = [
    ('tgh', 'PTERODACTYL_PANEL_URL', 'PTERODACTYL_CLIENT_API_KEY'),
    ('kinetic', 'PTERODACTYL_KINETIC_PANEL_URL', 'PTERODACTYL_KINETIC_CLIENT_API_KEY'),
    ('kinetic', 'KINETIC_PANEL_URL', 'PTERODACTYL_KINETIC_CLIENT_API_KEY'),
]


# --------------------------------------------------------------- bootstrap --
def ensure_nbtlib():
    """Re-exec this script inside a cached venv when nbtlib is unavailable."""
    try:
        import nbtlib  # noqa: F401
        return
    except ImportError:
        pass
    if os.environ.get('MPE_BOOTSTRAPPED'):
        sys.exit('BLOCKED: nbtlib unavailable even after bootstrap')
    uv = (glob.glob(os.path.expanduser('~/.hermes/tools/uv-*/uv')) or [None])[0]
    base = (glob.glob(os.path.expanduser('~/.hermes/tools/python-3.14*/bin/python3')) or [None])[0]
    if not uv or not base:
        sys.exit('BLOCKED: no uv/python toolchain available to bootstrap nbtlib')
    py = os.path.join(VENV, 'bin', 'python')
    if not os.path.exists(py):
        os.makedirs(os.path.dirname(VENV), exist_ok=True)
        os.system(f'{uv} venv -q {VENV} --python {base}')
        os.system(f'{uv} pip install -q --python {py} nbtlib')
    os.environ['MPE_BOOTSTRAPPED'] = '1'
    script = sys.argv[0]
    if not os.path.isfile(script):
        sys.exit('BLOCKED: nbtlib missing and this entry point is not a file (run the .py from disk)')
    os.execv(py, [py, os.path.abspath(script)] + sys.argv[1:])


# --------------------------------------------------------------------- env --
def load_env(path=ENV_PATH):
    env = {}
    if not os.path.exists(path):
        return env
    for line in open(path, encoding='utf-8', errors='replace'):
        line = line.strip()
        if not line or line.startswith('#') or '=' not in line:
            continue
        k, v = line.split('=', 1)
        env[k] = v.strip().strip('"').strip("'")
    return env


class Panel:
    def __init__(self, name, base, key):
        self.name, self.base, self.key = name, base.rstrip('/'), key
        self.ctx = ssl.create_default_context()

    def _req(self, path, method='GET', payload=None):
        h = {'Authorization': 'Bearer ' + self.key, 'Accept': 'application/json', 'User-Agent': UA}
        data = json.dumps(payload).encode() if payload is not None else None
        if data is not None:
            h['Content-Type'] = 'application/json'
        return urllib.request.urlopen(
            urllib.request.Request(self.base + path, data=data, method=method, headers=h),
            timeout=180, context=self.ctx)

    def getj(self, path):
        return json.load(self._req(path))

    def servers(self):
        return [o['attributes'] for o in self.getj('/api/client')['data']]

    def command(self, sid, cmd):
        return self._req(f'/api/client/servers/{sid}/command', 'POST', {'command': cmd}).status

    def rename(self, sid, root, pairs):
        return self._req(f'/api/client/servers/{sid}/files/rename', 'PUT',
                         {'root': root, 'files': [{'from': a, 'to': b} for a, b in pairs]}).status

    def ls(self, sid, d):
        return {o['attributes']['name']: o['attributes'] for o in
                self.getj(f'/api/client/servers/{sid}/files/list?directory=' + urllib.parse.quote(d, safe=''))['data']}

    def download(self, sid, path):
        j = self.getj(f'/api/client/servers/{sid}/files/download?file=' + urllib.parse.quote(path, safe=''))
        return urllib.request.urlopen(
            urllib.request.Request(j['attributes']['url'], headers={'User-Agent': UA}),
            timeout=300, context=self.ctx).read()

    def upload(self, sid, local, remote_name, directory):
        url = self.getj(f'/api/client/servers/{sid}/files/upload')['attributes']['url']
        url += '&directory=' + urllib.parse.quote(directory, safe='')
        payload = open(local, 'rb').read()
        b = '----mpe' + UUID.uuid4().hex
        head = (f'--{b}\r\nContent-Disposition: form-data; name="files"; filename="{remote_name}"\r\n'
                f'Content-Type: application/octet-stream\r\n\r\n').encode()
        body = head + payload + f'\r\n--{b}--\r\n'.encode()
        return urllib.request.urlopen(urllib.request.Request(
            url, data=body, method='POST',
            headers={'Content-Type': 'multipart/form-data; boundary=' + b, 'User-Agent': UA}),
            timeout=600, context=self.ctx).status


def panels_from_env(only=None):
    env = load_env()
    out, seen = [], set()
    for name, uk, kk in PANELS:
        if only and name != only:
            continue
        if uk in env and kk in env and env[uk].startswith('http'):
            p = Panel(name, env[uk], env[kk])
            sig = (p.base, p.key[:12])
            if sig not in seen:
                seen.add(sig)
                out.append(p)
    if not out:
        sys.exit('BLOCKED: no panel credentials found in ' + ENV_PATH)
    return out


def resolve_server(panels, sid=None, want=None):
    if sid:
        for p in panels:
            try:
                return p, p.getj(f'/api/client/servers/{sid}')['attributes']
            except urllib.error.HTTPError as e:
                if e.code != 404:
                    raise
    if want:
        hits = [(p, a) for p in panels for a in p.servers() if want.lower() in (a['name'] or '').lower()]
        if len(hits) == 1:
            return hits[0]
        if len(hits) > 1:
            sys.exit('STOP: server name "%s" matches %d: %s' % (
                want, len(hits), ', '.join(f"{a['name']}({a['identifier']})" for _, a in hits)))
    sys.exit('STOP: cannot resolve server (pass --server <identifier>)')


# -------------------------------------------------------------- mc helpers --
def _tail(panel, sid):
    try:
        return [re.sub(r'\x1b\[[0-9;]*m', '', l) for l in
                panel.download(sid, '/logs/latest.log').decode('utf-8', 'replace').splitlines()]
    except Exception:
        return []


def _stamp(line):
    m = re.search(r'\[(\d{2}[A-Za-z]{3}\d{4} \d{2}:\d{2}:\d{2})', line)
    if not m:
        return None
    try:
        return time.mktime(time.strptime(m.group(1), '%d%b%Y %H:%M:%S'))
    except Exception:
        return None


def roster(panel, sid, max_age=180):
    """(names, raw list line) from the freshest `list` we can obtain."""
    log = _tail(panel, sid)
    idx = None
    for i, l in enumerate(log):
        if 'players online' in l:
            idx = i
    if idx is not None:
        ref = next((s for s in (_stamp(l) for l in reversed(log)) if s), None)
        if ref is not None and abs(ref - (_stamp(log[idx]) or ref)) <= max_age:
            return _parse_list(log[idx]), log[idx]
    panel.command(sid, 'list')
    time.sleep(5)
    log = _tail(panel, sid)
    lines = [l for l in log if 'players online' in l]
    return (_parse_list(lines[-1]) if lines else None), (lines[-1] if lines else None)


def _parse_list(line):
    m = re.search(r'players online:?\s*(.*)$', line)
    return [n.strip() for n in (m.group(1).split(',') if m and m.group(1).strip() else [])]


def world_spawn(panel, sid, workdir=SCRATCH):
    """Read /world/level.dat -> (x, y, z), DataVersion, spawnRadius."""
    os.makedirs(workdir, exist_ok=True)
    import nbtlib
    path = os.path.join(workdir, 'level.dat')
    open(path, 'wb').write(panel.download(sid, '/world/level.dat'))
    d = nbtlib.load(path)['Data']
    rules = d.get('GameRules') or {}
    return ((int(d['SpawnX']), int(d['SpawnY']), int(d['SpawnZ'])),
            int(d['DataVersion']),
            int(str(rules.get('spawnRadius', 10))) if 'spawnRadius' in rules else 10)


def resolve_uuid(panel, sid, ident):
    """Map an in-game name to a UUID via /usercache.json. UUIDs pass through."""
    ident = ident.strip()
    if re.fullmatch(r'[0-9a-fA-F]{32}', ident):
        return str(UUID.UUID(ident))
    if re.fullmatch(r'[0-9a-fA-F-]{36}', ident):
        return str(UUID.UUID(ident))
    cache = panel.download(sid, '/usercache.json').decode('utf-8', 'replace')
    for entry in re.findall(r'\{[^}]*\}', cache):
        m = re.search(r'"name":\s*"([^"]+)"', entry)
        u = re.search(r'"uuid":\s*"([0-9a-fA-F-]+)"', entry)
        if m and u and m.group(1).lower() == ident.lower():
            return str(UUID.UUID(u.group(1)))
    return None


def patch_dat(path_in, path_out, pos, dim, revive=True):
    """Rewrite Pos/Dimension (+ revive a dead record). Returns a report dict."""
    import nbtlib
    from nbtlib.tag import Double, String, Float, Short, Byte, List as NList

    f = nbtlib.load(path_in)
    buf = io.BytesIO(); f.write(buf, byteorder=f.byteorder)
    if buf.getvalue() != gzip.decompress(open(path_in, 'rb').read()):
        raise SystemExit('FAIL: NBT serializer is not transparent for this record; refusing to edit')

    before = {k: str(f[k]) for k in f.keys()}
    uid = UUID.UUID(bytes=b''.join(int(i).to_bytes(4, 'big', signed=True) for i in f['UUID']))
    was = dict(dim=str(f['Dimension']), pos=[float(v) for v in f['Pos']],
               health=float(f['Health']), death_time=int(f.get('DeathTime', 0)))

    f['Pos'] = NList[Double]([Double(float(pos[0])), Double(float(pos[1])), Double(float(pos[2]))])
    f['Dimension'] = String(dim)

    dead = float(f['Health']) <= 0.0 or int(f.get('DeathTime', 0)) > 0
    was['was_dead'] = dead
    if revive and dead:
        max_hp = next((float(a['Base']) for a in f['Attributes']
                       if str(a['Name']) == 'minecraft:generic.max_health'), 20.0)
        f['Health'] = Float(max_hp)
        f['DeathTime'] = Short(0)
        f['HurtTime'] = Short(0)
        f['FallDistance'] = Float(0.0)
        f['Motion'] = NList[Double]([Double(0.0), Double(0.0), Double(0.0)])
        f['OnGround'] = Byte(1)
        was['revived_to'] = max_hp

    b = io.BytesIO(); f.write(b, byteorder=f.byteorder)
    os.makedirs(os.path.dirname(os.path.abspath(path_out)), exist_ok=True)
    with open(path_out, 'wb') as fh:
        with gzip.GzipFile(filename='', fileobj=fh, mode='wb', mtime=0, compresslevel=9) as gz:
            gz.write(b.getvalue())

    chk = nbtlib.load(path_out)
    added, dropped = set(chk.keys()) - set(before), set(before) - set(chk.keys())
    if added or dropped:
        raise SystemExit('FAIL: key set changed (+%s / -%s)' % (sorted(added), sorted(dropped)))

    return dict(uuid=str(uid), changed=[k for k in before if before[k] != str(chk[k])],
                was=was, keys=len(chk), inventory=len(chk['Inventory']),
                ender=len(chk['EnderItems']),
                sha=hashlib.sha256(open(path_out, 'rb').read()).hexdigest(),
                size=os.path.getsize(path_out))


def write_upload_verify(panel, sid, uid, candidate, sha, size,
                        datadir='/world/playerdata', verify=True):
    """Upload under a temp name, gate on size+sha, rename into place.

    The live file is first renamed to a reversible <uuid>.dat.pre-hermes-<ts>
    backup, which doubles as the rollback. Returns (ok, backup_name).
    """
    remote = '%s/%s.dat' % (datadir, uid)
    ts = time.strftime('%Y%m%dT%H%M%SZ', time.gmtime())
    backup = '%s.dat.pre-hermes-%s' % (uid, ts)
    tmp = 'mpe-upload-%s.dat' % uid

    panel.upload(sid, candidate, tmp, datadir)
    got = panel.ls(sid, datadir).get(tmp, {}).get('size')
    if got != size:
        return (False, None, 'BLOCKED: upload landed at %s bytes, expected %s — live file untouched' % (got, size))
    if verify and hashlib.sha256(panel.download(sid, datadir + '/' + tmp)).hexdigest() != sha:
        return (False, None, 'BLOCKED: staged upload hash mismatch — live file untouched')

    panel.rename(sid, datadir, [(uid + '.dat', backup)])
    panel.rename(sid, datadir, [(tmp, uid + '.dat')])

    if not verify:
        return (True, backup, 'verify skipped')
    final = hashlib.sha256(panel.download(sid, remote)).hexdigest()
    if final != sha:
        return (False, backup, 'BLOCKED: final hash mismatch; rollback by renaming %s back' % backup)
    return (True, backup, 'size+sha verified')
