# Hermes routing successors: private diagnostics and verifier scratch

Use this reference when an immutable Hermes doctrine/config candidate must validate live-profile behavior without letting diagnostics mutate the live home.

## Boundary

- The candidate, manifest-listed artifacts, and live Hermes/profile roots stay read-only.
- A mode-`0700` disposable scratch outside the candidate is the only writable verifier workspace; create `scratch/tmp` and set `TMPDIR` there.
- Review outputs are either manifest-bound before freeze or explicitly named dynamic review exclusions. A dynamic verdict never changes candidate identity or grants effect authority.
- Never expose config values, environment values, credential-bearing URLs, secret files, or credential-derived digests.

## Private diagnostic-home recipe

1. Copy the exact live/candidate `config.yaml` into a mode-`0700` private home.
2. Link read-only `SOUL.md`, `memories`, and skill roots when their exact content must be exercised.
3. **Materialize enabled plugin code as real directories.** Do not use a symlinked plugin root for activation evidence; plugin discovery can treat that topology differently from the real profile.
4. Clear ambient selectors such as `HERMES_PROFILE`, `HERMES_PROFILE_NAME`, `HERMES_TASK_ID`, `HERMES_SESSION_ID`, `HERMES_PLATFORM`, and channel identifiers. Set only the intended `HERMES_HOME` and `PYTHONDONTWRITEBYTECODE=1`.
5. Hash the private config, run the diagnostic, then hash it again. A private-copy mutation is a failed gate unless the candidate explicitly reviewed that normalization.
6. Re-hash the live config separately before and after review. Any live mismatch creates a successor pin; never absorb it into the frozen packet.

Treat **every** Hermes CLI invocation—including `hermes --version`, `hermes config check`, and `hermes prompt-size`—as potentially normalization-capable. Prefer `importlib.metadata.version("hermes-agent")` for installed-version identity when no CLI behavior is required.

## Eager versus deferred tool closure

An eager `agent.tools` name set is not the complete granted surface when Hermes uses the `tool_search` bridge.

Bind and verify all of these independently:

1. exact eager schema names from the fresh profile agent;
2. exact unassembled definitions from `get_tool_definitions(..., skip_tool_search_assembly=True)`;
3. deferred tool names and their registry toolsets;
4. enabled plugin manifest identity plus hashes of the reviewed plugin entry files;
5. sanitized MCP server names and explicit allowlists, while comparing any credential-bearing subtree only in memory.

A configured plugin toolset absent from eager schemas may be correctly deferred; prove its unassembled definition and registry entry before calling it inert or missing.

## Independent verifier scratch

For deterministic gates that require temporary files:

1. Freeze and chmod the candidate before dispatch.
2. Put the verifier CWD in the separate scratch and set its `TMPDIR` below scratch.
3. A `workspace-write` sandbox is acceptable only when the writable workspace is the disposable scratch and candidate/live roots remain outside it and read-only.
4. Run tests from absolute candidate paths; require all generated files to remain in scratch.
5. Write the model's verdict into scratch first. The parent reads it back, validates route/model/candidate identity and report completeness, then copies it to an explicitly excluded durable review path.
6. Re-enumerate the candidate and re-hash manifest-listed files plus live baselines after review.

A verifier unable to create required test temporaries has produced **no gate result**. Do not substitute frozen worker evidence or parent-owned checks for the independent rerun.

## Dynamic prompt preflight

Generate the verifier prompt only after the manifest digest exists. Immediately verify:

- nonzero byte length;
- restrictive mode;
- exact candidate path;
- exact digest marker count of one;
- template hash still matches the manifest.

If an indirect helper reports a prompt write but read-back shows the file absent, stop the launch. Use a parent-owned direct write and immediate read-back; do not infer success from the helper envelope.

## Acceptance boundary

Private diagnostics prove only the inspected candidate behavior. Independent review remains advisory; owner approval and any live apply/restart/install/deploy effect remain separate.
