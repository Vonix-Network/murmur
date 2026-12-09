# SKILLS-CONFLICTS — unresolved merge conflicts for operator decision

Produced by the SKILLS-MERGE BRIEF v0.1 Phase 4. Every section below is the
verbatim conflict block the DeepSeek merge worker preserved and flagged. No
conflict was silently reconciled; the operator decides per block.

## OC2 — zeroclaw-simplify-review

Source: `skills/murmur/zeroclaw-simplify-review/SKILL.md` (candidate OC2)

## Source conflict (unresolved)

The two sources disagree on whether this skill mutates the tree by default. Both passages are kept verbatim:

- zeroclaw-registry:skills/zeroclaw-simplify-review/SKILL.md:
  > The default mode is read-only. Do not edit files, post comments, add labels, submit reviews, or otherwise mutate project state unless the user explicitly asks for that action and confirms the specific scope.

- hermes-default:software-development/simplify-code/SKILL.md:
  > 4. **Apply in risk-tier order:**
  >    - **SAFE first** (auto-apply): unused imports, commented-out code,
  >      pass-through wrappers, redundant type assertions. Run tests after.

Unresolved: whether the merged skill stops at findings (ZeroClaw default) or applies SAFE/CAREFUL fixes (Simplify Code flow). Flagged for the maintainer to decide; the seam text above does not pick a side.

## OC3 — auto-coder

Source: `skills/murmur/auto-coder/SKILL.md` (candidate OC3)

## Source conflict (unresolved)

- `auto-coder` Safety Rules say "**Never** commit or push code unless the user asks you to", while `autonomous-coding-workflows` says to "commit the verified change, push when the owner has authorized repository updates" after each bounded candidate. Both passages are kept verbatim above; the governing rule is that commit/push requires explicit user authorization — the workflows wording assumes the owner has already granted it.
- `auto-coder` says "Edit existing files rather than creating new ones whenever possible", while `autonomous-coding-workflows` procedure step 2 prescribes creating a detached clean worktree and isolated target directories for builds. These apply to different objects (source edits vs. build/release trees) and both are retained; a resolution deciding which wins for a given task is left to the operator.

## OC4 — git-assistant

Source: `skills/murmur/git-assistant/SKILL.md` (candidate OC4)

## Conflict Resolution

When merge conflicts occur:

1. **List all conflicted files** with their conflict type (content, rename, delete).
2. **For each file, show the conflict** — display the `<<<<<<<`, `=======`, `>>>>>>>` markers with enough surrounding context to understand both sides.
3. **Analyze the intent** of each side:
   - What was the original code before both changes?
   - What did each branch try to accomplish?
   - Are the changes independent (can be combined) or contradictory (must choose one)?
4. **Suggest a resolution** with explanation. For independent changes, propose a merged version. For contradictory changes, explain the trade-offs and ask the user which direction to take.
5. **Apply the fix** only after user approval.
6. **Verify** — after resolving, run `git diff --check` to ensure no conflict markers remain.

## OC5 — web-researcher

Source: `skills/murmur/web-researcher/SKILL.md` (candidate OC5)

## Source conflict (unresolved)

Two sources disagree on whether every retrieved source must be cited. Both passages are kept verbatim; the intake does not pick a winner.

From zeroclaw-registry:skills/web-researcher/SKILL.md (Critical Rules):

> - **Cite everything.** Provide URLs for every source used. Never fabricate or assume a URL — only cite pages you fetched and verified.

From hermes-oro:research/grounded-citations/SKILL.md (When to Use):

> Skip inline citations when the retrieval is incidental to another task — a
> quick syntax/version lookup mid-coding, casual conversation, creative writing.
> Mention a URL only if the user would plausibly want the link.

Flag: applies to incidental lookups only; for deliverables the two agree.

## OC9 — email-responder

Source: `skills/murmur/email-responder/SKILL.md` (candidate OC9)

## Source conflict (unresolved)

Two sources contradict on whether the agent may send email. Both passages are kept verbatim and flagged; the operator must decide.

**Source `zeroclaw-registry:skills/email-responder`, "## Rules":**

> - **Never send emails.** You draft replies. The user reviews and sends.

**Source `zeroclaw-registry:skills/inboxapi`, "### InboxAPI — Workflow", step 5:**

> 5. Before any outbound send, reply, or forward:
>    - confirm the recipient set, subject intent, and body content
>    - summarize what will be sent in one short preview
>    - only send after explicit user approval

**Source `hermes-oro:email/email-inbox-triage/SKILL.md`, "#### 6. Apply and verify":**

> Send, label, archive, or create follow-ups only within approval.

FLAG: `email-responder` forbids sending outright; `inboxapi` and `email-inbox-triage` permit sending after explicit per-send user approval. Resolution deferred to the operator.

## OC12 — knowledge-base

Source: `skills/murmur/knowledge-base/SKILL.md` (candidate OC12)

## Source conflict (unresolved)

The sources disagree on the retrieval strategy and this skill keeps both positions rather than
silently reconciling them:

- **RAG section (zeroclaw-registry):** retrieval is semantic — embeddings in a vector index, chunks embedded and stored, top 5-10 chunks retrieved by cosine similarity, and "chunks with low similarity scores" are discarded.
- **LLM Wiki section (hermes-default) and Retrieval section (hermes-oro):** the markdown wiki exists *because* "traditional RAG (which rediscovers knowledge from scratch per query)" is inferior for compounding knowledge, and the index engineering is keyword/BM25 inverted postings with document-frequency IDF — no embeddings, no cosine similarity.

A deployment must pick one or run both as separate stores (which the support-corpus section in
fact describes: a markdown wiki plus a database tool lane). This is not a documentation
inconsistency; choosing wrongly determines what content is findable.

---

Decision needed from Pargon per block: pick one side, allow both (conditional), or define precedence. The merged skill ships with both passages and this flag until resolved.

## OC13 — multi-agent-router (no unresolved conflict)

OC13 has **no** conflict block: its sources agreed on the merged behavior, so
the merge produced nothing to arbitrate. An earlier Discord embed claimed an
OC13 conflict was "preserved in-skill" — that was an error and has been
withdrawn. Confirmed blocks for operator decision: the six above.
