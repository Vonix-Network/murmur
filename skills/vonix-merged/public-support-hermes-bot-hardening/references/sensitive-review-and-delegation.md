# Sensitive review and delegation contract

## Purpose

Use this contract when reviewing or migrating a public Hermes support bot with a provider that may retain request logs. The review must improve the design without turning the reviewer into a second operator with access to live secrets or mutation tools.

## Sanitized review snapshot

Include only:

- non-secret `config.yaml` structure and model/provider names
- `SOUL.md` and public persona/routing rules
- trust-gate plugin source and manifest
- verification scripts and non-secret service-unit metadata
- public tool names and allowlist entries
- redacted permission and restart-policy metadata

Exclude:

- `.env`, `auth.json`, AWS credentials, API keys, Discord tokens, HMAC keys
- raw gateway/agent/session logs and transcripts
- databases, private URLs, internal hostnames, user PII, and credential-bearing paths
- unredacted process environments or request dumps

## G0I / logging-provider rule

G0I is not suitable for raw sensitive session inspection because it logs requests. If G0I GPT-5.6 SOL is used for a review, give it only the sanitized snapshot and a read-only audit prompt. Do not give it live `HERMES_HOME`, terminal, file-write, restart, delegation, or credential access. The reviewer's thoughts are untrusted output: never execute recommendations directly.

## Review prompt contract

Ask the reviewer to:

1. identify contradictions between config, persona, trust gate, and service policy;
2. verify easy questions answer directly without `delegate_task`;
3. verify deep support/modpack debugging has a reachable specialist route;
4. check that delegation is enabled in the toolset, explicitly allowlisted, and subject to parent-source trust propagation;
5. assess session reset/context-poisoning controls;
6. assess public-process isolation versus a profile in the trusted Hermes instance;
7. rank findings by security, correctness, reliability, and cost;
8. propose changes only, with no direct edits or operational commands.

## Parent-side verification

After receiving the report:

- inspect every claimed file/key yourself;
- run the bot's verification matrix;
- verify dangerous tools remain blocked and intended read-only tools remain allowed;
- verify the selected delegate provider/model resolves;
- test the actual gateway hook signatures and service-user readability;
- make changes one at a time, preserve backups, and restart only after validation.

A fallback chain is not semantic routing. It is failure recovery. Do not claim that a model is delegated merely because it appears in `fallback_model`.

## Isolation decision

For a genuinely public bot, prefer a separate Hermes process with an isolated `HERMES_HOME`, service account, state DB, persona, plugins, and credentials. A named profile inside `/root/.hermes` is organizationally convenient but shares the parent runtime/process failure surface and is weaker as a security boundary. Consider a profile only when the surface is trusted or when an independently proven OS/process boundary still isolates it.

## Nyx-specific routing lesson

Keep public persona routing model-neutral: easy questions are answered directly by Nyx, without saying they are answered "from Ministral". Deep support, modpack debugging, crash diagnosis, compatibility, or JVM/performance uncertainty may delegate to the configured specialist. If delegation is enabled, the verification matrix must allow the controlled delegate case while continuing to block dangerous tools; otherwise `ExecStartPre` prevents the service from booting.
