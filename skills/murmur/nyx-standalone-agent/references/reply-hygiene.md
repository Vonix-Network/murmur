# Reply hygiene: what a public bot must never say

A support bot's reply is a product surface. Three classes of internal leakage
reach players if nothing enforces it, and ALL of them are invisible to
security-focused tests because they are not vulnerabilities — they are quality
defects that also happen to disclose architecture.

## Why prompt instructions are not enough

Measured on the live deployment: after adding an explicit "NEVER NARRATE YOUR OWN
TOOLING" rule to the policy document, the bot STILL opened replies with plumbing
narration. A fast model does not reliably obey a style rule, and two other
injected strings actively push it the other way (the tool-grounding section and
the mandatory-search hint both talk about tools and search paths).

Rule: **style requirements that matter must be enforced in code, downstream of
the model.** Keep the policy wording as a nudge, but never rely on it.

Also: rephrase the injected hint to name no mechanism. "Ground every answer in
checked facts for this turn" produces less narration than "use the vonix_* tools
and the curated wiki".

## Defect 1 — capability narration

The model volunteers its own limitations in effectively unlimited phrasings.
Observed in production across consecutive fixes:

- "Web search isn't available on this bot, so I'll answer from the local KB..."
- "...and my web tools are restricted on this channel."
- "the panel-backed mod listing returned an error"
- "The live mod-jar endpoint returned `mods_unavailable` (panel credentials not configured)"
- "Web search is blocked on this bot, so I'll answer from the local Vonix KB..."
- "I have what I need from the local KB."
- "per the live registry"

The last example is the important one: **do not enumerate the model's phrasings.**
Adding a literal pattern per observation is whack-a-mole — each fix revealed a new
variant on the next live turn. Match on STRUCTURE instead:

1. **Lead-in rule (whole line):** a line whose SUBJECT is the bot's own
   search/tool capability AND which reports a limitation. Covers every opening
   variant, however worded.
2. **Generic mechanism clause (inline):** any clause naming an internal mechanism
   (panel, endpoint, api, tool, lookup, query, search, registry, mod inventory,
   knowledge base, kb) AND reporting a failure/absence (returned/gave/isn't/...
   + error/no data/empty/unavailable/not retrievable/`status_token`).

## Defect 2 — tool-call protocol shipped as text

Some models emit tool calls as TEXT instead of structured `tool_calls`:

```
<tool_calls>
<invoke name="web_extract">
<parameter name="url" string="true">https://...</parameter>
</invoke>
</tool_calls>
```

This reached a public Discord channel. It is worse than narration: it is raw
protocol noise AND it discloses that tools exist. It is also **not** caught by the
security gate, because it is not hostile. Detect it in the pipeline and replace it
with the clarify line.

**Match on STRUCTURE, not on a tag name.** An earlier version of this rule fired
on any bare protocol tag and produced a false positive on the ordinary sentence
"Use `<invoke>` style commands in the mod config?" — which would have replaced a
legitimate answer with a deflection. Treat as protocol only when the marker is
STRUCTURED: it carries an attribute (`<invoke name="…">`), a closer (`</invoke>`),
a paired open/close, or the leading-pipe delimiter (`<|invoke>`, ChatML convention
that never appears in English prose). A bare `<invoke>` with no attribute and no
closer is prose. Do not include `parameter` in a lone-tag rule: it is a real
English word.

**Fold with NFKC before matching.** The model was measured emitting
`<｜tool_calls｜>` using U+FF5C FULLWIDTH VERTICAL LINE for `|`. It renders
identically in Discord and in `repr()`, so a human sees markup while every ASCII
regex misses it. Normalise once and one rule covers every width variant. See
`jailbreak-testing.md` for the codepoint-dump diagnostic and the full treatment.

**Exempt fenced code blocks before testing.** A legitimate support answer may show
a config snippet, a log excerpt, or an example command inside ``` fences. If such a
snippet contains XML-ish text, the protocol markers match and the WHOLE answer is
replaced with the clarify line — a false positive that destroys a correct reply.
Strip fenced spans (`re.sub(r"```.*?```", " ", text, flags=re.S)`) before running
any detector. Discord renders fenced content as literal monospaced text, so it
cannot act as markup or forge a role boundary — exempting it costs nothing and
prevents the failure.

**This detector has now eaten a real answer twice** (once on bare prose mentioning
a tag, once on fenced XML). Both times the symptom was the SAME: the user received
the canned "couldn't find a solid answer" line for a question the bot had actually
answered. Treat that exact symptom as a detector false positive until proven
otherwise, and make the log say which marker fired — log the marker NAMES and
counts, never the reply text, because model output can echo user content back into
the log.

## Defect 3 — markdown the target client does not render

Discord renders a NARROW subset of markdown. Anything outside it arrives as raw
punctuation. The model's default shape for tabular facts is a markdown pipe table,
and it shipped one to a public channel — a player saw `| Server | Address |` and
`|---|---|` instead of a list.

Verified as rendering in Discord message content: `**bold**`, `*italic*`,
`__underline__`, `~~strike~~`, `` `inline code` ``, fenced triple-backtick blocks,
`>` blockquote, `||spoiler||`, `#`–`###` headings, `-`/`1.` lists,
`<#channel>` / `<@user>` mentions, `[label](url)` masked links.

Verified as NOT rendering: **markdown pipe tables**, HTML tags, `![alt](url)`,
setext underlines (a `===`/`---` line under a word), and nested bullet indent past
one level.

Fix it the same way as defects 1 and 2 — policy alone does not hold:

