---
name: hermes-profile-training
description: Use when preparing a Hermes project profile for delegation.
license: MIT
author: Hermes curator
version: 1.0.0
category: hermes
---

<!-- provenance: hermes-oro:hermes/hermes-profile-training sha256:f656b7142508778e; conversion: frontmatter-normalised (ZeroClaw Agent-Skills contract); merge seam: none -->
# Hermes project-profile training

## Use this skill when

- a project has a Hermes profile but future sessions still confuse projects, branches, releases, or agent roles;
- the owner asks to train, prepare, seed, or improve a project manager profile;
- a profile has skills and documents but the product has not completed an end-to-end runtime use;
- a new profile must inherit project context without bloating the default profile;
- the owner asks to build and deploy a fresh role profile (researcher, specialist, worker) pinned to a model route — load `references/fresh-role-profile-build.md` for the create → config-surgery → seed → default-route-probe sequence.

## Do not use it when

- the task is only a one-file Hermes CLI operation;
- the project is already accepted for the requested live capability and only routine work remains;
- the request is to fine-tune model weights. Hermes profile training is prompt, skill, memory, retrieval, continuity, and evidence preparation—not model-weight training.

## Core contract

A project profile is **not trained** merely because it has a name, a SOUL file, a skill count, or copied documentation. A usable profile needs:

1. a narrow manager identity and authority boundary;
2. source-grounded retrieval pointers;
3. parity between project runtime skills and profile skills;
4. durable initiative continuity records;
5. fact labels separating documented, offline-executed, live-verified, historical, and unknown claims;
6. candidate-pinned review before material profile changes;
7. a staged evaluation plan that does not mistake fixtures for production use.

Workers, reviewers, documentation, screenshots, service state, and model confidence never self-authorize acceptance or effects.

## Fleet topology: an in-fleet reviewer is not an independent verifier

When designing a profile fleet, decide generation roles and acceptance roles separately. A profile that **plans** and a profile that **accepts** are not interchangeable, and only the planner may live inside the fleet.

- **Independence must be structural, not asserted.** Pinning a strong reviewer model to a profile inside the same owner-controlled fleet does not create independence: that profile shares the fleet's organizational control, configuration, skill supply, bot environment, and evidence channel, and it can be modified by the producer path. A different **model** is not a different **actor**. Keep the acceptance lane out-of-band — a separate read-only CLI execution against an immutable candidate — and give it no profile bot, no guild membership, and no reachability from the workers whose output it judges.
- **A reviewer reachable from the workers' channel is influenceable.** Anyone in that guild can prompt it, present evidence selectively, apply social pressure, or extract the review criteria. Treat "the reviewer is a bot in the same server" as a defect in the design, not a convenience.
- **A planner profile is allowed; a reviewer profile is not.** Planning is generation and needs no independence. Say explicitly which of the two you are building, because the request often names both in one breath.
- **Return a fleet's topology as distinct roles, and expect the set to be larger than the request.** A workable shape separates: an orchestrator that routes and reports but produces nothing and accepts nothing; generation specialists bounded by domain; a release/coordination role that assembles and checks but never publishes or approves its own artifacts; and the out-of-band acceptance lane. Only the roles that must be spoken to in a chat need their own Discord application — a coordinator and the verifier do not, so budget scarce bot identities accordingly rather than one per profile.
- **Never reuse one bot token across two profiles**; they collide. Verify uniqueness and verify that the no-guild roles really carry no token after any cloned-profile creation.
- **A shared skill inventory is not a capability grant.** When most of a large corpus belongs to no role, declaring the remainder as reachable-from-the-orchestrator reading list re-introduces exactly the broad capability the narrow-orchestrator design exists to prevent. Keep the mapping honest with a reviewable list marked as delegatable-on-demand rather than owned, so the orchestrator can route a skill to a specialist without holding it as its own authority.

## Authority and safety

