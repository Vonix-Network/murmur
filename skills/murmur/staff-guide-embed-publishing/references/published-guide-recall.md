# Recalling a published staff guide

Use when the owner asks what admin guides were sent to Discord, whether a specific guide went out, or to find/reuse one that was published earlier.

## Two evidence sources, updated at different times

| Source | Where it lives | What it proves | Survives a server migration? |
|---|---|---|---|
| Publish-time send record | target channel history / message ID | the guide was actually posted, with timestamp, author, embed shape | yes, in the channel |
| Current channel state | authenticated channel-history read-back | the guide still exists, or was edited/retracted | yes, in the channel |
| Skill reference describing the guide | skill `SKILL.md` and `references/` | nothing about publication — only the class procedure and the composition pattern that worked | NOT applicable; its own timestamp is when the skill was authored |
| Local Hermes session DB | local `state.db` messages | what this agent did; **not** external channel history | only if migrated |

A guide can be fully documented in a skill and have no retrievable publication record at all. Both statements are true at once and the answer must hold both.

## Known guide inventory (structure only — verify publication by channel read)

| Guide | Shape | Notes |
|---|---|---|
| LuckPerms / VSU admin guide | one rich embed, 9 fields: create/inspect groups, parent hierarchy, give/remove permissions, prefix format, web GUI workflow, contexts + temporary access, Vonix/VSU node map, debug checklist, golden rules | grounded in LuckPerms upstream docs plus local VSU prefix-parsing source |
| Guardian admin guide | numbered 4-part series `1/4`–`4/4` | see the `## Guide composition` series in `SKILL.md` for the section split; publish one embed per part, sequentially |
| Guardian testing guide | single guide with an explicit post-completion gate | was published **before** the work it described finished, then retracted and re-queued. The gate "post only after the work completes" exists because of this; the retraction pattern is the recovery, not the fix. |

The inventory tells you a guide class exists and how it was shaped. It does **not** authorize a statement that any of them is currently in any channel.

## Recall procedure

1. Scope the request: one named guide, all guides in a period, or "was anything sent".
2. Grep the skill tree for the guide class and topic. Read references that name a guide. Record them as *pointers with structure*, and record the reference file path as the evidence location.
3. Resolve target channel snowflakes and read history through the authenticated admin route. Match on title, field names, footer, author, timestamp — not title alone.
4. Grade the answer:
   - **retrieved** — channel read returned the exact message(s); report message ID, timestamp, channel, author, embed shape.
   - **identified** — structure and existence of the guide class are established from references, but no channel read; report as `publication-unverified`.
   - **not established** — nothing found in either source. Say so plainly; do not infer absence from an empty skill search.
5. Name the evidence gap the search exposed, and what read would close it.

## Pitfalls

- Reporting a skill reference as "the guide we sent". The reference is the pattern that worked, not the artifact. This is the single commonest error in this task.
- Inferring "no guide was ever sent" from an empty local session-DB or skill search. Absence of local evidence is not absence of publication — the channel is the authority.
- Treating a migrated skill library as a channel archive. After a server move, the round trip between a document and its publication record can be broken even when the producing agent migrated cleanly; check both sides before saying either is missing or present.
- Presenting a documented structure as retrieved content. "Here are the 9 fields it used" and "here is the message" are different claims.
- Fabricating a date, channel, or message ID to close a partial answer. Report the grade instead.

## Report shape

- **What it was:** guide name, shape, field/section structure.
- **Where the record lives:** channel + message ID + timestamp, or `publication-unverified` with the exact missing read.
- **Source grade:** retrieved / identified / not established, with the source path for each.
- **Gap and next action:** the specific read that would upgrade the answer, and whether it needs owner authorization.
