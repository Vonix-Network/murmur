# Post-activation read-back reconciliation

Use this reference when an activation command performs a symlink switch and service restart, then exits nonzero during its own postcondition checks.

## Why this matters

The effect may already be live. A service restart can briefly expose an old or root working directory while systemd/Node is settling, or the wrapper may sample the process before the final child PID and cwd are stable. The wrapper result is therefore a candidate signal, not authoritative effect state.

## Required disposition

Classify the wrapper result as `EFFECT_UNKNOWN` and stop further mutation. Do not repeat activation and do not roll back solely because the wrapper returned nonzero.

Perform an independent read-only reconciliation:

```text
readlink -f <live>/current
readlink -f <live>/rollback-link
systemctl show <unit> -p ActiveState -p SubState -p ExecMainStatus -p NRestarts -p MainPID -p WorkingDirectory
readlink -f /proc/<MainPID>/cwd
ss -ltn
```

Then verify the exact candidate marker and representative assets at both the loopback origin and public edge. Use a bounded retry for startup settling; do not restart again just to make a probe pass.

## Acceptance of the reconciled effect

Record both facts:

- `activation_command_exit`: the original wrapper exit code and reported failure;
- `post_activation_readback`: `PASS` or the exact failed postcondition.

A reconciled `PASS` requires the exact successor target, preserved rollback target, active/running named service, zero unexpected restarts, resolved process cwd inside the successor release, expected listener, and candidate-specific origin/public markers. If any required property fails, use only the separately authorized rollback effect and preserve the failed release and evidence.

## Verifier harness separation

Use separate explicit bases:

- `http://<preview-host>/` for the HTTP-to-HTTPS redirect check;
- `https://<preview-host>/` for HTML, health, asset, header, and browser checks.

Never infer redirect behavior from an HTTPS request. After correcting a harness base-URL mistake, rerun the complete verification suite and replace the failed evidence record rather than editing its result by hand.

## Evidence fields

Include:

- accepted candidate ID and pin digest;
- expected successor and rollback paths;
- original activation exit/report;
- independent unit/PID/cwd/listener read-back;
- nginx syntax result and whether reload was intentionally skipped;
- origin/public marker and asset results;
- final disposition: `ACTIVE_PREVIEW_ONLY`, `ROLLED_BACK`, or `BLOCKED`;
- any residual browser/cache/edge observations.
