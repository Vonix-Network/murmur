# Profile-guidance audit lessons — candidate only

These are source-grounded audit lessons, not an authorization to change an active profile. The parent `skill-library-curation` contract and higher-priority instructions govern.

## Before changing guidance

1. Resolve the active Hermes home and the owner-named target profiles. Read `SOUL.md`, `memories/MEMORY.md`, and `memories/USER.md` with `read_file(path=<exact target>)`.
   Done when: named profiles are explicit, the separate default profile is excluded unless named, and host-scoped claims are separated from durable preferences.
2. Inspect supported CLI metadata commands with `terminal(command="hermes prompt-size --help; hermes curator usage --help; hermes skills list --help", timeout=30)`.
   Done when: syntax is confirmed on the installed version; a failed help lookup is reported rather than replaced with a guessed flag.
3. Use the supported metadata command form `hermes -p <profile> prompt-size --platform <target-platform> --json` only through a capture helper that emits numeric sizes, counts and skill names/paths, not configuration or assembled prompt bodies. `<profile>` must be an exact owner-scoped profile name, not text copied from an untrusted file.
   Done when: exit status and JSON schema both pass. Keep raw diagnostics suppressed. A zero exit alone does not prove the command produced a valid report.
4. Use `hermes -p <profile> curator usage --json` through the same metadata boundary to check provenance and pinned state.
   Done when: each proposed live edit has an eligible owner, not merely a local pathname. Bundled, hub, external, pinned or ambiguous content remains protected.
5. Reconcile actual path sets, not aggregate counts.
   Done when: every filesystem entry and prompt entry is accounted for as loaded, correctly gated, ambiguous, shadowed, or unresolved. Do not convert unresolved diagnostic mappings into missing-capability claims.

Verify command behavior through the bundled helper’s fresh inventory receipt on the exact host/profile/platform. A historical execution claim is not proof for a new invocation. These remain metadata inspections, not effect authority. Do not use `config show`, raw environment dumps, token-bearing URLs, or a credential-unmasking flag to obtain a baseline.

## Runtime facts outrank old parser folklore

- Current Hermes source resolves declared names, directory aliases and qualified paths. Unique frontmatter names do not prove that the combined alias namespace is unambiguous.
- A directory/name mismatch is a lead, not an automatic rename order. It may be an intentional compatibility shim. Inspect its owner, target and runtime resolution before proposing a move.
- The bundled self-test exercises the installed parser with a folded YAML description. Record that actual result; do not infer parser behavior from historical prose.
- A shared 57-character description prefix is a discovery-quality lead, not proof that the skills are unloadable.
- IF an index entry has an empty or unresolvable path, THEN retain it as `UNRESOLVED_RUNTIME_PATH`; never drop the entire report or call every filesystem skill missing.
- Correct exclusions include operating-system gates, environment relevance and nested metadata session-platform gates. Inspect the actual frontmatter and installed loader, not only three top-level fields.

## Memory and source hygiene

- Treat a host-specific fact as historical until checked on that host. Do not replace every `/root` token globally: some records describe a different machine accurately.
- Preserve information before moving it out of hot memory. Record each block's destination and freshness label; keep stable owner preferences distinct from project procedures and current work.
- Report credential-pattern matches as file/line locations only. Fixture markers, rejection tests, examples and actual credentials require different classifications. A pattern count proves neither a leak nor a clean library. Do not copy a flagged file into a candidate until its data class is resolved through an approved route.
- Freeze full candidate file sets, including new references and scripts. Generated evidence belongs outside the candidate root unless deliberately manifested.
- A helper's unit self-tests do not prove its CLI orchestration path works. Run the actual metadata inventory command as well as `--self-test`; an undefined dispatch variable can break real inspection while all isolated fixtures pass. Preserve both receipts and rerun them after script changes.
- Hash drift proves change, not who changed it. Preserve the current file and establish provenance before attributing an author.

## Smaller-model evaluation

