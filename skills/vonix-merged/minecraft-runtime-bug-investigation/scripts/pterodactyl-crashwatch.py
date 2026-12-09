#!/usr/bin/env python3
"""Unattended crash watch for a Pterodactyl-hosted Minecraft server.

Polls the client API every 10 s, records a memory/CPU/uptime trend, detects kills and
restarts, and on a kill downloads the just-rotated session log plus debug log into a
timestamped evidence directory. Also snapshots latest.log every 5 minutes so a pre-crash
tail exists even if the provider's log rotation is unreliable.

Run detached (background process, persist_on_release) for the length of an investigation.

Environment:
  PTERODACTYL_PANEL_URL       e.g. https://panel.example.com   (required)
  PTERODACTYL_CLIENT_API_KEY  client API key                  (required)
  PTERO_SERVER_ID             short server id                  (required)
  PTERO_OUTDIR                work dir (default: ./crashwatch)
  PTERO_SPAM_REGEX            lines to ignore in summaries (default: none)

Outputs: mem_watch.csv, journal.txt, events/<ts>-kill/, snaps/
"""
import gzip
import json
import os
import re
import time
import urllib.parse
import urllib.request

BASE = os.environ['PTERODACTYL_PANEL_URL'].rstrip('/')
KEY = os.environ['PTERODACTYL_CLIENT_API_KEY']
SID = os.environ['PTERO_SERVER_ID']
OUTDIR = os.environ.get('PTERO_OUTDIR', 'crashwatch')
SPAM = re.compile(os.environ.get('PTERO_SPAM_REGEX', r'$^'))
UA = 'curl/8.5.0'  # Cloudflare in front of panels 403s python-urllib's default UA

CSV = os.path.join(OUTDIR, 'mem_watch.csv')
JOURNAL = os.path.join(OUTDIR, 'journal.txt')
EVENTS = os.path.join(OUTDIR, 'events')
SNAPS = os.path.join(OUTDIR, 'snaps')
for d in (OUTDIR, EVENTS, SNAPS):
    os.makedirs(d, exist_ok=True)


def log(msg):
    line = '%s %s' % (time.strftime('%F %T'), msg)
    with open(JOURNAL, 'a', buffering=1, encoding='utf-8') as f:
        f.write(line + '\n')
    print(line, flush=True)


def api(path, timeout=25):
    req = urllib.request.Request(BASE + path, headers={
        'Authorization': 'Bearer ' + KEY, 'Accept': 'application/json', 'User-Agent': UA})
    return json.load(urllib.request.urlopen(req, timeout=timeout))


def resources():
    a = api('/api/client/servers/%s/resources' % SID)['attributes']
    r = a['resources']
    return a['current_state'], r['memory_bytes'] / 1024 ** 3, r['cpu_absolute'], r['uptime'] // 1000


def listdir(path):
    return api('/api/client/servers/%s/files/list?directory=%s'
               % (SID, urllib.parse.quote(path)))['data']


def download(remote, local, timeout=180):
    url = api('/api/client/servers/%s/files/download?file=%s'
              % (SID, urllib.parse.quote(remote)))['attributes']['url']
    req = urllib.request.Request(url, headers={'User-Agent': UA})
    with urllib.request.urlopen(req, timeout=timeout) as resp, open(local, 'wb') as f:
        while True:
            chunk = resp.read(1 << 20)
            if not chunk:
                break
            f.write(chunk)
    return os.path.getsize(local)


def gunzip_to(src, dst):
    with gzip.open(src, 'rb') as fi, open(dst, 'wb') as fo:
        while True:
            c = fi.read(1 << 20)
            if not c:
                break
            fo.write(c)


def tail_summary(path):
    try:
        with open(path, 'r', encoding='utf-8', errors='replace') as f:
            lines = f.readlines()
    except OSError as e:
        return ['<unreadable: %s>' % e]
    keep = [l.rstrip('\n') for l in lines if not SPAM.search(l)]
    errs = [l for l in lines if re.search(r'\[(ERROR|FATAL)\]|Exception in thread|Caused by:', l)]
    out = ['file=%s lines=%d filtered=%d errors=%d'
           % (os.path.basename(path), len(lines), len(lines) - len(keep), len(errs))]
    out += ['--- last 15 unfiltered ---'] + [l[:400] for l in keep[-15:]]
    if errs:
        out += ['--- last 12 errors ---'] + [l.rstrip()[:400] for l in errs[-12:]]
    return out