- Profile identity, safety, routing, acceptance, or effect doctrine is material durable guidance. Before applying it, freeze an immutable candidate, obtain a complete independent read-only advisory review, and obtain explicit owner approval of the exact pin.
- Do not edit the live profile, default profile, model routing, credentials, gateways, Discord routes, services, repositories, or deployment state while the candidate review is running.
- Candidate preparation may occur in a separate work directory. A material candidate change creates a successor pin and requires fresh review.
- Acceptance never authorizes deployment, publication, messaging, billing, credentials, DNS, migration, destructive work, or broad production changes.
- Never copy credential values or protected tenant data into SOUL, MEMORY, skills, manifests, references, prompts, or reports.
- Keep tenant/private knowledge separate from shared/global learning. Shared promotion requires its own privacy and curator gates.

## Workflow

### 1. Audit the profile and manager topology

Identify the profile path, model/provider metadata without exposing values, enabled skills, memory, SOUL, tools, gateways, and adjacent manager/specialist profiles. Resolve whether the profile is a product manager, tenant runtime, infrastructure operator, reviewer, coordinator, or disposable worker.

**Done when:** the profile identity, scope, non-scope, neighboring profiles, and protected files are listed.

### 2. Establish source precedence

Use current source code and executable evidence first; then canonical project instructions and current docs; then runtime templates/contracts; then authorized live evidence; then candidate architecture; and finally session history as a lead only. Record conflicts instead of silently choosing a source.

**Done when:** every planned training fact has a source path and a truth label.

### 3. Build a compact source-grounding map

Do not paste the entire repository or all skills into profile memory. Create a hashed source manifest and task-indexed retrieval lanes. Map each major task class to the smallest sufficient source documents and skills.

**Done when:** a fresh session can retrieve architecture, security, runtime, operations, billing, UI, and specialist detail without preloading unrelated bulk.

### 4. Check skill parity and ownership

Compare the project runtime/template skill set with the destination profile. Record missing, extra, stale, and duplicate skills. Copy or update only after checking provenance and ownership. Do not remove or redirect default skills until destination parity, dependency closure, cold-session activation, and rollback are accepted.

When the owner asks for a specialist's full curated skillset, map the requested disciplines to substantial procedures, practical recipes, examples, and evaluation cases; a few routing summaries and a successful frontmatter check do not establish coverage or usable depth. Inspect the actual upstream skill files at exact revisions, record the license and keep/rewrite/reject decision for each, and distinguish original examples from copied or adapted examples. Preserve license notices when copying is permitted; do not import installers, hooks, scripts, or remote-fetch behavior merely because the source includes them.

When the owner asks Oro to curate personally, perform the source assessment, selection, and writing in the owner-facing session rather than silently outsourcing that work. Research delegated earlier remains untrusted input to reconcile, and a separate required independent advisory review remains distinct from curation.

**Done when:** every required project role/method skill has a destination path, hash, dependency status, and activation result.

### 5. Create continuity records

Use a canonical project continuity root such as:

```text
<coordination-root>/<project>/<initiative>/
  MANIFEST.yaml
  STATUS.md
  HANDOFF.md
  DECISIONS/
  EVIDENCE/
  RUNBOOK.md
```

The manifest records owner/profile, repository, branch, commit, environment, candidate digest, risk, acceptance gates, approval state, and rollback point. Status records the next bounded action and blockers. Handoffs are append-only and include exact scope, changed artifacts, verification, unresolved items, approval, and rollback.

**Done when:** a fresh session can resume from records and verify repository/candidate identity before acting.

### 6. Separate source knowledge from runtime acceptance

Mark claims as `SOURCE_DOCUMENTED`, `OFFLINE_EXECUTED`, `LIVE_VERIFIED`, `HISTORICAL`, or `UNKNOWN`. Architecture docs, fixtures, copied skills, manifests, and service-active results do not prove a real user path. If a product has not completed an end-to-end runtime use, preserve that gap explicitly.

**Done when:** the training manifest lists unproven capabilities and the profile cannot honestly claim them.

### 7. Capture lessons without fossilizing stale state

