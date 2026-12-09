#!/usr/bin/env python3
"""Command 1 of 2 — read a Minecraft server's world spawn.

Prints the spawn coordinates plus the data a later move needs, and caches the
result so `set_player_location.py` can run without arguments.

Usage
  get_spawn_location.py --server 9d78d4e1
  get_spawn_location.py --server-name linggango
  get_spawn_location.py --server 9d78d4e1 --json

Output (plain):
  SERVER=tgh/9d78d4e1 "Linggango" node=ams01
  SPAWN=1317 66 3033   radius=10   dimension=minecraft:overworld   DataVersion=3465
"""
import argparse
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import mclib  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--server', help='server identifier (e.g. 9d78d4e1)')
    ap.add_argument('--server-name', help='match by display-name substring')
    ap.add_argument('--panel', choices=['tgh', 'kinetic'])
    ap.add_argument('--dim', default='minecraft:overworld', help='dimension to pair with the coords')
    ap.add_argument('--json', action='store_true')
    a = ap.parse_args()

    if not a.server and not a.server_name:
        ap.error('pass --server <identifier> or --server-name <text>')

    mclib.ensure_nbtlib()
    panel, attrs = mclib.resolve_server(mclib.panels_from_env(a.panel), a.server, a.server_name)
    sid = attrs['identifier']

    (x, y, z), dv, radius = mclib.world_spawn(panel, sid)

    payload = dict(panel=panel.name, server=sid, name=attrs['name'], node=attrs.get('node'),
                   spawn=[x, y, z], radius=radius, dimension=a.dim, data_version=dv)
    os.makedirs(mclib.SCRATCH, exist_ok=True)
    with open(os.path.join(mclib.SCRATCH, 'spawn.json'), 'w') as fh:
        json.dump(payload, fh, indent=1)

    if a.json:
        print(json.dumps(payload, indent=1))
        return 0
    print('SERVER=%s/%s "%s" node=%s' % (panel.name, sid, attrs['name'], attrs.get('node')))
    print('SPAWN=%d %d %d   radius=%d   dimension=%s   DataVersion=%d'
          % (x, y, z, radius, a.dim, dv))
    print('CACHED %s/spawn.json' % mclib.SCRATCH)
    print('EFFECTS=NONE (read only)')
    return 0


if __name__ == '__main__':
    sys.exit(main())
