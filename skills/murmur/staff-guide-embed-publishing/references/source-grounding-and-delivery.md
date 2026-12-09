# Source grounding and delivery reference

## Current-source precedence

For a staff guide about a Vonix mod or service, record these before drafting:

1. current project version metadata (`gradle.properties`, package manifest, or release file);
2. built artifact metadata (`META-INF/mods.toml`, `neoforge.mods.toml`, or equivalent);
3. current source and changelog for command/permission/reload semantics;
4. maintained operator docs;
5. generated wiki/imported articles last.

A practical drift pattern: a repository can contain old 1.0.0 operator docs while the current source/artifact is 1.3.x. Do not copy old claims such as “reload is a stub” or old permission node names without checking the current `GuardianCommands`, `PermissionNode`, changelog, and artifact manifest. Say “current source” or “legacy documentation” when needed.

## Native Venary body shape

Write one request per guide to a temporary file:

```json
{
  "channel_id": "<DISCORD_CHANNEL_SNOWFLAKE>",
  "content": "VonixGuardian — command reference",
  "embed": {
    "title": "VonixGuardian — Overview",
    "description": "Short purpose and audience.",
    "color": "#3498DB",
    "fields": [
      {"name": "Operator task", "value": "Exact commands and safety notes.", "inline": false}
    ],
    "footer": "Source/version basis"
  }
}
```

The Venary UI-shaped endpoint accepts one `embed` object per request. On the **native Discord REST path**, `embeds` is an **array** — a single message can carry several small embeds, which is the preferred shape for a readable multi-section card. Use it: it is how a topic gets laid out as 2–5 short embeds instead of one dense one.

```json
{
  "content": "",
  "embeds": [
    {"title": "Section one", "description": "Short.", "color": 3447003},
    {"title": "Section two", "description": "Short.", "color": 3447003}
  ],
  "allowed_mentions": {"parse": []}
}
```

`color` is an **integer** on this path (`3447003` = `#3498DB`; convert with `int(hexstr.lstrip('#'), 16)`). `footer` is an **object**: `{"text": "…"}`. Embeds without a `title` group visually into one joined block.

For a multi-page set, send one request per page sequentially and **name each page by topic** — never number them. Validate the per-embed six-thousand-character total and per-field limits before the first write.

**This shape is the Venary route, not Discord's own schema.** `color` as a hex string and `footer` as a bare string are Venary `embedFromUI()` conveniences; the native Discord REST endpoint rejects both with `400 Invalid Form Body`. Normalize before posting to native REST — see `discord-hybrid-embed-delivery` → `references/direct-rest-normalization.md`. Local bounds validation passes either way, so it is not a schema check.

## Safe credential preflight

Inspect only whether the approved variable/key name exists. Never print its value or read an entire credential-bearing file into model context.

Preferred setup:

```bash
hermes config set env.VENARY_ADMIN_KEY 'vk_live_<rest>'
```

The PAT requires the `discord.send` scope. Start a new session after configuration. If the key is absent, preserve the prepared payload files and report a delivery blocker; do not use the retired JWT-mint route or send a plain Hermes message while claiming native embeds.

## Evidence language

- `HTTP 200` + `{\"ok\":true}`: authenticated endpoint accepted the send request.
- Returned message id: delivery evidence.
- Returned/read-back embed object or visual confirmation: native embed-render evidence.
- Local JSON validation: composition evidence only.
- Local jar/source inspection: source/version evidence only, not live deployment evidence.
- `HTTP 401 Authentication required`: credential/setup blocker.
- `HTTP 403 Forbidden`: PAT scope/role blocker; do not broaden scope silently.

## Guide content pattern

Group pages **by subsystem**, not by exhaustively enumerating every command. A guide set that documents a command surface reads best as:

1. **overview and command map** — the surface, organized by read-only vs mutating vs operator;
2. **one page per command family** (lookup/paging, filters/tokens, mutation, safety flow, permissions, health);
3. **a dedicated pitfalls page** — known failure modes and gotchas, separated so it can be re-read on its own;
4. **moderation separated into commands vs workflow** when the tool has both — the syntax reference and the escalation/audit policy are read at different moments.

Name every page by its **topic**, not a number. Where the tool distinguishes a read-only level from a mutating level from an operator level, make that the organizing axis — it maps directly onto what staff are allowed to do.

Keep each card human-first: **minimal text, one idea per embed**, several embeds per post. Technical paths and versions belong in a footer or low-priority field, never as the opening sentence.

### Pitfalls page as a first-class page

A "Known Pitfalls & Gotchas" page earns its place in an operator set. It is the page staff re-read and the one that prevents repeated support load, so give it its own post rather than burying its content as trailing fields on other pages. Ground each item in the source's own documented failure mode, state the **mechanism** in one clause (why it happens), and — where the source documents one — the version in which it was fixed, so a reader can tell history from live behaviour.

## Grounding an operator-command guide

Read the command's **registration and help output**, not just its docs, and capture:

- real default values (`default radius is 10`);
- real clamp ranges (`perPage` is clamped to 1–50, so asking for 100 silently gives 50);
- real refusal messages, quoted, so staff recognize them in-game rather than filing a bug;
- real severity ordering when the tool assigns one per permission node;
- the **follow-up command** any flag implies.

That last item is the one that turns a guide into a hazard. A documented `#preview` flag with no mention of the `apply`/`cancel` pair that consumes the stored preview leaves staff holding a pending change they do not know how to commit or discard. When a command produces state that another command consumes, both belong in the same set — and the card that documents the producer must name the consumer.

Cross-check the tool's own help text against its handler source. Where they disagree, the source is authoritative and the help text is a stale-doc finding worth reporting.
