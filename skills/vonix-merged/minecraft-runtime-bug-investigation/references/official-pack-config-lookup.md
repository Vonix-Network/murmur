# Official pack config lookup

Use this reference when a player or operator reports a chat, login, or “missing profile public key” issue on a named official pack, or when a live config line “disappeared” after an edit.

## Required order

1. Pin pack identity: name, version, official URL or already-staged archive, live server ID, and the exact file under dispute.
2. Inspect the official pack first. Prefer a hash-matched local staged copy over a second full download. For a large Drive/zip pack, a bounded ZIP central-directory probe is enough if it extracts the exact entry and records the entry SHA-256.
3. Inspect the live file second. Separate:
   - commented documentation (`#  mixin.feature.remove_chat_signing=false # (default)`);
   - an active override (`mixin.feature.remove_chat_signing=true`);
   - absence of any active override (ModernFix then uses its compiled default, which is `false` on 1.20).
4. Inspect the owning mixin/mod side. Source or decompiled bytecode outranks a server log warning. IF the mixin is `@ClientOnlyMixin`, THEN a dedicated-server edit is pack parity, not a confirmed server-side chat repair.
5. Report three labels separately: `observed live`, `official pack`, `candidate cause`. Do not collapse them into one “fix.”

**Done when:** official entry hash, live file hash, active vs commented lines, and mixin side are all recorded.

## Confirmed vs candidate

| Claim | Allowed only when |
|---|---|
| Pack parity | live file matches the official active lines, or the exact missing/extra line is shown |
| Confirmed chat fix | the same player can send chat after the exact candidate, with no other session change |
| Client auth failure | the same player fails signed chat on another online-mode server, or reauth fixes it |
| Server/proxy defect | multiple players fail only on this server after client reauth |

A join line, a restart, or a config save is not chat proof.

## Forbidden first answers

- Do not recommend `mixin.feature.remove_chat_signing=false` as the safest or first live change.
- Do not treat a ModernFix default comment as the official pack value.
- Do not tell the owner they edited the wrong file solely because the active line vanished; startup can rewrite mixin property files to the compiled default when the override is removed.
- Do not weaken `enforce-secure-profile` or `online-mode` to silence the client message.
- Do not mutate production without owner effect authority, a rollback copy of the exact file, and a post-relogin chat test.

## Linggango 6.6.3 incident (2026-08-18)

Pinned artifacts:

- Official Drive pack `1NNw7iMzypOjw9WHEyJD59MSLzEpZDnOG`, 1,764,234,138 bytes.
- Local hash-matched staged copy: `/root/staging/linggango-6.6.3-source.zip`.
- Official `config/modernfix-mixins.properties` SHA-256 `0b3dc3da98e25f084d9340d6f44658fb67338b776a72a1ebfa6c4a3e1ee30482`.
- Official active line: `mixin.feature.remove_chat_signing=true` (plus the commented default `false` on line 49).
- Live Linggango `01a15f29` after the manual edit: SHA-256 `f62fdc70150cd7b53936fb695a9a488b123a5a7ace9d8a358c766b3e2d0e6214`; only the commented default remained.
- Live `server.properties`: `online-mode=true`, `enforce-secure-profile=true`.
- Official pack ModernFix jar: `mods/modernfix-forge-5.27.72+mc1.20.1.jar`. No ChatReporting/NoChatReports jar was present in that pack.

ModernFix 1.20 source (`embeddedt/ModernFix` `1.20` branch):

- default `mixin.feature.remove_chat_signing=false`;
- mixins are `@ClientOnlyMixin`;
- they replace the client `ProfileKeyPairManager` with `EMPTY_KEY_MANAGER` and force `ChatTrustLevel.SECURE`.

Lesson: the first agent recommended `false` from a live-server warning and never opened the official pack. That advice moved the live server **off** official 6.6.3 parity. The owner then restored the question correctly: compare the official pack, then say whether the live line is pack-correct. Restoring `true` is the official-pack answer. It is still **not** a confirmed chat fix for one player with a missing Microsoft profile key.

## Report shape

```text
Official pack: <name/version/hash>
Live file: <path/hash>
Official active lines: <exact>
Live active lines: <exact or none/default>
Mixin side: client-only | server | both | unknown
Diagnosis: pack-parity | client-auth | server-proxy | unknown
Confirmed fix: no until a post-change chat test
Owner action: <restore official line / reauth client / do not change>
```
