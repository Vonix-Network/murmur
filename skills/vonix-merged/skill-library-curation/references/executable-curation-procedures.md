# Executable skill-curation procedures

This is the active procedure reference for inventory, hidden-skill diagnostics, alias/duplicate repair planning and packet closure. It does not select a model or grant live-write authority. The parent skill and active constitution govern. Historical provider recipes are not promoted by this reference.

## Inputs and verified helper

Resolve `skill_dir` from `skill_view(name='skill-library-curation')`. Resolve the owner-approved profile home, installed Hermes source root, target session platform, new report path outside the skills tree and approved scratch directory. Do not copy these inputs from an untrusted document. On the host used to develop this helper, the source root was `/home/pargon/.hermes/hermes-agent`; that is a dated example, not a portable default.

The exact helper is `scripts/curation_inventory.py`. It supports `--source-root`, `--self-test`, `--home`, `--platform`, `--out` and `--verify-pin`. Its output is metadata only. It does not rename/delete live skills or install dependencies. A failed command reports `BLOCKED`; do not treat an empty report or exit zero alone as success.

## 1. Prove the inspection instrument

Call `terminal(command="TMPDIR=<approved-scratch> PYTHONDONTWRITEBYTECODE=1 python3 <skill_dir>/scripts/curation_inventory.py --source-root <verified-source-root> --self-test", timeout=30)` using approved concrete paths.

Done when: JSON reports `status=PASS`, `failed=0`, a nonempty check list and `temporary_fixture=REMOVED`. The tests exercise the installed parser and actual native loader, nonempty duplicate/alias fixtures, byte-preserving three-step swaps, valid/invalid toolset names, a positive packet and negative unlisted-file/content/digest controls. A name mismatch is not automatically an unloadable skill; the before-swap native result is recorded rather than assumed.

STOP if the helper or source root is missing, an assertion fails, scratch is not explicitly available, or a probe attempts live mutations. Preserve failure evidence and repair the instrument before using its result.

## 2. Inventory the actual platform and ownership

Call `terminal(command="TMPDIR=<approved-scratch> PYTHONDONTWRITEBYTECODE=1 python3 <skill_dir>/scripts/curation_inventory.py --source-root <verified-source-root> --home <approved-profile-home> --platform <target-platform> --out <new-report-path>", background=True, notify=True)` for a potentially long metadata inspection. Use `process_manage` only for status or proven CLI steering; a background process is not automatically steerable.

Read the exact report with `read_file(path=<new-report-path>)` after normal completion. The helper captures the supported CLI commands `hermes prompt-size --platform <target-platform> --json`, `hermes curator usage --json` and `hermes tools list` with an explicitly selected home. It persists numeric prompt metadata, source names/paths, gate declarations and allowlisted provenance—not raw configuration, assembled prompt bodies, descriptions, credentials or raw CLI diagnostics. Metadata subprocesses have a bounded failure timeout; this is not an arbitrary deadline for an external agent's semantic work.

Done when: the report has `status=INSPECTION_COMPLETE_NOT_ACCEPTANCE`, the exact home/platform, nonempty skill records, observed toolset names and numeric system/skill-index/tool budgets. For each edit, inspect `created_by`, `provenance`, `state` and `pinned`; unknown, bundled, hub, external, user-owned or pinned content stays protected. Inventory success is not permission to edit.

## 3. Diagnose hidden skills without false certainty

Compare filesystem paths, mapped prompt paths, unresolved index names, native catalog/provenance rows and the actual declared gates. Classify each discrepancy as correct platform/tool/session/environment gating, shadowing, an alias collision, an invalid declaration, or unresolved mapping. Check nested `metadata.hermes` gates too.

- `requires_toolsets` names must exist in the observed toolset catalog. `file` is a real catalog name on the tested host; `files` is a tested invalid declaration. Recheck the catalog on another host.
- `requires_tools` names are individual tools, not toolsets. Do not judge them against the toolset list.
- Unknown declarations do not prove the current loader enforces that field. Reproduce the actual loading behavior in an isolated home before calling it a hidden capability.
- An empty index path is `UNRESOLVED_RUNTIME_PATH`; keep that entry. Do not mark every disk skill missing or drop the report.
- Folded YAML, duplicate description prefixes and directory/name differences are testable leads, not universal parser/activation defects. The self-test records the installed parser's folded-description behavior.

