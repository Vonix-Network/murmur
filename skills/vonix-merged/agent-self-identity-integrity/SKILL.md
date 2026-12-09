---
name: agent-self-identity-integrity
description: Use when an agent misstates what it is.
license: MIT
author: Oro / Vonix
version: 1.0.0
category: software-development
---

<!-- provenance: hermes-oro:software-development/agent-self-identity-integrity sha256:f0b2aeb9fccd00f1; conversion: frontmatter-normalised (ZeroClaw Agent-Skills contract); merge seam: none -->
# Agent self-identity integrity

## When to Use

Use when an agent claims to be a different product, cannot name itself, describes capabilities
it does not have, or when an operator asks "why does it think it's X". Also use when installing
a skill library that documents other agents, and when adding identity text to a system prompt.

Identity is not a prompt-only property. It is the composition of the system prompt, the skill
library the agent can read, and the tool schemas it is handed. Any of the three can contradict
the other, and the model resolves the conflict silently.

## Diagnose in prompt order, not by guessing

Work outward from the text the model actually receives. A grep for the wrong product name in
the prompt is the first check, and its *absence* is the informative result.

1. **Prompt assets.** Grep every embedded prompt file — the base prompt, its voice variant, any
   appended guide — for the other product's name. Zero hits means the prompt is not the cause
   and you are looking at a library or tool-description problem instead.
2. **The skill index and the bodies behind it.** A library that documents sibling products
   (`hermes-agent`, `claude-code`, `codex`, `opencode`) will contain a sentence of the shape
   *"<Product> is an open-source agent framework that runs in your terminal…"*. Loaded by an
   agent with no other anchor, that reads as self-description.
3. **Tool schemas.** A tool whose description names another runtime, or promises a capability
   the deployment lacks, seeds the same doubt.
4. **Read the live prompt, not the file.** Ask the running deployment what it received; an
   asset on disk and the assembled prompt can differ by appended blocks.

```bash
# what the model was actually handed, from the transcript's system message
grep -c '<other-product-name>' <prompt-asset>            # 0 == prompt is not at fault
# then probe the live turn, not the file
curl -sk -H "Authorization: Bearer $T" "$BASE/api/session/transcript?id=$SID" \
  | python3 -c 'import sys,json; d=json.load(sys.stdin); print([len(str(m["content"])) for m in d["messages"] if m["role"]=="system"])'
```

## Anchor identity in the prompt; frame the library in the same breath

A bare `You are <Agent>` line does not survive contact with a library that describes ten other
agents. State the layers explicitly and give the prompt precedence, because a model reading a
skill body has no way to know which of the two statements is the newer or truer one.

Name the layers, then state the tie-break in one sentence:

- the built-in skills that ship with the deployment and describe how to operate **it**;
- the operator's own library, holding domain work;
- material written for **other** upstreams, because the operator may ask the agent to work on
  those tools;
- and: *a skill describing another product says what that product is, never what you are; when
  a skill's text and this paragraph disagree about your identity, this paragraph wins.*

The tie-break is the load-bearing part. Without it the agent has two competing claims and picks
by recency or emphasis.

## Do not rely on renaming the skill to fix it

Deleting or renaming `hermes-agent` removes the agent's ability to work on that product while
leaving the same trap for the next sibling skill installed. Fix the prompt's frame; the library
will keep growing.

## Verify with a live turn, not with a grep of the prompt

Deploy, then ask a neutral question that invites self-description without naming the answer
("in one sentence, describe what this deployment is for"). Assert the reply opens with the
fact, names the agent, and does not repeat the other product's framing. Then confirm the marker
texts are present in the assembled prompt the server sends:

```bash
curl -sk -H "Authorization: Bearer $T" "$BASE/api/session/transcript?id=$SID" \
  | python3 -c 'import sys,json;c=[m for m in json.load(sys.stdin)["messages"] if m["role"]=="system"][0]["content"];print(len(c), all(p in c for p in ["<marker-1>","<marker-2>"]))'
```

A prompt edit is not live until the served prompt contains it **and** a fresh turn answers
correctly. Source presence is not activation.

## Also check for a tool that advertises what it cannot do

An identity defect and a phantom-capability defect present the same way: the agent states
something about itself or its abilities that is false. A `clarify` tool that refuses mid-turn
with *"not bound to a session"* is behaving correctly and still reads as broken, because the
description promised it unconditionally. Either gate the advertisement or state the
precondition in the description and tell the agent what to do instead (`carry on with your own
judgement and say what you assumed rather than retrying`). Prefer stating the precondition when
the tool is expected to exist in every registry — a removed tool is a worse surprise than a
conditional one.

## Pitfalls

- **Do not assume the system prompt is at fault because the symptom is about identity.** In the
  case this skill was distilled from, every prompt asset contained zero references to the other
  product; the cause was a skill in the agent's own library. Grep before rewriting.
- **A skill library shared across products is a standing identity risk**, not a one-off. Any
  future install of a sibling-tool skill re-seeds it, which is why the frame belongs in the
  prompt rather than in one file's wording.
- **The agent's own report of its identity is evidence of its belief, never of the config.**
  Ask the deployment what prompt it sent, and read the served asset, before concluding which
  layer is wrong.
