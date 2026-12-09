# Project footprint review — worked pattern

Use this as a measurement pattern, not as current host state. Never copy its paths or numbers into a new report without rechecking live state.

## Tecton example

Observed source checkout: `/root/DEV/tectonic-agents` was about 7.9 GiB, but nearly all of that was ignored build output:

- `control-plane/target`: about 6.7 GiB
  - `target/debug`: about 6.1 GiB
  - `target/debug/deps`: about 3.5 GiB
  - `target/debug/incremental`: about 2.2 GiB
  - `target/release`: about 684 MiB
- `dashboard/node_modules`: about 698 MiB
- `dashboard/.next`: about 425 MiB, with roughly 336 MiB under `.next/dev`
- tracked repository files: roughly 4 MiB by summing `git ls-files`

The production artifacts were much smaller:

- current Rust release: about 17 MiB
- current standalone Next release: about 48 MiB
- all retained Rust releases: about 49 MiB
- all retained dashboard releases: about 144 MiB

The Rust service ran from `/opt/tecton-control-plane/current`, the dashboard from `/opt/tecton-dashboard/current`, and nginx proxied to the loopback services. The live Rust process used roughly 8.6 MiB RSS and the Next process roughly 66 MiB RSS.

## Commands

```bash
# Source and ignored build footprint
du -xhd2 "$repo" | sort -hr | head -100
git -C "$repo" ls-files -z | ... # sum tracked files without printing contents

# Rust detail
du -xhd2 "$repo/control-plane/target" | sort -hr | head

# Next detail
du -xhd2 "$repo/dashboard/.next" | sort -hr | head

# Production identity and size
readlink -f /opt/tecton-control-plane/current
readlink -f /opt/tecton-dashboard/current
du -xsh /opt/tecton-control-plane/current /opt/tecton-dashboard/current
systemctl show tecton-control-plane.service tecton-dashboard.service -p ExecStart -p WorkingDirectory
ps -o pid,etime,rss,vsz,cmd -p "$(systemctl show <service> -p MainPID --value)"
```

## Deployment hygiene finding

The Tecton production runbook packaged `target/release`, but a legacy `restage-control-plane.sh` copied `target/debug` directly into the live release and edited that release in place. This is a general anti-pattern: identify and report contradictions between the authoritative immutable-release procedure and convenience helpers. Do not perform a deploy or rewrite merely to correct the helper; flag it as a separate reviewed change.

## Language-choice conclusion

A large Rust `target/` directory is a build-cache problem, not evidence that Rust is the wrong production language. Node.js would introduce its own dependency and framework caches and would not remove Python if the product still uses Python runtimes/effectors. Compare runtime artifact size, RSS, security/correctness boundaries, deployment reliability, and team ownership before proposing a rewrite. Prefer a separate CI/build host, clean release packaging, cache retention policy, and optional symbol stripping over a language migration motivated only by disk usage.
