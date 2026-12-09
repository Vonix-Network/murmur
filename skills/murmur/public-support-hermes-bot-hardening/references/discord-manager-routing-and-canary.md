# Discord manager-bot routing and canary procedure

Use this reference when Oro remains the owner-facing System Hermes Admin while domain managers receive separate Discord identities. It records the reusable pattern learned from the manager/profile topology work; it is not a live deployment receipt.

## Topology

- `default` / **Oro** is the owner-facing System Hermes Admin and primary cross-domain route.
- `tectonic` / **Tecton**, `venary-manager` / **Sid**, `minecraft-dev-manager` / **Cody**, and `venix` / **Venix** remain separate domain identities.
- Most conversation should pass through Oro. Manager bots are bounded, least-privilege specialist entry points, not replacement orchestrators.
- Activate one new identity at a time. Recommended order: Oro canary, Tecton, Sid, Cody, Venix. Read back Venix's existing identity before its stage.

## Candidate-first workflow

1. Pin the exact sanitized candidate with guild, canary channel, owner user, manager profiles, routing order, thread policy, negative tests, forbidden effects, and parent-gate digest.
2. Run parent structural/secret gates against the candidate.
3. Run the actual independent read-only Sol route against the exact packet. A Sol reviewer that has only file paths and no tools cannot verify the packet; embed the exact candidate, pin, and gate contents or provide a verifier-visible evidence packet.
4. If Sol requests a material change, issue a successor candidate and fresh gates/review. Never patch a frozen candidate in place.
5. Apply only after the exact candidate receives an advisory Sol `ACCEPT` and the owner separately authorizes the effect.

## Safe Discord policy

For a private canary, use the live-supported environment keys:

```text
DISCORD_ALLOWED_CHANNELS=<canary-parent-channel-id>
DISCORD_REQUIRE_MENTION=true
DISCORD_THREAD_REQUIRE_MENTION=true
DISCORD_FREE_RESPONSE_CHANNELS=
DISCORD_AUTO_THREAD=true
DISCORD_ALLOW_BOTS=none
```

`DISCORD_ALLOWED_CHANNELS` applies to the parent channel and its threads. `DISCORD_THREAD_REQUIRE_MENTION=true` prevents a bot from treating thread participation as an implicit mention. Keep free-response channels empty when mentions are required.

Preserve existing human allowlist entries. Deduplicate them and add the approved owner ID if absent; do not replace the existing allowlist with a guessed single-user list. Never enable Administrator permission, allow-all users, DM bypass, bot-to-bot loops, cross-domain fall-through, or public manager channels as part of the canary.

## Secret and profile boundaries

- Create a distinct Discord application/bot identity per activated manager, or record an explicit approved reuse exception.
- Never reuse the default bot token across profiles.
- Tokens are installed only through an approved local secret path; never request, print, copy, or persist token values in chat, prompts, reports, skills, or candidate packets.
- Use a distinct `HERMES_HOME`, profile, `.env`, and service identity per bot. Inspect env files structurally and report only key presence, counts, modes, hashes, and non-secret policy values.
- A saved `.env` policy is not live activation. Profile environment values are read at process start; a reload that returns success is not enough unless the live process adopts and read-back proves the new policy.

## Required positive and negative gates

Before advancing to the next identity, verify:

- exact bot application, token/profile binding, gateway unit, guild, parent channel, and thread mapping;
- authorized owner mention in the correct canary channel;
- originating-thread reply;
- no mention, wrong bot mention, multiple bot mentions, wrong guild/channel, DM, unauthorized user, webhook/bot-authored message, malformed/stale thread, duplicate event, reconnect, token/profile mismatch, and simultaneous-startup denial;
- no bot loop, no cross-domain manager fall-through, and no Administrator permission;
- per-profile disable/rollback controls, gateway audit, health, and fresh process evidence.

Service-active, Discord-connected, a successful configuration write, or a clean transport exit does not prove the user path. If Discord API access is unavailable to Hermes, leave the live user-path gate explicitly pending for the owner to exercise in the canary channel.

## Owner activation boundary

Acceptance is separate from activation. Profile `.env` writes, gateway start/reload/restart, Discord messages, bot application creation, and public-channel expansion each require explicit owner effect authority. When operating inside the live Discord gateway, do not self-restart it; use the approved separate-shell/operator path or report the exact owner command and blocker.

## Evidence locations

For this workflow, keep the candidate, parent gates, Sol report, acceptance record, and runtime receipt as separate files. Record exact paths and hashes, but never include credential values. A successful prior review becomes stale after any candidate, policy, reference, or support-file change; issue a successor and rerun affected gates.
