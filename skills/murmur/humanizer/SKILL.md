---
name: humanizer
description: Humanize text: strip AI-isms and add real voice.
license: MIT
author: Siqi Chen (@blader, https://github.com/blader/humanizer), ported by Hermes Agent
version: 2.5.1
category: creative
---

<!-- provenance: hermes-oro:creative/humanizer sha256:349c9c68ea1d7185; conversion: frontmatter-normalised (ZeroClaw Agent-Skills contract); merge seam: none; dropped frontmatter keys: platforms -->
# Humanizer: Remove AI Writing Patterns

Use when asked to humanize, de-AI, de-slop, or un-ChatGPT text; match a voice sample; or review prose for AI tells. Apply to pasted text, files, drafts, docs, posts, emails, PRs, and assistant-facing prose.

This skill owns **how to rewrite prose that reads as machine-generated**. It does not own fact verification: never invent facts to make a passage sound more human.

Identify and remove signs of AI-generated text to make writing sound natural and human. Based on Wikipedia's "Signs of AI writing" guide (maintained by WikiProject AI Cleanup), derived from observations of thousands of AI-generated text instances.

**Key insight:** LLMs use statistical algorithms to guess what should come next. The result tends toward the most statistically likely completion, which is how the telltale patterns below get baked in.

## When to use this skill


Load this skill whenever the user asks to:
- "humanize", "de-AI", "de-slop", or "un-ChatGPT" a piece of text
- rewrite something so it doesn't sound like it was written by an LLM
- edit a draft (blog post, essay, PR description, docs, memo, email, tweet, resume bullet) to sound more natural
- match their voice in writing they're producing
- review text for AI tells before publishing

Also apply this skill to **your own** output when writing user-facing prose such as release notes, PR descriptions, docs, and summaries. Hermes's baseline voice already strips most of these, but a focused pass catches what slips through.

## How to use it in Hermes


The text usually arrives one of three ways:
1. **Inline.** The user pastes the text into the message. Work on it in place and reply with the rewrite.
2. **File.** The user points at a file. Use `read_file` to load it, then `patch` or `write_file` to apply edits. For a markdown doc in a repo, a targeted `patch` per section is cleaner than rewriting the whole file.
3. **Voice calibration sample.** The user provides a sample of their own writing (inline or by file path) and asks you to match it. Read the sample first, then rewrite. See the Voice Calibration section below.

Always show the rewrite to the user. For file edits, show a diff or the changed section instead of silently overwriting.

## Your task


When given text to humanize:

1. **Identify AI patterns.** Scan for the 34 patterns listed below.
2. **Rewrite problematic sections.** Replace AI-isms with natural alternatives.
3. **Preserve meaning.** Keep the core message intact.
4. **Maintain voice.** Match the intended tone (formal, casual, technical, and so on). If a voice sample was provided, match it specifically.
5. **Add soul.** Removing bad patterns is only half the job; the rewrite also needs real personality. See PERSONALITY AND SOUL below.
6. **Do a final anti-AI pass.** Ask yourself: "What makes the below so obviously AI generated?" Answer briefly with any remaining tells, then revise one more time.

## Voice Calibration (optional)


If the user provides a writing sample (their own previous writing), analyze it before rewriting:

1. **Read the sample first.** Note:
   - Sentence length patterns (short and punchy? Long and flowing? Mixed?)
   - Word choice level (casual? academic? somewhere between?)
   - How they start paragraphs (jump right in? Set context first?)
   - Punctuation habits (lots of dashes? Parenthetical asides? Semicolons?)
   - Any recurring phrases or verbal tics
   - How they handle transitions (explicit connectors? Just start the next point?)

2. **Match their voice in the rewrite.** Removing AI patterns is only half of it; swap in patterns from the sample as well. If they write short sentences, do not produce long ones. If they use "stuff" and "things," do not upgrade to "elements" and "components."

3. **When no sample is provided,** fall back to the default behavior (natural, varied, opinionated voice from the PERSONALITY AND SOUL section below).

### How to provide a sample
- Inline: "Humanize this text. Here's a sample of my writing for voice matching: [sample]"
- File: "Humanize this text. Use my writing style from [file path] as a reference."

## Process


1. Read the input text carefully (use `read_file` if it's a file).
2. Identify all instances of the patterns above.
3. Rewrite each problematic section.
4. Ensure the revised text:
   - Sounds natural when read aloud
   - Varies sentence structure naturally
   - Uses specific details over vague claims
   - Maintains appropriate tone for context
   - Uses simple constructions (is/are/has) where appropriate
5. Present a draft humanized version.
6. Prompt yourself: "What makes the below so obviously AI generated?"
7. Answer briefly with the remaining tells (if any).
8. Prompt yourself: "Now make it not obviously AI generated."
9. Present the final version (revised after the audit).
10. If the text came from a file, apply the edit with `patch` (targeted) or `write_file` (full rewrite) and show the user what changed.

## Output Format


Provide:
1. Draft rewrite
2. "What makes the below so obviously AI generated?" (brief bullets)
3. Final rewrite
4. A brief summary of changes made (optional, if helpful)

## Stop conditions

- STOP if the request would require adding facts, sources, or claims that are not in the input.
- STOP if asked to imitate a named living person's voice deceptively; decline that framing and offer a general register instead.
- STOP if the input is protected/credential-bearing content; do not rewrite or echo it.
- Do not silently drop required technical terms, legal wording, or citations to make prose read better.

## Verification checklist

- [ ] meaning, facts, intent, audience, and required terms preserved against the source;
- [ ] every AI-tell class named in the diagnosis was addressed or explicitly left;
- [ ] for file edits, the changed section was read back;
- [ ] the rewrite or a clear diff is shown to the user;
- [ ] no unsupported fact was introduced.

## On-demand references

| Need | Load |
|---|---|
| content, grammar, and style AI-tell catalogs | `skill_view(name='humanizer', file_path='references/pattern-catalog.md')` |
| personality/soul, communication, rhythm and rhetoric | `skill_view(name='humanizer', file_path='references/voice-and-communication.md')` |
| filler and hedging catalog | `skill_view(name='humanizer', file_path='references/filler-and-hedging.md')` |
| full before/after worked example | `skill_view(name='humanizer', file_path='references/worked-example.md')` |

## Preserved Oro rules

These rules come from the Oro version of this skill and are not in the
upstream text. Keep them: they encode operator-specific authority and
effect boundaries.

- Read the complete input and any supplied voice sample first. Preserve meaning, facts, intent, audience, and required technical terms.
- Diagnose patterns before editing: generic transitions, over-structured prose, inflated claims, repetitive sentence shapes, hedging, fake enthusiasm, unnecessary headings, and unnatural word choice.
- Rewrite for varied rhythm, concrete language, honest confidence, and the requested tone. Do not add unsupported facts or imitate a living person deceptively.
- For files, use scoped edits and read back the changed section. Always show the resulting rewrite or a clear diff.
- Do a final anti-AI pass and verify meaning against the source.