Save reusable techniques and failure-prevention rules in a class-level skill or reference. Save exact deployment states, branch names, release IDs, ports, and incident outcomes as historical evidence with a reverify-before-use label unless they are confirmed current. Never turn a one-off narrative into a permanent refusal.

**Done when:** the next profile can avoid repeating the mistake while still checking live state.

### 8. Freeze and review the candidate

Pin the exact base files, proposed files, repository identity, source manifest, allowed/denied paths, owner effect authority, reviewer contract, and stop conditions. Hash canonical JSON with the pin digest omitted from the hash. Make the candidate immutable. Use an independent read-only execution against that exact pin; it must not edit, deploy, message, use credentials, or reuse worker conclusions.

**Done when:** candidate hashes read back, the independent review names the exact digest, and unresolved findings are recorded.

### 9. Apply only after exact owner approval

Apply the approved successor to the destination profile with a backup and read-back. Do not silently broaden the scope. Re-run skill discovery, dependency checks, cold-session loading, prompt-size/count checks, ordinary routing, forbidden-capability denial, and continuity reopen tests.

**Prefer an additive apply over an overwrite.** Where the runtime supports external/read-only skill directories whose entries the local tree overrides on name collision, register the candidate as an external directory instead of copying it over the live tree. That single choice converts the risky parts of an apply into non-events: nothing live is overwritten, collisions resolve to the live version by default, live-only skills cannot be lost, and rollback is removing one config block rather than restoring a tree. Check the live config for such a mechanism before planning a copy-based apply.

**State the collision policy explicitly, and default to preserving live.** A candidate tree almost always contains exact-path collisions with the destination, and they split into byte-identical and *divergent* sets. Divergent collisions are an owner decision, not a build artifact — quantify them, list them, and recommend preserve-live so the apply can never silently downgrade newer content. **Never infer which side is newer from byte size or mtime:** a bulk copy or restore stamps every destination file with one mtime, and a same-named artifact can be a different generation entirely, so the larger file may be the older one. Decide from the file's own version metadata, its length, and diff direction, and count support directories too — a losing entry file can still carry winning additive files, which makes a merge the correct answer over a straight pick.

**Enumerate the mutations, then look for the tool's OWN lifecycle commands before writing any rollback logic.** An apply that creates profiles, directories, aliases, or routing must remove them on rollback and read back that the count returned to its recorded pre-apply value; restoring only the edited config is not a rollback. But do not hand-roll that teardown: run `<tool> profile --help` and `--help` on each subcommand first. Hermes provides `hermes profile delete <name> [-y]`, which deletes the profile **and automatically performs a session/routing identity purge**; `hermes profile purge-identity <name>` re-runs that purge idempotently when it did not complete (routing keys, heartbeats, routing/delivery rows); and `hermes profile alias <name> --remove` removes the wrapper script. Name each target explicitly and delete by name — never by pattern, wildcard, or guessed path. Order the procedure revert-first, verify-last.

**Do not build bookkeeping to answer a question the tool already answers.** Records such as a created-artifacts register, a pre-apply absence proof, or a post-apply-start timestamp proof exist only to establish *which artifacts this apply created* — which a named `delete`/`purge` operation establishes on its own. Bespoke bookkeeping that duplicates a built-in feature is where the defects come from, and it compounds: the register becomes the sole authority, then a failed register write strands an artifact rollback is forbidden to delete, then you add a second proof to cover the first. Reach for the native command and keep only the guardrail that the deletion loop may never name anything outside the declared target set.

**Distinguish a precondition check from a deletion authority.** Verifying up front that none of the target names exists in the live state is a useful precondition — it is what makes a named delete loop safe. It is not a substitute for the tool's own removal, and a name that already exists before the apply is a STOP, not something to work around.

See the apply-plan audit rules in `candidate-acceptance-verification`.

**Done when:** the installed profile matches the approved hashes and every changed behavior has fresh evidence.

### 10. Stage real product use separately

Start with read-only orientation and synthetic/offline evaluation. Then, only with separate owner authority, use a disposable tenant for real runtime, identity, tool, isolation, timeout, budget, privacy, and user-path tests. Do not call a product trained or production-ready because offline fixtures pass.

