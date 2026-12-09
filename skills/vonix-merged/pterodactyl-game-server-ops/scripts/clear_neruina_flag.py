#!/usr/bin/env python3
"""
clear_neruina_flag.py — clear the `neruina$errored=1` NBT flag on a player file.

Usage:
    # Server MUST be stopped first.
    source /tmp/nbtfix/bin/activate     # nbtlib venv (see references doc)
    python3 clear_neruina_flag.py <sid> <uuid> [--teleport-spawn]

Backs up the original locally AND server-side (uploads .bak.<ts>),
then uploads the cleared file. Verifies via re-list.

Env required: PTERODACTYL_PANEL_URL, PTERODACTYL_CLIENT_API_KEY
"""
import os, sys, time, json, argparse, urllib.request, urllib.parse, subprocess

def panel_get(path, sid):
    PANEL = os.environ['PTERODACTYL_PANEL_URL']
    KEY = os.environ['PTERODACTYL_CLIENT_API_KEY']
    H = {'Authorization': f'Bearer {KEY}', 'Accept': 'application/json',
         'User-Agent': 'Mozilla/5.0'}
    r = urllib.request.Request(f'{PANEL}/api/client/servers/{sid}{path}', headers=H)
    return json.loads(urllib.request.urlopen(r, timeout=30).read())

def fresh_upload_url(sid):
    return panel_get('/files/upload', sid)['attributes']['url']

def download_signed(sid, path):
    url = panel_get(f'/files/download?file={urllib.parse.quote(path)}', sid)['attributes']['url']
    return urllib.request.urlopen(
        urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'}),
        timeout=60).read()

def verify_server_state(sid):
    s = panel_get('/resources', sid)['attributes']['current_state']
    if s != 'offline':
        sys.exit(f'[ABORT] Server state is {s!r}, must be offline. Stop the server first.')

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('sid')
    ap.add_argument('uuid')
    ap.add_argument('--teleport-spawn', action='store_true',
                    help='Also teleport Pos to overworld spawn (read from level.dat).')
    args = ap.parse_args()

    import nbtlib
    from nbtlib.tag import Byte, Double, Float, String, List

    verify_server_state(args.sid)

    pd_remote = f'/world/playerdata/{args.uuid}.dat'
    print(f'[1/6] Downloading {pd_remote} …')
    data = download_signed(args.sid, pd_remote)
    ts = time.strftime('%Y%m%d-%H%M%S')
    local_bak = f'/tmp/{args.uuid}.dat.bak.{ts}'
    open(local_bak, 'wb').write(data)
    print(f'      local backup: {local_bak} ({len(data)} bytes)')

    print(f'[2/6] Reading NBT …')
    n = nbtlib.load(local_bak)
    flag = int(n['neruina$errored']) if 'neruina$errored' in n else None
    print(f'      neruina$errored BEFORE: {flag}')
    if flag != 1:
        print('[WARN] Flag is not 1 — fix may be unnecessary. Continuing anyway.')

    print(f'[3/6] Clearing flag and defensive resets …')
    n['neruina$errored'] = Byte(0)
    n['Motion'] = List[Double]([Double(0.0), Double(0.0), Double(0.0)])
    n['FallDistance'] = Float(0.0)

    if args.teleport_spawn:
        print(f'[3a]  Reading level.dat for spawn …')
        level_data = download_signed(args.sid, '/world/level.dat')
        open('/tmp/level.dat', 'wb').write(level_data)
        ld = nbtlib.load('/tmp/level.dat')['Data']
        sx, sy, sz = int(ld['SpawnX']), int(ld['SpawnY']), int(ld['SpawnZ'])
        print(f'      teleporting to ({sx+0.5}, {sy+1}, {sz+0.5}) overworld')
        n['Pos'] = List[Double]([Double(sx + 0.5), Double(sy + 1), Double(sz + 0.5)])
        n['Rotation'] = List[Float]([Float(0.0), Float(0.0)])
        n['Dimension'] = String('minecraft:overworld')

    out_local = f'/tmp/{args.uuid}.dat.cleared'
    n.save(out_local)
    m = nbtlib.load(out_local)
    print(f'      neruina$errored AFTER : {int(m["neruina$errored"])}')

    print(f'[4/6] Uploading server-side backup …')
    bak_name = f'{args.uuid}.dat.bak.neruina-clear-{ts}'
    url = fresh_upload_url(args.sid)
    rc = subprocess.run(
        ['curl', '-sS', '-X', 'POST', f'{url}&directory=%2Fworld%2Fplayerdata',
         '-F', f'files=@{local_bak};filename={bak_name}',
         '-w', 'HTTP %{http_code}\n'],
        capture_output=True, text=True)
    print(f'      {rc.stdout.strip()}')

    print(f'[5/6] Uploading cleared file …')
    url = fresh_upload_url(args.sid)
    rc = subprocess.run(
        ['curl', '-sS', '-X', 'POST', f'{url}&directory=%2Fworld%2Fplayerdata',
         '-F', f'files=@{out_local};filename={args.uuid}.dat',
         '-w', 'HTTP %{http_code}\n'],
        capture_output=True, text=True)
    print(f'      {rc.stdout.strip()}')

    print(f'[6/6] Verifying …')
    listing = panel_get(f'/files/list?directory={urllib.parse.quote("/world/playerdata")}', args.sid)
    found_bak = found_dat = False
    for f in listing['data']:
        a = f['attributes']
        if a['name'] == bak_name:
            found_bak = True
            print(f'      ✓ backup: {a["name"]} ({a["size"]} bytes)')
        if a['name'] == f'{args.uuid}.dat':
            found_dat = True
            print(f'      ✓ cleared: {a["name"]} ({a["size"]} bytes, mtime {a["modified_at"]})')
    if not (found_bak and found_dat):
        sys.exit('[FAIL] verification failed — re-list did not find both files')
    print('[DONE] Now start the server and tell the player to rejoin.')

if __name__ == '__main__':
    main()