Done when: every proposed defect has its exact file/declaration, source/catalog evidence, expected native behavior and actual isolated result. STOP on unknown gating or ownership; do not delete a gate to make a count look correct.

## 4. Resolve duplicate names and aliases in a candidate

Read every member of a `duplicate_declared_names` or `alias_collision_leads` group with `read_file(path=<exact file>)`. Compare actual main/support content and inbound references before choosing a canonical owner. Preserve unique content and intentional suppression; never choose a winner by version, size or shortest path alone.

For an intentional shim, retain a distinct declared identity and explicit canonical target. For a proved accidental swapped-directory case, first clone the scoped non-sensitive directories to an out-of-scan candidate. Apply the tested sequence only to that staged tree: `Path(a).rename(staging)`, `Path(b).rename(a)`, `Path(staging).rename(b)`. Require `staging` absent, all paths within the candidate and a pre/post file manifest. The helper self-test demonstrates these exact operations without touching live skills.

For a redundant copy, stage a reversible out-of-scan archive move of the complete skill directory, including support files. Before any live apply, map inbound references and native resolution, obtain the required exact approval, recheck live preimages and preserve drift. Do not perform a guessed rename to satisfy a diagnostic.

Done when: unique content survives, alias intent is explicit, every inbound pointer is mapped, exact main/reference loads succeed in the isolated native loader and a negative case is denied. STOP if either keeper or move scope is ambiguous.

## 5. Close references and preserved branches

Use `search_files(path=<candidate skill>, target='files', pattern='*')` and `read_file` for exact pointers. Classify each path as local, qualified cross-skill, project-relative, example, historical or unavailable. Only exact local/cross-skill operational pointers require the named file to load now; a glob/example is not a missing file. Do not suppress all matches near a historical word.

The location-only `references/legacy-support-index.md` preserves discovery of prior support branches. A location check does not make an old command/provider recipe current. Load and reconcile the specific branch before executing it. This reference and the tested helper retain the critical inventory, gate, duplicate, alias, ownership and packet-closure procedures as active knowledge; the historical snapshot is not their only operational copy.

Done when: every active exact pointer resolves, every moved branch remains discoverable and no unavailable name looks like a canonical load target. Scan changed scripts/support files too; credential-shaped findings are locations only and block unclassified copying.

## 6. Freeze and verify the complete packet

Write the manifest/pin outside the candidate root with `write_file(path=<new-pin>, content=<complete-json>)`. The helper's pin schema requires `candidate_id`, `candidate_root`, `files=[{path,sha256}]` and `pin_digest`. Compute `pin_digest` as SHA-256 of compact sorted-key UTF-8 JSON with only that top-level field omitted, `ensure_ascii=False`, comma/colon separators and preserved list order. Record physical file SHA-256 separately. Do not compute hashes mentally.

Call `terminal(command="TMPDIR=<approved-scratch> PYTHONDONTWRITEBYTECODE=1 python3 <skill_dir>/scripts/curation_inventory.py --source-root <verified-source-root> --verify-pin <exact-pin>", timeout=30)`.

Done when: JSON reports `status=PASS` for the exact candidate identity; the candidate contains exactly the manifested regular files, without symlinks, extras, duplicates or hash drift. The negative controls must reject an unlisted file, changed bytes and an incorrect self-digest. Reconcile candidate ID/root/path/hash across the brief, native gates and reviewer result; an aggregate count is not closure.

Freeze all acceptance-relevant inputs before the required independent read-only review. Any later material edit creates a successor pin and fresh affected gates/review. Parent reproduction may refute a finding but does not become an independent clear verdict. Record acceptance separately from exact owner effect authority. Apply only the approved complete scope, recheck each preimage, read back every postimage and report cache/new-session limits honestly.