**Done when:** each claimed capability has evidence at its real boundary or remains explicitly unknown.

## Stop conditions and pitfalls

- STOP if the profile role is ambiguous or overlaps another manager.
- STOP if current source, branch, release, runtime, or candidate identity conflicts.
- STOP if a skill is user-owned, bundled, hub-installed, externally owned, or pinned; do not edit it.
- STOP if a profile change is material but has no immutable pin and independent review.
- STOP if the source corpus includes secrets, protected tenant payloads, or raw private logs.
- STOP if a fixture, source file, model response, worker report, or service-active state is being presented as live acceptance.
- Do not hand-roll teardown the tool already implements: check `<tool> profile --help` (and each subcommand's `--help`) before writing rollback steps, so profile deletion, session/routing purge, and alias-wrapper removal are done by named native operations rather than bespoke path scanning or resolver lookups.
- Do not let a bookkeeping artifact become the deletion authority. A register or proof that the apply writes about itself has the same failure modes as the process it is guarding, and a contradiction between two such rules is worse than either alone — keep exactly one stated authority and delete superseded rule text rather than softening it.
- Do not solve context confusion by copying every global skill into every profile.
- Do not carry a shared skill inventory as unowned capability on the orchestrator: reachability recorded is not capability transferred, and a shared list that the orchestrator can load is a broad-capability role in disguise.
- Do not place the acceptance lane inside the fleet it judges, in any form — a profile, a bot, or a profile-pinned model. If it is inside, it is advisory only and must be labelled non-independent in the record.
- Do not bind one Discord bot token to two profiles.
- Do not store volatile release status or long procedures in MEMORY; use continuity records and references.
- Do not create a second unrestricted orchestrator merely because a project manager profile exists.

## Verification checklist

- [ ] profile identity and neighboring topology are explicit;
- [ ] source precedence and truth labels are present;
- [ ] source manifest is hashed and task-indexed;
- [ ] project runtime/template skill parity is measured;
- [ ] user-owned/protected skills were not edited;
- [ ] continuity manifest/status/handoff/reopen protocol exists;
- [ ] candidate is immutable and independently reviewed;
- [ ] exact owner approval exists before live profile mutation;
- [ ] installed hashes, discovery, cold loading, denial paths, and prompt metrics are read back;
- [ ] offline results and live unknowns are reported separately;
- [ ] no credentials or protected payloads were retained.

## Report format

```text
Status: CANDIDATE | APPLIED | BLOCKED | ACCEPTED
Profile: <name/path>
Role: <manager/runtime/reviewer/etc.>
Source corpus: <count + manifest>
Skill parity: <required/present/missing>
Candidate pin: <id + digest>
Review: <independent result>
Offline evidence: <exact results>
Live capabilities: <verified or UNKNOWN>
Changed paths: <paths or none>
Blockers: <exact items>
Owner approval: <exact approval or required next decision>
```

## On-demand references

| Need | Load |
|---|---|
| designing a multi-profile fleet (orchestrator + specialist bots) and staging an additive apply | `skill_view(name='hermes-profile-training', file_path='references/profile-fleet-design-and-staged-apply.md')` |
| building/deploying a fresh role profile on a pinned model route (create → provider config surgery → SOUL/MEMORY seed → default-route probe) | `skill_view(name='hermes-profile-training', file_path='references/fresh-role-profile-build.md')` |
| source-grounded project-profile example and fact labels | `the `source-grounded-profile-training.md` reference (unavailable in this tree; do not attempt to load it)` |
| candidate pin, independent review, and apply gates | `the `candidate-review-and-apply.md` reference (unavailable in this tree; do not attempt to load it)` |
| skill structure and lazy references | `skill_view(name='skill-authoring')` |
| profile/project path routing | `skill_view(name='project-locations')` |
| trust and tenant isolation | `skill_view(name='hermes-trust-gating')` |
| candidate acceptance state machine | `skill_view(name='evidence-gated-agent-orchestration')` |
