# Hermes Agent: Best Setup

Use this as the practical first-install and deployment path. Keep the setup layered: get one ordinary chat working before adding messaging, automation, external tools, or routing. Treat provider catalogs and platform-specific install details as version-sensitive; check the linked official docs before giving exact current options.

## Pick a setup path

| Goal | Starting point |
|---|---|
| Personal CLI on macOS or Windows | Install Hermes Desktop; it includes the CLI. |
| Linux, macOS, or WSL2 CLI | Use the official install script. |
| Native Windows CLI | Use the official PowerShell installer. |
| Simplest provider and web/media tools | `hermes setup --portal` for Nous Portal OAuth and Tool Gateway. |
| Bring an existing provider/key | `hermes model` or `hermes setup`; keep secrets out of chat. |
| Strictly minimal tool access | Choose Blank Slate in `hermes setup`; opt in only to required capabilities. |
| Shared/always-on messaging bot | Make CLI chat work first, then `hermes gateway setup`. |
| Separate work, personal, or specialist agents | Create separate Hermes profiles. |

## Staged setup procedure

1. **Install for the platform.** Desktop packages are the simplest macOS/Windows path. Invoke the POSIX source installer through the `terminal` tool on Linux/macOS/WSL2: `terminal(command="curl -fsSL https://hermes-agent.nousresearch.com/install.sh | bash")`. For native Windows PowerShell, invoke `iex (irm https://hermes-agent.nousresearch.com/install.ps1)` through `terminal` in a PowerShell session. Check Installation and Platform Support before choosing a less common install method.
2. **Configure one model/provider.** Use `hermes setup --portal` for the fastest integrated path, or `hermes model` to choose another provider. The current quickstart sets a 64,000-token minimum context requirement; verify local model context size and endpoint/model name before troubleshooting tool calls.
3. **Keep settings and credentials in their intended stores.** Use `hermes config set KEY VALUE`: secret-like uppercase environment-variable names are routed to `~/.hermes/.env`; ordinary dotted settings go to `~/.hermes/config.yaml`. Do not put keys in project instructions, source control, or chat. `HERMES_HOME` changes the user-data root.
4. **Prove the baseline.** Run `hermes doctor`, start `hermes`, complete a real request, then confirm session persistence with `hermes sessions list`. Fix provider/auth/model issues before enabling more features.
5. **Add only the needed capabilities.** Use `hermes tools` to tune tool access. Install or author skills for repeatable procedures; add MCP only for a specific external integration. Keep fallback/routing off until the primary provider is stable. Add cron only after the base CLI or bot is stable.
6. **For messaging, configure authorization before exposure.** Run `hermes gateway setup` only after CLI chat works. Set explicit user allowlists or DM pairing; never use `GATEWAY_ALLOW_ALL_USERS=true` in production. Check `hermes gateway status` after setup.
7. **For a shared or untrusted workload, isolate it.** Run the gateway as a non-root user; choose a container backend (`terminal.backend: docker`) for stronger isolation, set a safe `terminal.cwd`, apply resource limits, and review command allowlists. For separated execution hosts, the docs describe `terminal.backend: ssh` with connection details in `.env`. Keep `approvals.mode: smart` or choose `manual` when human review is required; `off`/YOLO bypasses dangerous-command approvals.
8. **Separate agent state.** A profile has its own config, secrets, memory, skills, sessions, cron and state DB. Use different profiles for distinct identities or roles, and do not run two Hermes processes against the same profile. Profiles are not the same thing as messaging accounts or delegated subagents.
9. **Maintain and recover deliberately.** Use `hermes doctor` for diagnostics and `hermes update` for source-install updates. For broken setups, follow the recovery checks in Quickstart rather than layering speculative config changes.

## Useful terminal invocations

```text
terminal(command="hermes setup --portal")
terminal(command="hermes setup")
terminal(command="hermes model")
terminal(command="hermes tools")
terminal(command="hermes doctor")
terminal(command="hermes config get KEY")
terminal(command="hermes config set KEY VALUE")
terminal(command="hermes sessions list")
terminal(command="hermes gateway setup")
terminal(command="hermes gateway status")
terminal(command="hermes update")
terminal(command="hermes profile create NAME")
```

## Recovery order

When the setup misbehaves, use the documented sequence: `hermes doctor` → `hermes model` → `hermes setup` → `hermes sessions list` → `hermes --continue` → `hermes gateway status`. Re-test a plain chat after repairs before adding integrations again.

## Pitfalls

- Do not confuse successful installation with a configured provider; verify a normal chat.
- Local/custom endpoints must be checked for correct URL, model name, compatibility, and ≥64K context.
- Do not diagnose a gateway failure by changing model routing first; check tokens, authorization/allowlists, and gateway status.
- `approvals.mode: off`, `--yolo`, and `HERMES_YOLO_MODE=1` remove dangerous-command approval safeguards; do not recommend them as routine setup.
- A profile export alone is not a full credential backup; profile and full-instance backup/import have different scopes. Consult the official migration/backup docs before moving machines.
- Avoid hand-editing configuration when `hermes config set` can write the value to the correct file.

## Verification

A setup is usable when `hermes doctor` reports no blocking issue, a real chat completes, `hermes sessions list` shows the saved session, and—if configured—`hermes gateway status` reports the intended gateway state.

## Sources

- [Installation](https://hermes-agent.nousresearch.com/docs/getting-started/installation)
- [Quickstart](https://hermes-agent.nousresearch.com/docs/getting-started/quickstart)
- [Configuration](https://hermes-agent.nousresearch.com/docs/user-guide/configuration)
- [Security](https://hermes-agent.nousresearch.com/docs/user-guide/security)
- [Profiles](https://hermes-agent.nousresearch.com/docs/user-guide/profiles)
- [Tips & Best Practices](https://hermes-agent.nousresearch.com/docs/guides/tips)
- [Platform Support](https://hermes-agent.nousresearch.com/docs/getting-started/platform-support)
- [Nous Portal](https://hermes-agent.nousresearch.com/docs/integrations/nous-portal)
