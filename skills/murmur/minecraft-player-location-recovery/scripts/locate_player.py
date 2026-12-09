#!/usr/bin/env python3
"""Read-only player location probe over the Pterodactyl console websocket.

Sends ONLY read commands (`list`, `data get entity ...`). It has no write path:
no teleport, no spawnpoint, no gamemode, no kick. Mutations are a separate,
explicitly authorized procedure (see SKILL.md).

Usage:
    locate_player.py --server 9d78d4e1 --player Nanachih
    locate_player.py --server 9d78d4e1 --player 0c613bf7-aae6-4f1c-a6e6-a225f10b0dbe --json
    locate_player.py --server 58bc95ef --panel kinetic --player Foo

Exit codes: 0 = data read, 3 = player not found / invalid name, 2 = transport/auth failure.

Env: PTERODACTYL_PANEL_URL + PTERODACTYL_CLIENT_API_KEY          (panel 'tgh')
     PTERODACTYL_KINETIC_PANEL_URL + PTERODACTYL_KINETIC_CLIENT_API_KEY (panel 'kinetic')
Default env path: ~/.hermes/profiles/oro/.env
"""
import argparse
import json
import os
import re
import ssl
import sys
import time
import urllib.error
import urllib.request

UA = ('Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 '
      '(KHTML, like Gecko) Chrome/124.0 Safari/537.36')
ANSI = re.compile(r'\x1b\[[0-9;]*m')
FIELDS = ['Pos', 'Dimension', 'SpawnX', 'SpawnY', 'SpawnZ', 'SpawnDimension',
          'LastDeathLocation', 'Health', 'XpLevel', 'playerGameType']


def load_env(path):
    d = {}
    with open(os.path.expanduser(path)) as fh:
        for line in fh:
            line = line.strip()
            if not line or line.startswith('#') or '=' not in line:
                continue
            k, v = line.split('=', 1)
            d[k.strip()] = v.strip().strip('"').strip("'")
    return d


def credentials(env, panel):
    if panel == 'tgh':
        return env['PTERODACTYL_PANEL_URL'].rstrip('/'), env['PTERODACTYL_CLIENT_API_KEY']
    return env['PTERODACTYL_KINETIC_PANEL_URL'].rstrip('/'), env['PTERODACTYL_KINETIC_CLIENT_API_KEY']


def api(panel_url, key, path, timeout=45):
    req = urllib.request.Request(panel_url + path)
    req.add_header('Authorization', 'Bearer ' + key)
    req.add_header('Accept', 'application/json')
    req.add_header('User-Agent', UA)   # kineticpanel.net returns 403 error-1010 without it
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return resp.status, json.loads(resp.read() or b'null')
    except urllib.error.HTTPError as ex:
        return ex.code, ex.read().decode('utf-8', 'replace')[:400]


def console(panel_url, key, sid, commands, settle=1.6, tail=3.0):
    """Open the console websocket, run read commands, return ANSI-stripped output lines."""
    try:
        import websocket  # websocket-client
    except ImportError:
        raise SystemExit('BLOCKED: websocket-client not installed for this interpreter')

    st, out = api(panel_url, key, f'/api/client/servers/{sid}/websocket')
    if st != 200:
        raise SystemExit(f'BLOCKED: websocket route HTTP {st}: {out}')

    ws = websocket.create_connection(out['data']['socket'], origin=panel_url, timeout=45,
                                     sslopt={'cert_reqs': ssl.CERT_NONE})
    token = out['data']['token']
    ws.send(json.dumps({'event': 'auth', 'args': [token]}))
    lines, authed = [], False

    def pump(seconds):
        nonlocal authed
        end = time.time() + seconds
        while time.time() < end:
            try:
                raw = ws.recv()
            except Exception:
                return
            try:
                msg = json.loads(raw)
            except Exception:
                continue
            ev = msg.get('event')
            if ev == 'auth success':
                authed = True
            elif ev == 'console output':
                lines.append(ANSI.sub('', ''.join(msg.get('args', []))))
            elif ev == 'token expiring':
                ws.send(json.dumps({'event': 'auth', 'args': [token]}))

    pump(3.0)
    if not authed:
        ws.close()
        raise SystemExit('BLOCKED: console auth failed')
    for cmd in commands:
        ws.send(json.dumps({'event': 'send command', 'args': [cmd]}))
        pump(settle)
    pump(tail)
    ws.close()
    return lines


def answer_for(lines, player, field):
    """Value for one `data get entity <player> <field>` reply.

    The console echoes the command, then prints the answer, so anchoring on the echo
    keeps each field's value unambiguous even though every reply shares one prefix.
    """
    pat = re.compile(re.escape(player) + r' has the following entity data: (.+)$')
    echo = f'data get entity {player} {field}'
    start = None
    for i, line in enumerate(lines):
        if line.strip() == echo or line.strip().endswith(echo):
            start = i
            break
    for line in lines[(start or 0):]:
        m = pat.search(line)
        if m:
            return m.group(1).strip()
    return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--server', required=True, help='Pterodactyl server identifier')
    ap.add_argument('--player', required=True, help='exact in-game name or dashed UUID')
    ap.add_argument('--panel', default='tgh', choices=['tgh', 'kinetic'])
    ap.add_argument('--env', default='~/.hermes/profiles/oro/.env')
    ap.add_argument('--json', action='store_true')
    a = ap.parse_args()

    env = load_env(a.env)
    panel_url, key = credentials(env, a.panel)

    cmds = ['list'] + [f'data get entity {a.player} {f}' for f in FIELDS]
    lines = console(panel_url, key, a.server, cmds)
    joined = '\n'.join(lines)

    roster, online_reply = [], None
    for line in lines:
        if 'players online' in line:
            online_reply = line.split(']: ')[-1].strip()
            m = re.search(r'players online[:.]\s*(.*)$', online_reply)
            if m and m.group(1).strip():
                roster = [p.strip() for p in m.group(1).split(',') if p.strip()]

    invalid_name = 'Invalid name or UUID' in joined
    not_found = 'No entity was found' in joined
    on_roster = a.player.lower() in [r.lower() for r in roster]
    values = {f: answer_for(lines, a.player, f) for f in FIELDS}
    found = not invalid_name and not not_found and any(v is not None for v in values.values())

    result = {
        'server': a.server, 'panel': a.panel, 'player': a.player,
        'found': found, 'on_roster': on_roster,
        'invalid_name': invalid_name, 'not_found': not_found,
        'players_online': roster, 'online_reply': online_reply,
        'fields': values,
    }

    if a.json:
        print(json.dumps(result, indent=1))
    else:
        print(f"server {a.server} ({a.panel})  player {a.player}")
        print(f"on roster: {on_roster}   roster: {', '.join(roster) or '(empty)'}")
        if invalid_name:
            print('ERROR: invalid name or UUID — the account is not known to this server')
        elif not_found:
            print('NOT FOUND: no loaded entity (player offline, or never joined this server)')
        else:
            for f in FIELDS:
                print(f'  {f}: {values[f]}')
        if online_reply:
            print(f'  raw list reply: {online_reply}')

    if invalid_name or not_found:
        return 3
    return 0


if __name__ == '__main__':
    sys.exit(main())
