# Profile environment versus service environment

Use this reference when an exposed credential may exist in both a production service and Hermes/MCP tooling.

## Safe attribution sequence

1. Inspect the target service structurally:

```bash
systemctl show <unit> --no-pager -p FragmentPath -p EnvironmentFiles -p User -p WorkingDirectory -p MainPID
systemctl cat <unit> --no-pager | awk '/^(\[Service\]|EnvironmentFile=|Environment=|User=|Group=|WorkingDirectory=|ExecStart=)/ {print}'
```

2. Check assignment presence without reading a value:

```bash
grep -cE '^PTERODACTYL_CLIENT_API_KEY=' /path/to/file
```

3. Check a known process without dumping its environment:

```bash
tr '\0' '\n' < /proc/<pid>/environ | grep -cE '^PTERODACTYL_CLIENT_API_KEY=' || true
```

4. Inspect protected application storage by returning only setting names and a storage classification such as `encrypted_envelope`, `legacy_nonempty`, or `empty`. Never select, print, decrypt, compare, or fingerprint the stored value or decryption key.

## Attribution rules

- A systemd `EnvironmentFile` is not automatically the `.env` loaded by a Hermes profile or MCP child.
- A launcher may have no credential in its own environment while a spawned MCP process does.
- The same variable name in two files does not prove the two values are the same physical token.
- A zero count in one file or PID does not prove every source and child process is clean.
- Include hidden/gitignored environment files and retained backups when the objective is to remove all local copies, but report paths/counts only.

## Cleanup and revocation boundaries

Remove only the named assignment from each confirmed active source and retained backup. Do not remove an unrelated decryption KEK or encrypted application setting. Restart each owner-authorized launcher that inherited the credential, then verify fresh PIDs with count-only probes. Keep file cleanup, process restart, protected-store rotation, and upstream provider revocation as separate records.

Deleting a local environment line does not revoke the upstream provider token. Confirm revocation in the provider control panel or through an approved non-secret status check; do not infer it from missing local configuration or an unrelated HTTP failure.

## Observed Vonix pattern

In a Venary/Pterodactyl investigation, `/etc/venary.env` was the `venary.service` environment file but had no `PTERODACTYL_CLIENT_API_KEY` assignment. Legacy environment copies were found under `/root/.hermes/.env` and `/root/.hermes/profiles/venix/.env`, with restrictive backup copies. Venary's default and Kinetic Pterodactyl settings were stored as encrypted envelopes in the protected settings table. Treat these paths as an example to verify, not as a universal host layout.