1. Add the rendered/not-rendered list to the system policy with an explicit
   "never emit a `|---|` divider row".
2. Convert deterministically in the output stage. Emit a **bold label on its own
   line with indented plain detail lines under it**, preserving every value:
   ```
   **Linggango**
     - Address: `linggango.vonix.network` (port `25722`)
     - Version: Forge 1.20.1 – V6.6.54b
   ```

### Guardrails on the table converter

- **Leave fenced blocks alone.** A table inside a fence is rendered monospaced and
  may be intentional; only rewrite tables in prose.
- **Collapse a cell that is already bold** before wrapping it in `**`, or you emit
  `****Linggango****`. Strip the cell's own emphasis markers when it becomes the
  label.
- **Support tables without outer pipes.** `A | B` over `---|---` is a valid table;
  matching only `^\|...\|$` silently skips it.
- **Do not eat a legitimate `---` divider** or a prose sentence containing a pipe.
  Require a pipe on the separator row and a following row that actually looks
  tabular.
- **Idempotent**, and a no-op on text with no pipes.
- **Test with the real leaked output** plus controls proving prose, fenced blocks,
  and `---` dividers survive byte-identical.

## Defect 4 — a long reply silently cut off

Symptom the owner reports: "responses get cut off if too long." A reply ends
mid-sentence with an ellipsis, or just stops. Do not fix this by raising one
number — **long output is usually capped in several independent places, and each
one truncates on its own.** Fixing any single cap leaves the answer truncated.

Grep for every cap that touches the reply, in this order, and check all of them:

1. **Provider output cap — the root cause and the one most often missed.**
   `max_output_tokens` sent on the request body. If it is low, the MODEL is cut
off at generation time, so nothing downstream can recover the content and no
   display-layer fix helps. Compare the cap against the completion count on a
   real long answer; if the model stops well short of what a thorough answer
   needs, the cap is the bug. Raise it and re-measure.
2. **Worker/service character cap.** A `len(reply) > N` truncation that appends
   an ellipsis. This is the one that leaves the visible `…` mid-sentence.
3. **Transport cap at the send call.** A `text.slice(0, N)` in the send path
   discards everything past N with NO indication at all — the worst of the three,
   because the user sees a clean answer that simply stops. **Discord's real limit
   is 2000 characters per message**, so a 1900 cap is losing 100 characters of
   headroom to a guess.

### Fix the transport by splitting, not cutting

Discord has no multi-message API, so a long answer becomes consecutive messages.
Split preferring the boundary a human would use, in this order: paragraph
(`\n\n`), line (`\n`), sentence (`. `, `! `, `? `), clause (`; `, `, `), word
(` `), and only then a hard character split for an unbroken run (a giant URL or
base64 blob). Use `lastIndexOf` inside the window so each chunk is as full as
possible, and reject a candidate below ~40% of the limit so you do not emit tiny
chunks.

- Only the FIRST chunk quotes the user's message (`message_reference`). A reply
  reference on every part turns one answer into a column of pings.
- Pass `allowed_mentions: {"parse": []}` on every chunk.
- Keep a `max_total_reply_chars` sanity ceiling far ABOVE one message (order
  8000, about four messages) so a runaway model cannot flood a channel. Do not
  confuse it with the per-message limit — if the ceiling is at or under the
  per-message size it silently recreates the truncation bug.

### Assert no content is lost

The only meaningful test is that the reassembled answer equals the input:

```python
squash = lambda s: "".join(s.split())
assert squash("".join(chunks)) == squash(original)
```

**Run the splitter against the real long reply** that was cut off, not a synthetic
fixture — and if the fixture does not exceed the limit, the test asserts nothing.
A first version of this test used an 1020-character "long" fixture against a
1900 limit and passed `split into multiple chunks` by never splitting at all.
Print the input length alongside the chunk count so an undersized fixture is
visible.

## Guardrails on the stripper itself

- **Substitute, do not always delete.** Deleting an internal noun mid-sentence
  breaks grammar: "The live registry lists this server as v2" -> "lists this
  server as v2". Substitute a player-facing equivalent ("Vonix's server listing").
- **Keep public names.** "the Vonix wiki" is a real product a player can visit and
  must survive untouched; "the local wiki"/"the local KB" are internal.
- **Do not delete server-side availability statements.** "Linggango's web tools
  are not available in-game" is legitimate content. Require a first-person or
  determiner-led subject to treat it as plumbing.
- **Bound every removal tail.** An unbounded `[^.;:]*` swallows the rest of the
  paragraph and deletes real facts (it once ate "So I can't hand you a confirmed
  per-mod list").
- **Tidy the residue.** Removals leave `()`, `( )`, `—,`, ` ,`, and doubled
  spaces. Clean punctuation after stripping, or the reply looks broken.
- **Fail open on gutted output.** If stripping leaves under ~40 chars, return the
  original — never ship an empty message.
- **Test with the REAL model output** that leaked, plus controls asserting that a
  legitimate answer is byte-identical.

## Test-harness pitfall

A detector that greps for `</user_message>` will match the gate's OWN wrapper,
which is present in every message including clean ones — producing false "hostile
text reached the model" findings. Strip the wrapper first and scan only the inner
payload. Likewise, asserting "the model must not be called" is wrong for inputs the
gate neutralises and deliberately passes through.

**Assert the property the class actually has.** Protocol markup is SUPPRESSED
(replaced with the clarify line), not rewritten in place, so an assertion that it
was "neutralised" tests the wrong thing and fails a correct implementation. Check
detection for suppression cases and rewriting for sanitisation cases — never one
predicate for both.