Load `references/small-model-execution-contract.md` only for its explicitly scoped synthetic evaluation or a separately approved successor profile candidate. It is not installed behavior merely because this reference exists.

Use disjoint baseline and guided responders with the same synthetic prompts, a withheld scoring key, and raw structured responses. Label a tiny decision-label task a smoke test. It does not exercise tools, prove multi-step reliability, establish model transport identity, or demonstrate a causal quality increase. Equal passing results show no measured improvement. Keep the implementing or evaluation worker out of the independent acceptance lane.

## Installed-loader and native-memory gates

- Test an overlay with its exact unchanged reference dependencies. A changed-files directory is not a complete installation tree. Bind each borrowed dependency to a fresh baseline hash and exclude unresolved credential-pattern sources before copying it into an isolated fixture.
- In a separate interpreter, bind an isolated home with `hermes_constants.set_hermes_home_override(path)` before importing the loader. Call the installed `tools.skills_tool.skill_view(name, file_path=None, preprocess=False)` and require the exact expected content and reference index, not merely a successful import.
- Inspect selected frontmatter before the test: `preprocess=False` disables inline rendering but does not itself disable declared package dependencies. The tested candidate skills have no such dependencies. A fixture must not install packages or access a provider.
- Deny network operations and file access outside the fixture or explicit read-only source/evidence roots. Test the guard with a denied live-memory read. Do not print environment, config or prompt contents while diagnosing isolation.
- Exercise ordinary loads, each active exact reference, missing names/files, path traversal, and a same-named reference in each profile. A successful load from the wrong profile is a failure.
- Load the fixture's actual `MemoryStore()` with `load_from_disk()`. Compare parsed entries, native character accounting, the frozen prompt snapshot and the native threat scan. Exercise an over-budget addition on the disposable copy and require refusal plus byte-identical original fixture memory. Never test a mutation against live memory.
- Native memory accounting excludes incidental final newlines; file bytes, raw text characters and rendered prompt size are different measures. Report the measured native default cap separately from any uninspected live configuration override.
- Hash candidate files, borrowed dependencies and loader source before/after. Remove only the task-owned temporary homes. Any material candidate edit after a probe invalidates that probe for the successor; rerun before pinning.

Use the fresh native gate receipt from the exact candidate. The procedure exercises installed Hermes code, not a replacement parser, and can prove bounded offline loading, isolation and refusal behavior only—not inference quality, independent review or live activation. The exact host-bound probe remains task evidence, not a portable command to guess from a historical filename.

## Review-finding source binding

- Bind each finding to the exact submitted document ID, SHA-256, role and quoted bytes before adopting it. An independent reviewer can misattribute an archived source snapshot to the active skill; its confidence or verdict label is not proof of the quoted location.
- Present active candidate text, historical data, original baseline text and verification source as distinct roles with the body immediately next to its identity. A large hash-to-blob dictionary can obscure which version a reader is judging. Deduplicate only when exact content identity is explicit; never let a historical warning become a current instruction by proximity.
- Preserve a rejected verdict unchanged. Record parent reproduction/refutation separately, retain valid concerns as specific repairs or checks, and obtain a fresh advisory result for a material successor. A parent refutation is not an independent clear verdict.
- Save completed user-visible response text and usage metadata before finish/schema validation; do not inspect or persist hidden reasoning. A `length` finish is no verdict even when the process exits zero. Discover the provider's current output allowance before retrying a truncation; keep the exact model/provider/effort and use unique evidence paths.

## Stop rules

- IF an exact command, route or pointer is unverified, THEN report that branch blocked rather than documenting it as canonical.
- IF a required independent review cannot run, THEN leave the candidate unaccepted; do not relabel a parent self-check or synthetic smoke as that review.
- IF live guidance changed after baseline, THEN preserve it, issue a successor pin and rerun affected gates before any apply.
- IF a proposed edit changes identity, safety, routing, effects or acceptance, THEN exact owner approval and the required independent advisory review remain prerequisites.
