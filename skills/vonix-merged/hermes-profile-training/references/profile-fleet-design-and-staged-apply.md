# Hermes profile-fleet design and staged apply

Load when designing a multi-profile Hermes fleet (an owner-facing orchestrator plus specialist
bots) or planning a staged apply of a large skill corpus onto a live Hermes home.

## Decide the roles before the bots

Separate **generation** from **acceptance** first; the bot identities follow from the roles, not
the other way around. A workable split:

| Role class | Produces candidates | Accepts work | Needs its own bot |
|---|---|---|---|
| Orchestrator | no — routes and reports only | no | yes (owner-facing) |
| Domain specialists (web, game, infra, ...) | yes | no | yes, one each |
| Release/coordination | assembles and checks only | no — never approves its own artifacts | usually no |
| Independent verifier | no | **yes** | **no — out-of-band by design** |

An orchestrator that may also produce or accept collapses the separation the fleet exists to
create. Say so in its SOUL and deny it explicitly: no fleet-config edits, no acceptance of its
own delegation, no effect authority.

## The acceptance lane must be outside the fleet

Do not satisfy independent verification with a profile inside the same fleet, even on a different
model and provider. It shares organizational control, configuration, skill supply, bot
environment, and evidence channel with the producers, and the producer path can modify it.
Structure the lane as a separate read-only CLI execution against a frozen candidate:

- no profile bot, no guild membership, no reachability from the workers it judges;
- immutable pinned input, digest re-verified by the verifier itself;
- read-only execution, `files_edited_by_verifier: NONE` in the output;
- criteria declared before the result is seen and not rewritten afterwards.

A planner profile is fine — planning is generation. Only the accepting role needs
displacement. If the owner asks for one role covering both, build the planner and keep acceptance
out-of-band, and say plainly why.

## Two-part entry-point check

The reality gap in a high-level role split is at entry points: each profile's stated scenario
should have exactly one nameable owner, and cross-domain work needs a precedence rule rather than
an unspecified boundary. Put this in every specialist SOUL:

The profile that OWNS the effect owns the task. Produce your part as a candidate and hand the
effect to the owning profile; do not perform another profile's effect because it is convenient.
If ownership is unclear, stop and escalate rather than deciding unilaterally.

Write the role→skill map against the real corpus and resolve every name to an existing artifact
before proposing it. A name invented during planning resolves to nothing, so verify each path and
report unresolved names as defects rather than shipping them. Skills in the corpus that belong to
no role should be recorded as a delegatable-on-demand inventory — not loaded by the orchestrator,
not deleted — so the corpus stays accounted for without inflating the orchestrator's capability.

## Staged apply: the safe shape

**Prefer an additive registration over a copy.** Where the runtime supports external read-only
skill directories that local skills override on collision, register the candidate as an external
directory. That makes the risky parts of the apply non-events and turns rollback into removing one
config block. Check the live config for this mechanism before planning a copy-based apply, and
note that the staged tree must be reachable from the runtime's own filesystem, not only from a
sibling VM.

**Drive the target runtime from the host, do not reimplement it.** A host CLI wrapper for the
target environment can read back state (`profile list`, discovery) and perform create/apply, which
is better evidence than inferring from files. Prefer it over hand-editing state files.

**Quantify collisions before touching anything.** Compute per-artifact hashes on both sides and
split exact-path collisions into byte-identical and divergent. Divergent ones are an owner
decision; default to preserve-live, and never infer age from size or mtime — a bulk copy stamps
one mtime across every destination file, and a same-named artifact may be a different generation
where the larger file is the older one. Decide from version metadata, line/file counts, and diff
direction, and compare support directories too, because a losing entry file can still carry
winning additive files.

**The apply sequence:**

0. Stop the running gateway — it holds config in memory and writes during shutdown.
1. Back up exactly the live files the apply mutates, plus inventory sidecars (artifact hashes,
   profile list) for the read-back. Exclude credential stores deliberately, and state that the
   apply never touches them. Prove the handle with a restore drill to a scratch path first.
