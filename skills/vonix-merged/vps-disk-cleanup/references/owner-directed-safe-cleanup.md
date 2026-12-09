# Owner-directed safe cleanup pass

Use this reference when the owner says “cleanup all that's safe now” after a storage triage pass.

## Verify the keeper premise before deleting its siblings

When the owner authorizes deletion on the grounds that one tree *contains all the latest work* (“<tree> has our latest code, right? if so the rest can go”), treat that as a **claim to verify**, not a settled fact. The whole allowlist rests on it, so a false premise puts every sibling at risk. Confirm all of:

1. The named keeper exists, is clean (`status --porcelain`), and its HEAD is the newest commit in the lineage — not merely a dated directory name.
2. Compare against **every other Git tree in scope**, not just the obvious ones. A second repository in the same directory can carry a *separate, newer* branch line with uncommitted work. Group by repository identity, then compare branch tips.
3. Every branch the siblings hold uniquely is either present on the remote or present in the keeper. Enumerate local-only branches across **all** trees in scope.
4. Commits are not the only payload: sweep all in-scope trees for dirty and untracked files. A candidate tree with dozens of uncommitted files is the normal case, not an anomaly, and a clean keeper does not make a dirty sibling redundant.

If any part of the premise fails, stop and report the specific gap with the evidence. Do not delete a subset and call the rest “the remainder” — the allowlist was derived from the premise, so it must be re-derived.

When the tree is a **superset check**, verify ancestry rather than assuming divergence: `git -C <keeper> merge-base --is-ancestor <commit> HEAD` distinguishes a folded-in line from a genuinely separate one, and changes whether the sibling is redundant or load-bearing.

Preserve work before deleting regardless of the premise's verdict, using the remote as the durable target:

- push every local-only branch in scope (external write — confirm authorization first);
- commit uncommitted work on its own branch with an honest `checkpoint:`-style message describing what the change is, or archive it as a patch plus untracked archive to the retained storage target;
- verify each push by fresh `ls-remote` SHA comparison, not by the push command's exit status.

Separate genuine in-flight work from scratch. Untracked diff dumps, ad-hoc `.patch` files, and a one-file reproduction test in a tree parked on an old tag are diagnostic scratch — archive the text artifacts to the retained target and let the tree go. A tree is **not** scratch merely because it is parked at a tag: read what its untracked files actually are before deciding.

## Split effects by risk

- **R2 local regenerable cleanup:** pin exact absolute paths for build/generated output (`target/`, inactive `node_modules/`, inactive `.next/`). Recheck existence, non-symlink type, process cwd/open FDs, running systemd `WorkingDirectory`/`ExecStart`, nginx references, tracked-file status, and relevant build-process quiescence immediately before deletion. Delete only the exact allowlist; verify every path is absent and record actual `df` before/after.
- **R3 MNT archive transfer:** retain valuable workspaces, staging, transformation data, and evidence in a separate copy→destination-readback candidate. An unavailable or namespace-limited verifier blocks this class only; it must not prevent a separately safe R2 cleanup pass.

A host-side parent preflight may establish live service/process facts for R2 local deletion, but is not an independent verifier for an R3 external transfer. If Codex read-only cannot see the host namespace, record the check as unavailable/escalated and fail closed for the archive effect. Never use a timed-out or incomplete verifier as acceptance.

## Hermes profile, service, and storage retirement

Use this branch when cleanup accompanies disabling or deleting a named Hermes profile/service. Keep three effect lanes separate: **control-plane routing/profile state**, **local systemd/profile storage**, and **remote panel-managed storage**. A request to clean storage related to a profile does not authorize deleting remote Pterodactyl servers, worlds, backups, databases, or Minecraft source trees unless those exact targets are separately named.

1. Resolve the exact profile root, service/helper units, enabled state, `WorkingDirectory`/`ExecStart`, process cwd/cmdline, open FDs, route references, and byte inventory. Include helper units and profile-local logs; do not infer the deletion set from the profile name alone.
2. Freeze a literal candidate allowlist for route keys, units, and local paths. Preserve the default Hermes gateway, every other profile, shared registry/roster/acceptance evidence, project histories, remote Minecraft data, and rollback evidence unless the exact path is in scope.
3. Validate structural control-plane edits with a real YAML/JSON/Markdown-aware check before review. Assert preserved top-level keys and unrelated routes, and assert that only the named profile’s route entries change; regex deletion can remove a structural key and produce a false candidate.
4. Obtain one independent read-only verifier for the material retirement candidate. A fixed-marker route probe proves launcher reachability only; a timeout, incomplete transcript, or missing structured verdict is `BLOCKED`, not acceptance.
5. Treat active logs and runtime-generated metadata as mutable evidence. Either exclude them from the immutable candidate identity or stop/freeze their producer under separately authorized maintenance. If the referenced live profile root changes during review, issue a successor pin and fresh gates; never repair the pin in place.
6. Execute service/profile effects from a separate supervisor context, not from the active gateway being retired. Read back exact unit enablement/state, process absence, route absence, profile-path absence, preserved-profile identity, and separate `df -P -B1 /` versus `/tmp` deltas.
7. Report local effects and remote storage scope separately. If remote identity, server UUID, or retention authority is not explicit, leave remote storage untouched and report it as a separate owner decision.

For this owner, do not use Hermes-native delegation for cleanup review or project work. If independent review is needed, use the actual Codex CLI route, including when the selected model is Luna; transport/model choice never lowers the evidence gate.

After cleanup, recheck protected paths. If an unrelated protected path is missing or relocated, report the discrepancy without attributing it to the cleanup allowlist unless the effect ledger proves that relationship.
