<!-- part of the murmur merged skill 'knowledge-base' (cluster OC12); extracted verbatim from the merged body for on-demand loading -->

## Rule 5c: a gap must be declined, never filled — and research is a source, not a violation

"Never invent" in the persona is necessary and insufficient. A model with strong training
priors for a value (a default port, a typical RAM allocation) will produce a confident
figure even when the prompt forbids it, because no code looked at the number.

**Enforce it in code as well as the prompt.** A post-answer guard that:

- extracts asserted figures with their spec noun (`RAM`, `memory`, `CPU`, `disk`, `slots`,
  `uptime`, `port`, `TPS`) and compares them against the evidence string the model was
  shown plus the player's own question;
- treats any occurrence in the evidence as grounded — including **inside an address string**
  (`host:25589`) and inside a version, so a substring check beats token comparison;
- acts only on the narrow class where invention is both likely and damaging, because
  **precision beats recall**: versions (`1.20.1`), counts derived from returned rows, dates,
  ordinals and single digits must all pass. A guard that rewrites correct answers gets
  reverted the first time it refuses one;
- declines **without restating the value it rejected** — echoing the invented number puts
  the guess back in front of the reader.

Two wiring traps, both measured: a guard defined and unit-tested with **zero call sites** is
not shipped (`grep -rn '<fn>' --include=*.rs`, then require a caller outside the test
module), and `cargo build` is not the gate — `clippy -D warnings` rejects lints a plain
build accepts, and CI runs clippy.

**Do not let "never guess" become "never look".** The rule forbids fabricating; it does not
restrict sources. Web research is a first-class evidence path: when a fact is absent from
live data and the corpus, research it and answer from what is found, with sources. The
decline is for when research also comes up empty, or when the fact is internal and not the
bot's to publish. Say this explicitly in the rules document, or the guard reads to the model
as a reason to stop searching.

### Label researched answers, and keep the answer body clean

A player must be able to tell **confirmed data** from **something found on the internet**.

- Prefix a researched answer with a plain, unmistakable label (e.g. *Researched — not from
the pack's own data*). Research that produced **no citable source** gets an *unverified*
label instead, because calling an unsourced claim "researched" has the same trust problem
as guessing.
- **Sources travel beside the reply, not inside it.** Carry them as their own field on the
  result (`sources: [{title, url}]`) and let the transport render them — an embed card under
  the answer, one card not one per link. Never make the model weave URLs into prose: the
  answer should read as a sentence, not a bibliography, and a failed embed must never cost
  the answer (post it after, treat its failure as a warning).
- Extract sources from the **tool output the turn actually used** (walk the JSON for
  `{title, url}`), drop anything that is not `http(s)`, dedupe by URL, and cap the list.
- Detect a research turn by **tool name** (`web_search` / `web_extract`), not by output
  shape — and on the transport, define the source type locally rather than importing the
  agent's, so the seam crate stays dependency-free.
