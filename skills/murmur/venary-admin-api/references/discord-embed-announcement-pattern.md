# Discord embed announcement pattern via Venary

Recipe for sending a polished embed to a Vonix Discord channel through the Venary bot, in a way that survives LLM redaction of long opaque tokens and doesn't leak the JWT secret through the agent's command echo.

## Why this pattern

`send_message` ships plain markdown as "Hermes Agent". For ANY Vonix channel announcement (server updates, per-game-server hotfixes, moderation notices, modpack bumps, maintenance windows), the operator wants the **Venary bot voice with a real embed**, not a Hermes plain-text post. WeedMeister has called this out explicitly when the wrong path was taken — the lesson is now baked into `venary-admin-api`'s SKILL.md as a house rule.

## Recipe (PAT — PREFERRED)

As of 2026-06-29 the legacy JWT-mint flow is **dead** at the server. Minting `{id: <admin-uuid>}` with `JWT_SECRET` and calling `/api/admin/discord/send` now returns:

```
HTTP 401 {"error":"assurance_required","required":"low","current":"legacy",
          "message":"This action requires assurance level 'low'. Please re-authenticate with a passkey."}
```

That exact fingerprint = the server tagged your JWT `auth_method='legacy'` and rejected it at `requireAssurance('low')`. Do **not** retry — there is no JWT path. You need a PAT.

### Setup (one-time per box)

If `grep -cE '^VENARY_ADMIN_KEY=' /etc/venary.env` returns `0` and `/root/.hermes/secrets.env` is missing, the PAT is not yet wired. Ask the operator to:

1. Mint a PAT at https://admin.vonix.network/api-keys with **at minimum** `discord.send` scope (add `discord.fetch_messages`, `users.read`, etc. as needed for the broader announcement workflow).
2. Run `hermes config set env.VENARY_ADMIN_KEY 'vk_live_<rest>'` — never paste the token into chat.
3. Start a new Hermes session so the env var lands.

Until the PAT exists, the only fallback is: (a) hand the operator the embed JSON for them to fire from the admin dashboard's "Send announcement" button, or (b) post via `send_message` as Hermes Agent in plain markdown (looks unofficial — only acceptable when the operator explicitly accepts that trade-off).

### Send

1. **Write the embed JSON to a tmpfile** — do NOT inline it on the curl command line. Embed bodies have multiline `description` and `value` strings; reconstructing them through the LLM's command echo is error-prone and slow.

```bash
# /tmp/<channel-purpose>-embed.json
{
  "channel_id": "1517967470982463658",
  "embed": {
    "title": "🔧 Optional Client Hotfix — GeckoLib (Isle of Berk dragon crashes)",
    "description": "Short lead paragraph.\n\nCan have a fenced code block:\n```\nstack trace excerpt\n```\n\nAnd flow back to prose.",
    "color": "#5865F2",
    "fields": [
      {
        "name": "📦 Download",
        "value": "**Refined `v1.18.2-3.0.57+refined.1`**\n[Get the jar →](https://github.com/Vonix-Network/GeckoLib-Refined/releases/tag/v1.18.2-3.0.57%2Brefined.1)",
        "inline": false
      },
      {
        "name": "👥 Who needs it",
        "value": "• Affected players: install this.\n• Everyone else: optional.\n• Server-side: not required.",
        "inline": false
      },
      {
        "name": "🛠 Install",
        "value": "1. Stop Minecraft\n2. Delete `<old>.jar` from `mods/`\n3. Drop in `<new>.jar`\n4. Launch",
        "inline": false
      }
    ],
    "footer": "Community-maintained fork — upstream hasn't shipped since Oct 2024"
  }
}
```

2. **Curl with the PAT** — single shell command, no helper script needed:

```bash
curl -sS -X POST \
  -H "Authorization: Bearer $VENARY_ADMIN_KEY" \
  -H "Content-Type: application/json" \
  --data-binary @/tmp/<channel-purpose>-embed.json \
  http://127.0.0.1:3199/api/admin/discord/send
```

Expect `HTTP 200 {"ok":true}`. If you get `401 {"error":"assurance_required",...,"current":"legacy"}` you accidentally minted a JWT instead of using the PAT — recheck `$VENARY_ADMIN_KEY` is set to a `vk_live_*` string. If you get `403 {"error":"forbidden"}` the PAT's scope set is missing `discord.send` — operator needs to remint with the scope added.

3. **Clean up**:

```bash
rm -f /tmp/<channel-purpose>-embed.json
```

## Recipe (legacy JWT-mint — DEAD, do not run)

> **REMOVED 2026-06-29.** Documented only so the next agent recognizes the failure signature and doesn't waste a turn debugging it. If you see code or skills that still reference this pattern, treat it as a bug and patch them to the PAT recipe above.

The old flow minted a 60s JWT in-process by reading `JWT_SECRET` from `/etc/venary.env` and signing `{id: <admin-uuid>}`, then called the admin endpoint with that bearer. The server now tags any such token `auth_method='legacy'` at verify time and rejects it at every admin gate (`requireAssurance('low')` and higher). There is no workaround on the JWT path — the assurance ladder was added precisely to close this primitive.

Failure signature to recognize:

```
HTTP 401 {"error":"assurance_required","required":"low","current":"legacy",
          "message":"This action requires assurance level 'low'. Please re-authenticate with a passkey."}
```

Old helper script (`/tmp/venary-admin-call.js` calling `jwt.sign(...)` with `cfg.resolveJwtSecret()`) and its `sudo bash -c 'source /etc/venary.env; ... node /tmp/venary-admin-call.js POST ...'` invocation are **archived** — do not reproduce them. The PAT curl above replaces the whole helper.

