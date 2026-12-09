# Feature-flag activation and background-telemetry reference

Use this reference when enabling a live systemd service feature through a server-side opt-in flag, especially when the same service owns protected credentials and external-control actions.

## Evidence vocabulary

Keep these states separate:

- `FLAG_PARSED`: the named setting is exactly the intended boolean in the authoritative config source.
- `PROCESS_INHERITED_FLAG`: the fresh service process received the intended value.
- `INITIALIZER_STARTED`: application startup reached the feature initializer without an init failure.
- `TELEMETRY_ELIGIBLE`: the feature has usable credentials plus at least one enabled target/policy, when polling is target-gated.
- `TELEMETRY_FRESH`: a fresh downstream sample was obtained for the intended scope.
- `EFFECTS_DISABLED`: no policy/effect path can perform an external action.

`FLAG_PARSED + PROCESS_INHERITED_FLAG + INITIALIZER_STARTED` does **not** imply `TELEMETRY_FRESH`.

## Safe EnvironmentFile procedure

1. Read the unit's exact `EnvironmentFile`, service user/group, working directory, current PID, and feature gate. Never print secret values.
2. Save a rollback copy with the original owner, group, mode, and a recorded hash.
3. Modify only the named assignment using an atomic temporary file in the same directory. Preserve all unrelated bytes and keep every assignment on its own physical line.
4. Avoid shell/JSON escaping that can write literal `\\n` characters. A malformed multiline rewrite can cause systemd to ignore assignments and remove required runtime variables such as database configuration.
5. Before restarting, verify:
   - exactly one target assignment exists;
   - its value is the intended boolean;
   - required structural keys remain present;
   - non-target lines match the rollback copy;
   - the file remains restrictive and owned by the expected account.
6. Restart only under explicit effect authority. Verify a fresh PID, `active/running`, exit status, restart count, listener/readiness, inherited flag, and no startup/configuration error.
7. Search the application's authoritative log for the feature initializer success/failure marker.

If any config parse or startup gate fails, restore the known-good copy before retrying. Preserve the failed edit separately when forensic attribution matters.

## Telemetry gate

For monitors that poll only enabled policy rows or configured targets:

```text
FLAG_PARSED
→ PROCESS_INHERITED_FLAG
→ INITIALIZER_STARTED
→ CREDENTIALS_USABLE_FOR_TARGET_PANEL
→ ENABLED_TARGET_EXISTS
→ FRESH_SAMPLE_READ
→ NO_UNAUTHORIZED_EFFECT
```

An empty policy/target set should be reported as:

```text
INITIALIZED_BUT_NO_TELEMETRY_ELIGIBLE
```

Do not enable a live policy merely to make a dashboard show green. A policy may activate countdown, restart, kill, command, or other external effects. Use a read-only connection/resource probe or implement an explicitly non-effecting telemetry-only mode when possible.

For multi-panel systems, test every assigned panel separately. An inventory `HTTP 200`, a panel-wide client listing, or a stored credential metadata row does not prove per-server resource telemetry for the linked server.

## Minimal final evidence

Record:

- target key and pre/post boolean state;
- rollback path and hash;
- exact changed path(s);
- service PID/start time, status, restart count, and inherited flag;
- initializer log path/timestamp and any init error;
- eligible target/policy count;
- fresh sample count/timestamps and panel scope;
- action-history/effect count;
- remaining credentials, route, or owner-authority blockers.

Report initializer activation, telemetry health, and external-effect readiness as separate claims.
