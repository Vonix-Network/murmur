# Venary test isolation and log-ownership repair

## Why this matters

A root-run Node test suite imported the production Winston logger and touched the live rotated-log directory. The resulting `root:root` daily files were not writable by the `venary:venary` service account, so the next service start failed with `EACCES` while opening `combined-YYYY-MM-DD.log`. Systemd retried until the restart burst was exhausted.

The important lesson is broader than Venary: a test described as read-only can still write logs, lock files, SQLite state, caches, timers, or generated artifacts when it imports production modules.

## Durable implementation pattern

1. Make the test boundary explicit in the package script:

   ```json
   "test": "NODE_ENV=test node --test tests/*.js"
   ```

2. Make the production logger independently defensive. Select console-only transports when any trusted test marker is present:
   - `NODE_ENV === 'test'`
   - an explicit project test flag such as `VENARY_TEST_MODE === '1'`
   - `String(process.env.NODE_TEST_CONTEXT || '').startsWith('child')`

   Node's built-in test runner can expose values such as `child-v8`; checking only for the exact string `child` is insufficient.

3. Add a regression test that imports the logger under the test runner and proves test execution does not create or modify files in the live log directory. Do not make the test pass by manually mutating the environment inside the test; exercise the same markers used by npm and Node's runner.

4. Run both paths:

   ```bash
   env -u NODE_ENV node --test tests/logger-isolation.test.js
   npm test
   ```

5. Run deterministic gates before any runtime restart:

   ```bash
   node --check server/services/logger.js
   node --check tests/logger-isolation.test.js
   git diff --check
   ```

## Recovery procedure after ownership damage

- Preserve the affected logs; repair ownership rather than deleting them.
- Identify only the files proven to be affected and restore the service account/group, for example:

  ```bash
  sudo chown venary:venary data/logs/combined-YYYY-MM-DD.log
  sudo chown venary:venary data/logs/error-YYYY-MM-DD.log
  sudo chown venary:venary data/logs/security-YYYY-MM-DD.log
  ```

- Reset the exhausted unit state and start the service as a separate effect:

  ```bash
  sudo systemctl reset-failed venary.service
  sudo systemctl start venary.service
  ```

## Acceptance evidence

Do not accept `active/running` alone. Read back all of the following:

- `systemctl show`: active/substate, main PID, restart count, and exit status;
- the expected local listener, including its bound address and owning process;
- the documented readiness/user route, not an assumed `/api/health` path;
- reverse-proxy configuration syntax where applicable;
- a fresh journal window with no post-recovery `EACCES`;
- write access as the actual service account to each relevant log file;
- the live user route through the public proxy, with authentication handled explicitly.

In the verified August 31, 2026 repair, `/health` was the local readiness route, `/api/health` was undefined, and the public API returned `404` for those undefined health paths after recovery; the meaningful user-path check was `/api/minecraft/servers` returning `200`.

## Scope boundary

This repair prevents recurrence and restores service ownership. It does not authorize committing, pushing, publishing, applying migrations, deploying feature candidates, changing credentials, or making DNS/public cutovers. Record those as separate owner-authorized effects.