## Color palette (Vonix house style — see also `pterodactyl-game-server-ops`)

- 🔴 `0xE74C3C` / `"#E74C3C"` — ban / strike / warning
- 🟢 `0x2ECC71` / `"#2ECC71"` — unban / pardon / approval
- 🟡 `0xF1C40F` / `"#F1C40F"` — maintenance / warning notice
- 🔵 `0x3498DB` / `"#3498DB"` — info / status update
- 🟠 `0xE67E22` / `"#E67E22"` — escalation / appeal / per-server hotfix
- 🟣 `0x5865F2` / `"#5865F2"` — Discord blurple, neutral cross-server announcements

Pass color as **either** an integer (`5865954`) or a hex string with leading `#` (`"#5865F2"`). The endpoint coerces both. Empty string `""` is rejected by Discord API → 400 — omit the key entirely if you don't want a color.

## Pitfalls

- **`send_message` is NOT a substitute.** The Venary bot voice is what the operator and the community recognise as official. Hermes-direct plain markdown looks like a debug message and erodes trust on channels meant for public consumption.
- **Multi-embed batches:** `embeds: [<embed1>, <embed2>, ...]` is supported by the Discord API but the Venary route's `embedFromUI()` shape is single-embed via the `embed` key. For multiple embeds in one message, send multiple POSTs.
- **Channel ID, not channel name.** `channel_id` is the Discord snowflake (`1517967470982463658`), not `#server-updates`. Grab it from a channel link in Discord or from the route announcer in dashboard.
- **`field.value` is capped at 1024 chars** by Discord API. Long install instructions / disclaimers go in the embed `description` (4096 chars) or get split across multiple fields.
- **Markdown links work in `value` AND `description`,** but NOT in `title` or `footer`. Plain text only there.
- **`%2B` for `+` in URLs.** GitHub release tags like `v1.18.2-3.0.57+refined.1` URL-encode to `v1.18.2-3.0.57%2Brefined.1`. The browser handles this on click, but if you copy-paste the un-encoded URL into a markdown link with `+`, Discord renders the bare `+` as a space. Always pre-encode `+` to `%2B` before putting the URL in the embed.
- **Video URL + custom embed in the same POST → no unfurl.** Discord's anti-double-embed rule suppresses the YouTube/Twitch/Vimeo auto-unfurl whenever the message also carries a custom embed. Symptom: the link renders as plain blue text above the rich embed, with no playable preview tile. There is NO Venary-route shape that produces both in one message because `embedFromUI()` returns a single-embed array and the URL auto-unfurl is a separate "embeds" entry that the platform suppresses when a developer-supplied embed is present. **Fix: post twice.** First POST = the rich embed (no `content` URL). Second POST = `{"channel_id": "...", "content": "<youtube-url>"}` with NO `embed` key — Discord then unfurls into the inline playable tile. They render as two adjacent messages in-channel, which reads cleanly and is the standard Vonix pattern. Don't waste a turn trying to make a single POST do both.

## Templates

- `templates/moderation-ban-embed.json` — ban announcement embed (red `#E74C3C`, "Banned Players" + "Reason" + "Server" fields, moderation footer). Copy, fill placeholders, fire via the PAT recipe above. For unbans flip color to `#2ECC71` and title verb.

## Worked example: GeckoLib-Refined v1.18.2-refined.1 announcement (June 2026)

After the hotfix release shipped, two embeds went out:

1. To `#server-updates` (`1517967470982463658`) — blurple, broad-audience "optional client hotfix" framing with install steps + the "who needs it" matrix + bytecode-source provenance link.
2. To `#isle-of-berk` (`1498219702428766269`) — orange, IoB-focused, names the specific dragons (Skrill, Monstrous Nightmare) that triggered the bug, same install steps.

Both delivered `HTTP 200 {"ok":true}`. The earlier mistake — sending the same content via `send_message` as plain markdown first — was left for the operator to clean up manually since the Hermes bot doesn't typically have message-delete permission on Vonix channels and the embed clearly replaces the plain version.

## Retraction pattern — sent an embed prematurely

The Venary bot generally lacks message-delete permission in Vonix channels (verified as a standing constraint). If you send an embed too early — a testing guide that was supposed to publish only after work completes, an announcement drafted for the wrong channel, a preview of pricing that you later find is wrong — you cannot un-send it.

**Send a retraction embed to the same channel.** Amber `#F5A623`, short body, "⏸️ Please disregard for now" or "⚠️ Correction below" as title, one paragraph explaining what to ignore and why, footer `Hermes Agent — retraction`. Keep it short: recipients scan for the retraction and move on.

Real session (2026-07-03): the VonixGuardian testing guide embed went out to `<#1522551829039153262>` before the overnight work was finished. WeedMeister's rule was "testing guide goes out AFTER all work is completed." No delete permission → fired a retraction embed in the same channel referencing the earlier one, then re-queued the real testing guide for post-completion delivery.

Template:

```json
{
  "channel_id": "<same-channel>",
  "embed": {
    "title": "⏸️ <short retraction verb>",
    "description": "The <thing> posted above went out prematurely. <one-sentence why>. Please ignore until the corrected version reposts here. No action needed. Sorry for the noise.",
    "color": "#F5A623",
    "footer": "Hermes Agent — retraction"
  }
}
```

**Do not retract by editing the original.** Even when the bot has edit permission, editing a shipped announcement into "please ignore" is worse UX than a new retraction embed — recipients who saw the original notification never see the edit.

**Content-side prevention.** When the user says "send X only after Y is done," bake that gate into your plan doc / mental model. Don't fire the embed just because you're already writing embeds. Real session cost: one retraction round trip + the credibility hit of an in-channel "please disregard" line, both avoidable.
