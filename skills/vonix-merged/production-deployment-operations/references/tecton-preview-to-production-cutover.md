# Tecton preview-to-production cutover

Use this reference for a Tectonic Agents public-site promotion when `preview.<domain>` may have multiple preview services or stale deployment prose.

## Identity rule

Resolve the artifact from live traffic, not from a directory name, vhost comment, historical acceptance record, or the existence of a `current` symlink:

```text
public hostname
→ enabled nginx server_name/location
→ proxy upstream and port
→ ss/listener PID
→ systemd unit ExecStart/WorkingDirectory/PORT
→ /proc/<PID>/cwd
→ resolved release path
→ candidate metadata/digest
```

A legacy preview unit may remain active on another port while a responsive or successor unit serves the canonical preview hostname. The canonical preview is the artifact reached by the enabled vhost's actual upstream.

## Candidate-bound promotion

1. Pin the exact candidate ID, digest, release root, source/base identity, and accepted independent-verifier record.
2. Recompute the release manifest immediately before effect: every declared file must exist with the declared byte count and SHA-256. Do not reuse a historical manifest without live read-back.
3. Inspect the production service separately. For Tecton dashboard releases, production is the immutable `/opt/tecton-dashboard/current` release and `tecton-dashboard.service`; the control plane is a separate `/opt/tecton-control-plane/current` release and must not be conflated with the dashboard candidate.
4. Copy the exact preview release into an independent production release directory. Verify the destination manifest before switching anything.
5. Atomically replace the production `current` symlink, restart only the named dashboard service, and verify `active/running`, fresh PID, process cwd, expected port, and local HTTP body/marker evidence.
6. Back up the exact production nginx vhost. Correct only the production dashboard upstream if it is stale or points at a retired preview port. Run `nginx -t` before reload; restore the backup on a syntax/reload failure.
7. Verify both public edges with fresh HTTPS requests. Require representative route statuses, candidate marker/body hash, security/noindex headers as scoped, and metrics/admin containment. A public `200` or healthy process alone is insufficient.

## Retiring superseded versions

Only after public production verification passes:

- prove no enabled Tecton nginx vhost still references the retired preview port;
- disable/stop the retired preview service and verify the canonical preview service remains active;
- remove superseded dashboard/preview releases from active release directories;
- remove dangling retired `current` symlinks only when their exact former target is already preserved;
- write a file-count/byte-count/tree-hash quarantine manifest for every moved release;
- retain the former production release as rollback material for the owner-selected retention period (Vonix default: 14 days), then permanently delete only after expiry and a final active-path check.

A same-filesystem move to a Tecton-only quarantine is reversible retention, not permanent deletion. Keep the production vhost backup and previous release path in the deployment record.

## Scope boundary

A dashboard/public-site cutover does not authorize cleanup of the control-plane release tree, the active repository source, or unrelated projects. In particular, `/root/DEV/tectonic-agents/control-plane/target` is a regenerable build tree but is not proof of the live production executable; verify the live binary path first. For a public-site promotion, leave that tree and `/opt/tecton-control-plane/releases` untouched unless the owner explicitly includes them in a separate candidate.

## Common pitfalls

- Trusting a vhost comment that names an old candidate while the active upstream reaches a different service.
- Treating `/opt/tecton-preview/current` as canonical without checking the enabled vhost and listener port.
- Switching production directly to a preview tree instead of creating an independent production release.
- Deleting the previous production release before edge verification or before the retention window expires.
- Stopping an old preview unit without checking every enabled Tecton hostname for references to its port.
- Calling a service active, a local build green, or a copied directory “deployed” without fresh public candidate-specific read-back.
