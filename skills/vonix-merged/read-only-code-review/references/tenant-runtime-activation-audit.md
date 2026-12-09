# Tenant Runtime Activation Audit

Use this reference when reviewing a multi-tenant service that provisions per-tenant runtimes, installs systemd units, injects credentials, or exposes tenant-scoped sidecars.

## Review Sequence

1. **Prove lifecycle reachability.** Search for every provisioning function and every call site. Trace tenant creation, billing/webhook activation, admin actions, queues/workers, and router registration. A complete provisioner with no production caller is an activation defect, not merely dead code.
2. **Build an activation prerequisite matrix.** Compare what provisioning creates with what startup consumes: `EnvironmentFile`, required environment names, `ExecStartPre` health checks, model/provider resolution, tokens, service users, directories, plugins, and systemd enable/start. Any required runtime input with no trusted delivery path is a verified launch blocker.
3. **Trace state transitions.** Confirm database status changes occur only after real side effects succeed. Dry-run paths must not mark tenants active. Check whether startup failure can leave an apparently active tenant, and whether retries are durable/idempotent.
4. **Audit privileged writes against tenant-owned paths.** For every root/service-manager refresh operation, inspect `copyfile`, `write_text`, recursive `chown`, archive extraction, and directory creation. Ask whether the destination or any parent can be a symlink, mount point, hard link, or attacker-controlled directory. Reproduce with a temporary directory and an outside sentinel where feasible.
5. **Verify the actual isolation boundary.** Read both systemd restrictions and in-process hooks. Confirm the systemd unit hides sibling tenants and shared credential trees, while hooks normalize malformed inputs and fail closed. Do not infer security from comments or templates alone.
6. **Verify sidecar authorization end to end.** Trace token resolution, tenant/trust/scope claims, owned-resource lookup, credential decryption, upstream identifier validation, and audit writes. A local allow-list is insufficient if the control-plane bridge returns unscoped identifiers or credentials.

## Evidence Rules

- Report only issues directly demonstrated in current source or a reproducible probe.
- Treat a module's `#[cfg(test)]` tests as insufficient evidence of production wiring; identify whether the module is registered and called from a live route or worker.
- Distinguish launch blockers from confidentiality/integrity vulnerabilities. A missing secret delivery path is HIGH when it prevents every tenant activation, but do not inflate it into a cross-tenant breach without evidence.
- For symlink findings, show the exact write primitive and a temporary-filesystem reproduction proving an outside target is modified or followed.
- Re-read dirty files immediately before reporting. Parent changes may repair a suspected issue during a long review.
- Redact all credential values as `[REDACTED]`; report environment variable names and paths only.

## Common False Positives

- A hook exception is not automatically fail-open. Inspect the hook runner and the adapter. A wrapper that converts exceptions to an explicit block is fail-closed.
- An optional `EnvironmentFile` is not safe merely because it is optional: compare it with strict startup checks and document whether missing values are fatal.
- A provisioner being implemented and unit-tested does not prove activation. Require a production call site and a reachable trigger.

## Minimal Verification Probes

```python
# Verify a privileged managed-file refresh does not follow a tenant symlink.
from pathlib import Path
from tempfile import TemporaryDirectory

# Create tenant_home/managed.py -> outside sentinel, invoke the refresh in an
# isolated temp root, and assert the sentinel remains unchanged.
```

For each confirmed issue, use: severity, exact file/line, attack or failure path, impact, and concrete remediation. Keep the final report limited to the requested severity threshold.
