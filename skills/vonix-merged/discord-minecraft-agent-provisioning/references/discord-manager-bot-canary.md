# Discord manager-bot canary and thread-routing gates

This reference extends dedicated Discord personality provisioning to Oro-managed domain bots.

## Topology

Keep `default` / Oro as the owner-facing System Hermes Admin and primary cross-domain route. Prepare manager identities in this order: Oro canary, Tecton, Sid, Cody, then Venix. Activate one new identity at a time; read back Venix's existing bot and gateway identity before its stage.

Manager bots are bounded domain entry points, not replacement orchestrators. Most work should route through Oro. Do not permit cross-domain fall-through or bot-to-bot loops.

## Candidate and review

Pin the exact sanitized candidate with guild, canary parent channel, owner user, profile-to-bot mapping, thread policy, rollout order, negative tests, forbidden effects, and hashes. Run parent gates, then send the exact embedded candidate/pin/gate packet to the independent read-only Sol route. File paths alone are insufficient when the verifier has no tools. Any material review repair creates a successor pin and requires fresh gates/review.

Sol advises only. Apply only after the exact pin is accepted by the verifier and the owner separately authorizes profile/env writes and gateway activation/reload.

## Policy

For a private canary, use the verified live keys:

```text
DISCORD_ALLOWED_CHANNELS=<canary-parent-channel-id>
DISCORD_REQUIRE_MENTION=true
DISCORD_THREAD_REQUIRE_MENTION=true
DISCORD_FREE_RESPONSE_CHANNELS=
DISCORD_AUTO_THREAD=true
DISCORD_ALLOW_BOTS=none
```

The allowed channel setting covers the parent channel and its threads. Thread participation must not count as an implicit mention when explicit mention-only behavior is requested. Preserve and deduplicate existing approved users; add the owner if absent; never replace the allowlist blindly.

Deny unknown users, DMs, public channels, webhook/bot-authored messages, Administrator permission, and unapproved roles. Keep separate profile homes, tokens, services, and audit/rollback records. Never reuse Oro's token across profiles.

## Fresh-process and verification boundary

A successful `.env` write or service-active state is not runtime adoption. Profile environment values are read at process start. After a scoped fresh process/reload, read back the live process policy and then test an authorized mention plus the negative paths: no mention, wrong bot, wrong channel/guild, unauthorized user, DM, bot loop, malformed/stale thread, duplicate event, reconnect, and token/profile mismatch.

If the current conversation is running inside the gateway, do not self-restart it. Use the approved separate operator-shell path or report the exact owner-side command and preserve the runtime state as blocked.

## Secret boundary

Never request, print, copy, or persist Discord bot tokens in chat, prompts, skills, reports, or candidate packets. Install tokens only through an approved local secret path. Report only key presence, ID counts, policy values, permissions, hashes, process state, and user-path evidence.
