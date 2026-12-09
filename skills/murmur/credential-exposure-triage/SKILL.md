---
name: credential-exposure-triage
description: Use when secret exposure is suspected. Triage safely.
license: MIT
author: Oro / Vonix
version: 1.0.0
category: security
---

<!-- provenance: hermes-oro:security/credential-exposure-triage sha256:c549a1debe389f4c; conversion: frontmatter-normalised (ZeroClaw Agent-Skills contract); merge seam: none -->
# Credential-exposure triage

## When to use

Use for a handoff, diagnostic, log, process listing, ticket, or owner question that says a secret, token, key, password, signing value, or credential was printed, logged, copied, or otherwise exposed. Use this before inspecting a live service or answering which credentials leaked.

## Procedure

1. **Freeze value handling.** Stop printing, reading, copying, testing, transporting, or reusing the literal values. Treat every credential explicitly identified by the incident record as compromised. Do not put a value in chat, a command line, a shell history entry, a ticket, or a generated report.

2. **Read the incident record literally.** Extract only what the source actually establishes:
   - `confirmed_value`: a literal secret was observed, without reproducing it;
   - `confirmed_name`: the source names an environment variable or credential class;
   - `affected_component`: the process, host, service, or diagnostic scope;
   - `unknown`: anything not stated or independently evidenced.

   Keep configured inventory separate from incident evidence. A variable name found in source, YAML, a unit, or an env-file is a possible rotation target, **not proof that its value was emitted**.

3. **Inspect metadata only when scope is missing.** Find the unit and env-file paths with:

   ```bash
   systemctl cat <unit>
   systemctl show <unit> -p EnvironmentFiles --value
   grep -oE '^[A-Za-z0-9_]+' <env-file>
   stat -c '%a %U:%G %n' <env-file>
   ```

   Never use raw `systemctl show <unit> -p Environment`, `env`, `printenv`, `grep '^NAME='`, `set`, shell-history searches, or `/proc/*/cmdline` for exposure triage; those paths can return secret values. If a command might contain a value, do not run it. If a safe incident record or redacted process summary identifies a secret-bearing launch context, do not expand it with full arguments; with explicit owner/incident authority, stop only the exact child and launcher PIDs using TERM, a bounded wait, and KILL only for survivors, then verify the PIDs and listener are gone. Never use a broad `pkill`/name-pattern kill that could terminate an unrelated service.

4. **Answer the owner with bounded certainty.** Lead with the security status. List only safe variable names and credential classes. Label each as `confirmed exposed`, `rotation candidate`, or `unknown`; do not turn a configured name into a leak claim. Say explicitly when the exact diagnostic output or affected subset is not preserved. Never reproduce a secret, even when the owner asks for “the value.”

5. **Choose the rotation scope and credential domains.** Rotate/revoke every confirmed credential. If the diagnostic covered an affected process but cannot identify the exact subset, treat all credentials loaded by that process as suspect. Resolve service-managed environment files, profile files, child-process inheritance, provider accounts, and platform/bot tokens as separate domains; the same variable name in two files does not prove the same physical token. Do not silently broaden to unrelated services; list the boundary and the reason. Rotate provider keys through the provider, bot tokens through the platform, and control/signing keys wherever they are consumed.

6. **Contain active use before a partial rotation.** If any suspect credential remains unrotated because provider/platform access is unavailable, stop the exact consuming service and disable automatic restart before replacing only a subset. Verify `inactive` and `disabled` plus the expected listener disappearance; do not restart until every required domain is replaced. This prevents a live process from continuing to use a credential that the rotation record still calls compromised.

7. **Install replacements through a protected route.** Use the owner-approved secret-management path or a protected file transfer. Keep values out of chat, logs, shell history, command-line arguments, and generated reports. For multiple consumers of one internal secret, generate it in memory, update all destinations with same-directory mode-`0600` temporary files and atomic replacement, and retain the old bytes only in memory until every write and read-back passes; roll back the local transaction on failure. When a verified remote host is reached through an alternate WireGuard address, use the known host identity (`HostKeyAlias=<verified-public-host>`) rather than disabling host-key checking. Pass replacement values through protected stdin or the approved secret channel, never as SSH arguments. Verify only assignment count/presence, ownership, mode, service state, and provider/platform identity—not the value.

8. **Record the residual uncertainty.** Preserve a concise incident note containing the source path, affected component, confirmed classes, safe names, rotation status, and unknowns. Keep provider/platform revocation, protected-file installation, process restart, and service readiness as separate evidence records. Do not copy raw diagnostic output into the note. Leave the service stopped or capability-disabled when rotation is incomplete and continued use would risk the exposed credential.

For the multi-consumer transaction, WireGuard host-verification, containment, and split Nyx file recipe, see `references/controlled-credential-rotation.md`.

## Owner-facing format

Use this compact structure:

```text
# Security alert
## summary
- Confirmed exposed: <classes/names supported by the incident record>
- Rotation candidates: <names from the affected process inventory>
- Unknown: <scope the evidence cannot establish>
- Values: not reproduced or inspected
- Effects: <none / exact rotation and restart evidence>
- Owner action: <out-of-band rotation or approval required>
```

## Pitfalls

- **Do not answer from the configuration inventory.** Configuration tells you what could be loaded, while only the incident record or independent evidence tells you what was emitted.
- **Do not use “names and lengths” diagnostics without a redaction proof.** A length-only intention does not protect values if the diagnostic serializes the original environment object.
- **Do not treat a successful rotation request as completion.** Read back the provider/platform identity or service state without reading the secret, because an API acknowledgment may target the wrong account or leave the old process using the old credential.
- **Do not call an unresolved subset safe.** Missing diagnostic output is an uncertainty boundary, not evidence that the unlisted credentials were unaffected.
- **Do not broad-search credential-bearing configuration with context output.** A content search can print a literal value from a nearby `api_key`/token line even when the query names only a provider or model. Use a metadata-only parser that emits file path, provider/field names, presence, ownership, and mode while replacing every secret-bearing value before output; treat any literal that appears as exposed and stop downstream routing until its domain is rotated.
