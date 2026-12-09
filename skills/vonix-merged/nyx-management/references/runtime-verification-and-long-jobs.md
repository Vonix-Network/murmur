# Runtime verification and long jobs on the Nyx host

Companion to `references/wiki-corpus-deployment.md`. These are the verification and job-control
mechanics that decide whether a reload actually happened.

## `nyx-rs check` must run under the unit's own environment

A hand-run `nyx-rs check` as root reports two **false** failures:

```
FAIL  knowledge corpus   0 pages from <NYX_WIKI_PATH unset>
FAIL  tool lanes         … no MCP backend configured
```

`NYX_WIKI_PATH` and `VELT_MCP_KEY` are **service environment**, not config-file keys, so a bare
shell cannot see them. The unit's `ExecStartPre` is the only authoritative invocation —
reproduce it instead of reporting a regression:

```bash
systemd-run --unit=nyxcheck --collect --pipe \
  --property=User=nyx --property=Group=nyx --property=WorkingDirectory=/opt/nyx \
  --property=EnvironmentFile=/etc/nyx.env \
  --property=EnvironmentFile=/etc/nyx-pg.env \
  --property=EnvironmentFile=/etc/nyx-closerouter.env \
  --property=EnvironmentFile=/etc/nyx-control.env \
  --property=Environment=NYX_CONFIG=/opt/nyx/etc/nyx.yaml \
  /opt/nyx/bin/nyx-rs check --config /opt/nyx/etc/nyx.yaml
```

`--pipe` streams the PASS/FAIL lines to the caller. Without it systemd swallows stdout into the
journal, and `systemctl show -p Result` reports success even when a check failed — so a result
you cannot read is not a pass.

The same rule applies to any probe script: it needs the service env (keys, wiki path) or it
measures the environment, not the service.

## Long jobs go in a transient unit, not a foreground ssh

A generation pass, corpus install or eval that runs for minutes will hit the foreground command
timeout, and there is no way to tell afterwards whether it completed.

```bash
systemd-run --unit=<name> --collect --working-directory=<dir> /usr/bin/python3 <script>
# then, separately:
systemctl is-active <name>
journalctl -u <name> -o cat
```

- `systemd-run` returns in milliseconds and the job survives the ssh session ending.
- `--collect` removes the unit afterwards so the name is reusable; `journalctl -u` still holds
  the output because it went to the journal.
- `nohup … &` inside a one-shot ssh command is **not** equivalent: it dies with the session and
  leaves no log to read.
- Prefer `--working-directory` over `cd` in the script so relative paths behave the same as
  they did when run by hand.

## Corpus size cap

`fastindex` collects at most `max_files` pages (6,000 in `nyx-cli`), **sorted per directory**, so
a corpus over the cap loses whole alphabetical tails — chapters still present in the tree, gone
from search, with no error anywhere.

- Before installing pages: `find /opt/veltsupport/wiki -name '*.md' | wc -l` against the cap.
- Choose what to cut by **question frequency**, never directory order, and say which entity class
  was left out.
- When headroom is thin, fold facts onto the page that already owns the subject (zero new files)
  instead of adding a page class.
- After restarting, read the boot line `local corpus loaded pages=N` and reconcile it with the
  file count. A gap of one or two is a non-`.md` file; a large gap is the cap truncating.

## Answer-quality eval, not just liveness

A `READY (11 checks passed)` boot proves the corpus loaded, not that it answers. Run a scored
set of canonical player questions whose expected facts are falsifiable (a version, a count, a
list membership), one at a time through the loopback control plane, and score by whether the
required substring appears. Two rules learned the hard way:

- **An honest verified negative is a PASS.** Score the deflection/gate line, not the absence of
  hedging, or a correct "the pack does not record that" is marked a failure.
- **Same question, different run, different answer is a data signal.** When one run passes and
  the next fails on the same question, the corpus is not the variable — the answer path is
  finding two competing pages. Look for a paraphrase of the fact sitting next to the canonical
  source and make one of them point at the other.
