#!/usr/bin/env python3
"""Command 2 of 2 — set one Minecraft player's location in their playerdata .dat.

Destination defaults to the cached world spawn from `get_spawn_location.py`.
If no cache exists it reads spawn directly, so this command also works alone.

Safety built in (no flags needed):
  * refuses if the player is online — their live entity overwrites the file on relog;
  * revives a dead record (Health 0 / DeathTime > 0), which otherwise silently
    discards a Pos-only edit and respawns them at their bed;
  * renames the live .dat to <uuid>.dat.pre-hermes-<UTC> before the swap — that
    rename IS the backup and the rollback;
  * uploads under a temp name and gates on size+sha256 before promoting.

Usage
  set_player_location.py <player|uuid> --server 9d78d4e1
  set_player_location.py robin7_ --server 9d78d4e1 --pos 0 64 0
  set_player_location.py robin7_ --server 9d78d4e1 --dry-run
  set_player_location.py --file ./x.dat --pos 100 64 100     # offline, no server

Exit codes: 0 applied+verified | 3 player online or unknown name | 4 gate failed
"""
import argparse
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import mclib  # noqa: E402


def cached_spawn():
    p = os.path.join(mclib.SCRATCH, 'spawn.json')
    if not os.path.exists(p):
        return None
    try:
        return json.load(open(p))
    except Exception:
        return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('player', nargs='?', help='in-game name or UUID')
    ap.add_argument('--server', help='server identifier')
    ap.add_argument('--server-name', help='match by display-name substring')
    ap.add_argument('--panel', choices=['tgh', 'kinetic'])
    ap.add_argument('--pos', nargs=3, type=float, help='destination (default: world spawn)')
    ap.add_argument('--dim', help='dimension (default: cached spawn dimension, else overworld)')
    ap.add_argument('--file', help='offline mode: edit this local .dat, touch no server')
    ap.add_argument('--out-dir', default=mclib.SCRATCH)
    ap.add_argument('--no-revive', action='store_true', help='do not clear a dead state')
    ap.add_argument('--no-verify', action='store_true', help='skip the final size+sha read-back')
    ap.add_argument('--dry-run', action='store_true')
    ap.add_argument('--force-online', action='store_true')
    a = ap.parse_args()
    os.makedirs(a.out_dir, exist_ok=True)
    mclib.ensure_nbtlib()

    # ------------------------------------------------------ offline file mode
    if a.file:
        if not a.pos:
            ap.error('--pos X Y Z is required with --file (no server spawn to read)')
        src = os.path.abspath(a.file)
        out = os.path.join(a.out_dir, 'edited.dat')
        rep = mclib.patch_dat(src, out, a.pos, a.dim or 'minecraft:overworld',
                              revive=not a.no_revive)
        _report(rep, a.pos, a.dim or 'minecraft:overworld', out)
        print('EFFECTS=NONE (local file only)')
        return 0

    if not a.player:
        ap.error('player (name or uuid) is required unless --file is used')

    # ------------------------------------------------------------ live mode
    panels = mclib.panels_from_env(a.panel)
    panel, attrs = mclib.resolve_server(panels, a.server, a.server_name)
    sid = attrs['identifier']
    print('SERVER=%s/%s "%s" node=%s' % (panel.name, sid, attrs['name'], attrs.get('node')))

    # ---- roster gate
    names, line = mclib.roster(panel, sid)
    if names is None:
        print('  roster: UNVERIFIED (no list line) — continuing')
    else:
        print('  roster: %d online — %s' % (len(names), line.split('players online')[-1].lstrip(': ')))
        if a.player.lower() in [n.lower() for n in names] and not a.force_online:
            print('BLOCKED: %s is online. A playerdata write now is overwritten on relog.' % a.player)
            print('         Have them disconnect, then re-run. (--force-online overrides; not recommended)')
            return 3

    # ---- destination: explicit --pos, else cached spawn, else read spawn
    cache = cached_spawn()
    if a.pos:
        pos, dim, how = tuple(a.pos), (a.dim or 'minecraft:overworld'), '--pos override'
    elif cache and cache.get('server') == sid:
        pos, dim = tuple(cache['spawn']), (a.dim or cache['dimension'])
        how = 'cached spawn (%s/spawn.json)' % mclib.SCRATCH
    else:
        pos, dv, radius = mclib.world_spawn(panel, sid)
        dim = a.dim or 'minecraft:overworld'
        how = '/world/level.dat (radius %d)' % radius
    print('  dest : %s @ %s   [%s]' % (dim, list(pos), how))

    uid = mclib.resolve_uuid(panel, sid, a.player)
    if not uid:
        print('BLOCKED: "%s" not in /usercache.json — wrong name or never joined' % a.player)
        return 3
    print('  player: %s  (%s)' % (a.player, uid))

    live = panel.download(sid, '/world/playerdata/%s.dat' % uid)
    orig = os.path.join(a.out_dir, '%s.orig.dat' % uid)
    open(orig, 'wb').write(live)
    cand = os.path.join(a.out_dir, '%s.dat' % uid)
    rep = mclib.patch_dat(orig, cand, pos, dim, revive=not a.no_revive)

    _report(rep, pos, dim, cand)

    if a.dry_run:
        print('DRY-RUN: nothing written. Candidate at %s' % cand)
        print('EFFECTS=NOT_PERFORMED')
        return 0

    ok, backup, msg = mclib.write_upload_verify(panel, sid, uid, cand, rep['sha'], rep['size'],
                                                verify=not a.no_verify)
    print('  apply : %s' % msg)
    if not ok:
        return 4

    print('APPLIED: %s -> %s @ %s' % (uid, dim, list(pos)))
    print('  backup: /world/playerdata/%s' % backup)
    print('  rollback: rename that file back to %s.dat (player must be offline)' % uid)
    print('EFFECTS=EXACTLY_RECORDED playerdata=%s' % uid)
    return 0


def _report(rep, pos, dim, cand):
    w = rep['was']
    print('  was  : %s @ %s  (health %.1f, DeathTime %s)'
          % (w['dim'], w['pos'], w['health'], w['death_time']))
    revived = '  [revived to %.1f]' % w['revived_to'] if 'revived_to' in w else ''
    print('  now  : %s @ %s%s' % (dim, list(pos), revived))
    print('  changed: %s' % ', '.join(sorted(rep['changed'])))
    print('  cand : %dB  sha256=%s  keys=%d  inventory=%d'
          % (rep['size'], rep['sha'], rep['keys'], rep['inventory']))


if __name__ == '__main__':
    sys.exit(main())
