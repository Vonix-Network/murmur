# Venary/Discord service startup and rotated-log ownership

Use when a long-lived Venary service that owns a Discord bot will not start, especially after a date rollover, manual log creation, restore, or an operator-side file operation.

## Failure pattern

A systemd unit may correctly declare `User=venary` and `ReadWritePaths=/var/www/VenaryService/data`, while a daily-rotate transport tries to open a date-stamped file that was created by `root`. The service then exits during logger initialization with `EACCES`, before the database, HTTP listener, or Discord bot become ready. The first failing file may be the combined log; after correcting it, the error/security transport can expose the same ownership defect on its own date-stamped file.

## Evidence-first repair

When the public edge returns `502`, probe the direct loopback backend before changing nginx: a loopback connection refusal plus a failed systemd unit identifies an application-startup fault, while a healthy loopback response with a public `502` keeps proxy/routing in scope. Do not treat either `502` or `active/running` alone as root-cause evidence.

1. Inspect the unit without reading protected environment values:
   - `systemctl show venary.service -p User -p Group -p WorkingDirectory -p ReadWritePaths`
   - `systemctl status venary.service --no-pager -l`
2. Read recent journal output and sanitize any credential-bearing URLs before retaining or reporting it. Confirm the exact failing path and error (`EACCES`, `open`, logger transport).
3. Check ownership and mode of the target date-stamped log files and their parent directories. Do not assume fixing one transport fixes all transports.
4. Correct only the affected date-stamped log files to the service account, preserving restrictive modes and unrelated files. For the standard Venary layout, the service account is `venary:venary`; derive this from the live unit rather than guessing.
5. Reset the failed start-limit state if necessary, start/restart only under the applicable owner authority, and wait for a stable result.

Example scoped repair after live identity and paths are confirmed:

```sh
sudo chown venary:venary /var/www/VenaryService/data/logs/*-$(date +%F).log
sudo systemctl reset-failed venary.service
sudo systemctl start venary.service
```

Do not use a broad recursive `chown` as the first response. If a file is replaced by the logger with the wrong owner again, investigate the creator/rotation path and umask instead of repeatedly repairing symptoms.

## Readiness closure

`systemctl is-active` is necessary but insufficient. Verify independently:

- the unit is `active/running` after a stability window;
- the expected loopback listener exists and a GET probe returns an expected HTTP status;
- journal evidence includes database readiness, Discord module registration, bot online/ready, and command deployment where applicable;
- the current date-stamped combined/error/security files are writable by the service account;
- the authoritative ticket/panel state remains present and enabled (read-only DB query, with secrets and private message contents excluded);
- a live Discord button click is still a separate user-path check and must not be claimed from startup evidence alone.

## Reporting contract

Report the concrete root cause, exact changed paths, service state, HTTP/listener result, and application readiness markers. State whether a live Discord interaction was actually exercised. Do not report a successful restart as proof that tickets work, and do not expose environment values, bot tokens, authorization headers, or private ticket contents.

## Regression prevention

- Keep the log directory writable by the service account while avoiding unnecessary release-tree write access.
- Ensure rotation/restore/maintenance jobs create files with the service account or an appropriate group/umask.
- Add a deployment/readiness check that validates ownership of the current date's writable log targets without printing sensitive configuration.
- Treat a root-owned date-stamped log as a launch blocker for the service, not as a harmless observability warning.
