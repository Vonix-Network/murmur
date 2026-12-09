---
name: discord-formatting
description: Use for Discord formatting and multiline code blocks.
license: MIT
author: Oro / Vonix
version: 1.0.0
category: discord
---

<!-- provenance: hermes-oro:discord/discord-formatting sha256:e812c307ab4d2b33; conversion: frontmatter-normalised (ZeroClaw Agent-Skills contract); merge seam: none -->
# Discord Formatting Router

Use this top-level discoverability router whenever a response needs cleaner Discord formatting, a status/control-plane presentation, a multiline code block, or an embed.

## Routing

- **General readable replies, multiline entries, and fenced blocks:** load `discord-rich-messaging`.
- **Pass/fail/status/control-plane cards:** load `discord-status-cards`.
- **Native embeds, `EMBED:/path.json`, or gateway/plugin delivery:** load `discord-hybrid-embed-delivery`.

Load only the narrowest specialist needed. For a structured status reply that also needs a native card, load the status-card and hybrid-delivery specialists together.

## Conciseness is the default (owner standing preference)

The owner has stated he wants short, concise replies by default — especially
during iterative build/vibe-coding sessions where many turns happen in a row.
Treat verbosity as the failure mode, not as thoroughness:

- Lead with the answer or the verdict. No preamble, no restating the request,
  no narrating tool calls the owner can already see.
- One idea per line; bullets over paragraphs. Keep routine process out of the
  reply entirely — report decisions, pass/fail evidence, changed paths,
  blockers, and owner actions, and nothing else.
- A one-line question gets a one-line answer. Finished work gets a short report
  of what changed, what is verified, and what is left.
- Expand only when the owner asks, or when a risk/authority boundary genuinely
  requires the longer form (a retraction, an R4 gate, a safety blocker). Even
then: say the important part first and keep the rest tight.
- In a Discord thread where the owner is hearing replies through TTS, write short, grammatically correct, speakable sentences with minimal markup. **When the owner says he is on voice — or names a physical limit like a migraine — stop using tables, nested bullets, and status-card layouts entirely**: those are read aloud as noise (a table becomes every cell in sequence) and cost him effort to scan. Answer in two or three plain spoken sentences, then stop. Keep the structured form for the artifact or the next text-mode turn. Do not respond to "short short message" with a shorter version of a table. Do not put a long document into a TTS-bound reply; attach the verified file with a brief introduction. Repair obvious voice-dictation false starts and dropped words silently rather than repeating the accidental wording back. Clarify only when ambiguity changes the deliverable.
- Respect the difference between **delivery** and **artifact content**: a 500-paragraph request needs 500 substantive, individually numbered paragraphs, mechanically counted, then an attachment if speaking all of them would flood the thread.
- Use one consolidated message per build update or handoff, not a sequence of numbered posts. Put the decision, checked evidence, blocker, and owner action in that message; attach one Markdown brief for detail or a checked ZIP for a larger screenshot set. Keep key frames inline, state the archive count, and say which authoritative brief a correction supersedes.

## Fenced blocks truncate for some readers — put findings in prose

A fenced block is not a reliable delivery channel. A reader on a platform or client
that reflows or clips message bodies may receive the block **truncated mid-line**, so
a command, an exit code, or the totals inside it never arrive — even though the
surrounding prose does. The owner experienced exactly this repeatedly in one thread
and had to ask twice for the same facts, then stated the constraint outright: the
results must be in plain prose.

Rules that follow:

- **Any fact the reader must act on goes in prose, outside a fence.** Exit codes,
  pass/fail totals, commit hashes, branch names, file paths, model names, the
  verdict of a probe. A fenced block may *also* show it; it may not be the only
  carrier.
- Tables are the same hazard as fences on a reflowed client — a table that loses a
  column loses its meaning. Convert a table to labelled lines when the content is a
  verdict rather than a dataset.
- When several items are outstanding, number them in prose and answer each in one or
two sentences. Do not answer five questions as five code blocks.
- If a reply is long enough that you are tempted to fence whole sections, that is a
  signal to attach a file and summarise the verdicts in prose instead.
- Do not assume another participant's rendering matches yours; state the constraint
  for the reader who reports it, and keep it for the rest of that thread.

## Multiline-entry rule

Whenever a logical entry has multiple related lines and benefits from alignment or copying—paths, skills, files, artifacts, IDs, commands, or similar lists—keep the heading and explanatory prose outside the fence and put the complete entry in one fenced `text` block. Do not render every line as a separate inline double-backtick span. Use separate fences for separate logical sections.

## Naming note

The three specialist skills currently live under the filesystem category `vonix/` for ownership/organization. Their load names are the bare names shown above; `vonix/` is not part of the normal trigger name. This router exists at the top level so a fresh session can discover the Discord formatting family without knowing the Vonix category layout.

## Boundary

This router is navigation metadata, not delivery or acceptance evidence. The specialist skills own their detailed formatting, safety, delivery-surface, and verification rules.