def capture(evdir):
    notes = []
    try:
        files = listdir('/logs')
        ats = [f['attributes'] for f in files if f['attributes'].get('is_file')]
        sess = sorted([a for a in ats if re.match(r'^\d{4}-\d\d-\d\d-\d+\.log\.gz$', a['name'])],
                      key=lambda a: a['modified_at'])[-2:]
        dbg = sorted([a for a in ats if re.match(r'^debug-\d+\.log\.gz$', a['name'])],
                     key=lambda a: a['modified_at'])[-1:]
        for a in sess + dbg:
            local = os.path.join(evdir, a['name'])
            try:
                size = download('/logs/' + a['name'], local)
                plain = local[:-3]
                gunzip_to(local, plain)
                os.remove(local)
                notes.append('%s (%d B gz)' % (a['name'], size))
                notes += tail_summary(plain)
            except Exception as e:
                notes.append('%s: download failed %r' % (a['name'], e))
    except Exception as e:
        notes.append('log listing failed: %r' % e)
    return notes


def main():
    log('watcher start pid=%d server=%s' % (os.getpid(), SID))
    prev_state, prev_up, ring, last_snap, loops = None, None, [], 0.0, 0
    while True:
        loops += 1
        ts = time.strftime('%F %T')
        try:
            state, mem, cpu, up = resources()
        except Exception as e:
            with open(CSV, 'a', buffering=1, encoding='utf-8') as f:
                f.write('%s,ERR,%s\n' % (ts, type(e).__name__))
            time.sleep(10)
            continue
        with open(CSV, 'a', buffering=1, encoding='utf-8') as f:
            f.write('%s,%s,%.2f,%.1f,%d\n' % (ts, state, mem, cpu, up))
        ring = (ring + [(ts, state, mem, cpu, up)])[-60:]

        killed = prev_state == 'running' and state != 'running'
        restarted = prev_up is not None and prev_state == 'running' and up + 20 < prev_up
        if killed or restarted:
            kind = 'KILL' if killed else 'RESTART'
            evdir = os.path.join(EVENTS, time.strftime('%Y%m%d-%H%M%S') + '-' + kind.lower())
            os.makedirs(evdir, exist_ok=True)
            peak = max(s[2] for s in ring)
            with open(os.path.join(evdir, 'samples.txt'), 'w', encoding='utf-8') as f:
                for s in ring[-8:]:
                    f.write('%s state=%s mem_gb=%.2f cpu=%.1f uptime_s=%d\n' % s)
                f.write('peak_mem_gb_in_window=%.2f\n' % peak)
            log('%s %s state=%s mem=%.2f peak=%.2f prev_up=%s'
                % (kind, ts, state, mem, peak, prev_up))
            time.sleep(25)
            notes = capture(evdir)
            with open(os.path.join(evdir, 'summary.txt'), 'w', encoding='utf-8') as f:
                f.write('\n'.join(notes))
            log('%s evidence -> %s' % (kind, evdir))
        prev_state, prev_up = state, up

        if time.time() - last_snap > 300:
            last_snap = time.time()
            try:
                dest = os.path.join(SNAPS, 'latest-%s.log' % time.strftime('%Y%m%d-%H%M'))
                download('/logs/latest.log', dest)
                for old in sorted(os.listdir(SNAPS))[:-24]:
                    try:
                        os.remove(os.path.join(SNAPS, old))
                    except OSError:
                        pass
            except Exception as e:
                log('snapshot failed: %r' % e)

        if loops % 360 == 0:
            log('hourly state=%s mem=%.2f cpu=%.1f up=%ds' % (state, mem, cpu, up))
        time.sleep(10)


if __name__ == '__main__':
    main()
