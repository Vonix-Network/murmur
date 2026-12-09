# Public install.sh pattern for the Rust agent server

Use when writing or repairing the repo-root `install.sh` that a public user runs
(`curl …/install.sh | bash`) to deploy the Zeon/Hermes-Rust server on a fresh
host, or when auditing one that exists.

## Recipe (in order)

1. **Prerequisite check, fail loud**: `cargo`, `openssl`. Missing rustup is a
   hard fail with the rustup URL — never attempt to install a toolchain inside
   the installer.
2. **Build** `cargo build --release --locked -p zeon-cli --bin zeon`. When the
   script may run outside a checkout (curl-pipe), detect `Cargo.toml` next to
   `$0`; otherwise shallow-clone the repo into the install prefix and build
   there. Use that `SRC` for every later in-repo reference (`deploy/*.service`),
   never the process cwd — curl-pipe leaves cwd meaningless.
3. **State dir + workspace**, and a dedicated system account for root installs
   (the shipped unit assumes `User=zeon`); `--user` mode uses `~/.zeon` and the
   calling account.
4. **Env file 0600** with `ZEON_AUTH_MODE=required`,
   `ZEON_AUTH_TOKEN_ENV=ZEON_SERVER_TOKEN`, a generated token, model/base_url,
   workspace, rate limits. The unit reads it via `EnvironmentFile=` so no secret
   ever lives in the unit or on the command line.
5. **TLS cert only if absent** (self-signed, SAN `IP:<bind-host>,DNS:localhost`,
   0600) and `ZEON_TLS_CERT`/`ZEON_TLS_KEY` appended to the env file.
6. **systemd unit**: reuse the repo's hardened `deploy/agent-zeon.service` for
   system installs; inline a user unit (`WantedBy=default.target`) for `--user`.
7. **Enable, restart, verify**: sleep, assert `is-active`, then read `/status`
   with the Bearer token taken **from the env file** — the token value must never
   appear on stdout.

## Rules

- **Idempotent secrets: generate only when absent.** Re-running the installer
  must not rotate the token or cert, or every existing client breaks on the
  second run. Guard each generation with `if [[ ! -f … ]]`.
- **Never echo the token.** Verification reads it from the file in the same
  command; print a pointer to the file, not the value. `set -euo pipefail` and
  `umask 077` around env generation.
- **`--user` mode needs no root and a different unit tail.** System unit wants
  `multi-user.target` + hardening; user unit wants `default.target` and may skip
  `ProtectSystem` (the home dir must stay writable for the workspace).
- **Flags beat hardcoded install paths**: `--prefix`, `--user`, `--bind`,
  `--model`, `--base-url`, `--no-tls`, `--skip-build`. A LAN bind without
  `ZEON_AUTH_MODE=required` refuses to start by design — the installer sets it
  unconditionally.
- **Verify the served endpoint, not the build.** `curl -k /status` answering is
  the gate; the installer prints the console URL, the service status command,
  and the env path, and reports the JSON status line.