2. Stage the candidate; verify the staged subtree digest against the manifest's own subtree value
   read at run time — never against the whole-payload digest, which is a different artifact.
3. Add the registration entry — an additive edit only, with the pre-edit copy preserved.
4. Start the gateway and read back: discovery shows the expanded set, live-only artifacts still
   resolve, and divergent collisions resolve to the **live** version.
5. Create the profiles. If cloning from a base, forbid the flag that copies messaging channels —
   it would copy a bot token into a role that must have none. Assert the no-bot roles carry no
   token and that no token appears in two profiles, and **fail the apply** if the assertion breaks.
6. Bind one bot per specialist. Verify each responds in its own channel and no two share a token.

**Use the runtime's own removal commands; do not hand-roll teardown.** Hermes ships
`hermes profile delete <name> [-y]`, which deletes the profile **and performs a session/routing
identity purge automatically**, plus `hermes profile purge-identity <name>` to re-run that purge
idempotently if it did not complete, and `hermes profile alias <name> --remove` for the wrapper.
Run `hermes profile --help` and each subcommand's `--help` before writing any rollback step. A
named delete loop is provably complete because the tool owns the artifact; a hand-written scan for
wrapper files, a resolver lookup, or routing keys is a re-implementation of a built-in feature and
is where the defects appear.

**Rollback must reverse every mutation, not just the file edit.** Restore the config; for each
created profile run the native delete; remove the staged registration. Then — after every revert
has finished, mutating nothing further — verify: the config hash equals its pre-apply value, the
profile list equals the recorded pre-apply list, and the discovered artifact set equals its
pre-apply value. Retain the pre-apply backup. Because an additive apply never deletes live
artifacts, rollback cannot lose the live-only ones. Order it revert-first, verify-last: a
procedure that compares a restored file's hash and *then* edits that same file has broken the
equality it just asserted.

**Guard the delete loop by name, and treat pre-apply absence as a precondition — not as a
deletion authority.** Verifying up front that none of the target names exists in the live state is
what makes a named delete loop safe; a target that already exists before the apply is a STOP. That
check is a precondition. It is *not* a reason to build a register that authorizes deletion, and do
not make any bookkeeping artifact the sole authority for what may be removed — a record the apply
writes about itself inherits the failure modes of the process it is guarding. The register does not
scale into correctness: once it is the authority, a register write failure strands an artifact that
rollback is then forbidden to delete, and the fix for *that* is a second proof, which can then
contradict the first. If you find yourself adding a third layer of bookkeeping to prove what a
named `delete` already proves, the design has gone wrong; delete the bookkeeping, not the feature.

## Pitfalls

- Do not put the accepting role inside the fleet it judges; if the owner asks for it, build the
  planner half and keep acceptance out-of-band, labelled non-independent if it ever runs in-fleet.
- Do not grade a collision by file size or mtime; a restore stamp makes mtimes meaningless and a
  same-named artifact may be a different generation.
- Do not compare one artifact's digest against another's, and do not embed in a document a digest
  that covers that document.
- Do not hand-roll teardown the runtime already implements: read `hermes profile --help` before
  writing rollback steps, and let native `delete` / `purge-identity` / `alias --remove` own removal
  rather than scanning for wrapper files or resolving paths yourself.
- Do not let a bookkeeping artifact become the deletion authority, and do not stack proofs when one
  contradicts another — keep exactly one stated authority, and delete superseded rule text instead
  of softening it.
- Do not leave created profiles, directories, or registrations out of the rollback.
- Do not prescribe a clone command in one step while forbidding the outcome it can produce, and do
  not rely on a flag's default to preserve an invariant — assert it and fail the apply.
- Do not hand a shared skill inventory to the orchestrator as loadable capability; that recreates
  the broad role the split was meant to remove.
- Do not let a metadata file keep a predecessor candidate id; synchronize provenance before asking
  for approval.
