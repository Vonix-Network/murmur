# Pterodactyl MCP `/mods` inventory candidate review

Use this reference for an independent, read-only review of a pinned Pterodactyl MCP candidate that adds mod-inventory or embedded-JAR metadata tools. It complements `pterodactyl-mcp-allowlist-hardening.md`; it does not authorize deployment, restart, or production API calls.

## 1. Freeze the exact candidate before reading source

1. Read the candidate packet first and record the declared source/test paths and hashes.
2. Recompute SHA-256 for every declared source and focused test **before** reviewing their contents.
3. Recompute after all probes. Use `PYTHONDONTWRITEBYTECODE=1` (or an equivalent disposable bytecode location) for Python imports/tests so verification does not silently widen the candidate.
4. Re-enumerate the candidate root. A packet that hashes only two files does not prove whole-candidate scope. If the root is not a Git worktree and no complete baseline/path manifest exists, report scope as unverifiable rather than inferring a clean diff.
5. Do not read logs, agent state, credential stores, or live `/opt` copies merely to complete scope evidence; classify their presence from metadata/path inventory when possible.

## 2. Verify the FastMCP contract from the registered tool

Inspect the installed server's actual registered tools, not only Python signatures or packet prose. Confirm:

- `ctx: Context` is injected and absent from the client-facing JSON schema;
- `server_id` and `search` are required for `find_installed_mod`;
- `server_id` is required for `list_installed_mods`;
- defaults for `inspect_metadata` and `max_results` are represented correctly;
- no unexpected context or implementation parameters are exposed;
- the registered output schema matches the declared return contract.

FastMCP internals vary by version. Inspect the concrete registered `Tool` object and its parameter/schema fields instead of assuming an attribute such as `inputSchema` exists.

## 3. Authorization and path gates

For each new public tool, verify this order:

```text
validate server_id -> validate allowlist -> validate search/limits -> access ctx -> make request
```

Use fake contexts that fail if accessed, plus fake clients that fail if called, to prove denial happens before context/network work. Cover the full allowlist truth table separately: unset/default wildcard, explicit `*`, empty, whitespace-only, comma-only/repeated separators, exact match, and nonmatch. The broader allowlist and local-upload-root matrix remains in the companion reference.

For `/mods` access:

- directory must be fixed to `/mods`, not caller-controlled;
- server identifiers must be validated before URL interpolation;
- returned filenames must be validated before constructing `/mods/<name>` download parameters;
- reject slash, backslash, NUL, dot, and dot-dot path components;
- use HTTPS signed URLs with redirects disabled;
- test a malicious listing filename such as `../escape.jar` and assert no download request occurs.

## 4. Bound every data plane independently

Do not treat one bound as proof of all bounds. Check separately:

- panel/list response size;
- number of returned mod rows for both `find` and `list`;
- `max_results` default, lower/upper validation, and truncation metadata;
- metadata inspections per call;
- streamed archive bytes, including a server that omits/misreports size;
- individual metadata-member bytes;
- metadata record count and field/string lengths;
- archive entry-count/central-directory pressure where the implementation uses `namelist()`.

A transport cap such as a 2 MiB HTTP response limit does not replace a tool-level row/result cap. If only `list` has a 256-row cap while `find` serializes every match, record that as a result-boundary defect or explicit contract gap.

For archive inspection, require a streaming limit (not a full `response.read()`), a hard archive bound, a hard metadata-member bound before and during extraction, and fail-honest handling for malformed ZIP/CRC/parser data. Do not accept a size check based only on a server-reported metadata field.

## 5. Audit metadata provenance and parser fallback

The result must distinguish the provenance of the final version/name fields:

- filename-inferred values should remain marked as filename-derived;
- valid embedded metadata may override the corresponding value and must change provenance to JAR metadata;
- missing, placeholder, or invalid embedded versions must not erase a valid filename inference;
- multi-mod archives must expose declared entries without silently claiming the wrong entry as the file's sole identity.

Exercise filenames with enabled and disabled suffixes, mixed case, no version, Minecraft-version-only tokens, loader tokens, and plus-sign separators. Strip `.jar.disabled` using the actual suffix length (`removesuffix` or `len(suffix)`); an off-by-one leaves `.jar` in versionless disabled-mod names.

For each supported metadata format, test:

- valid mapping/object;
- malformed syntax;
- valid syntax with the wrong top-level shape (list, scalar, null);
- placeholder values and oversized fields;
- malformed first metadata member followed by a valid fallback member.

Parser errors should not crash the public tool, but they also should not prevent trying later supported metadata sources when safe. Catch the concrete shape/parse exceptions or normalize input before `.get()` calls. Return an explicit unavailable/no-supported-metadata status without embedding sensitive payloads in error text.

If the source claims Python 3.10 fallback for `tomllib`, verify that it actually imports a compatible fallback (for example, `tomli`) or explicitly raises the supported-runtime floor. Setting the parser variable to `None` silently disables Forge/NeoForge metadata and is not a working fallback.

## 6. Focused negative tests are mandatory evidence

A happy-path fake-client test is insufficient. Add or independently run probes for:

- invalid server ID and every allowlist deny case before context/network;
- path-like search strings and malicious remote filenames;
- exact archive limit, one byte over, truncated streaming response, malformed ZIP;
- oversized metadata member and malformed JSON/TOML/manifest;
- inspection cap after more than the allowed number of rows;
- `find` and `list` result caps, invalid `max_results`, and truncation fields;
- disabled filename inference and filename-versus-JAR version provenance;
- the actual registered FastMCP schemas.

Keep probes local and fake-client based. Do not substitute a passing focused test, AST parse, or schema inspection for live activation or production user-path evidence.

## 6.1 Exact negative-probe and parser lessons

- Keep fake-client assertions scoped to the malicious request. A valid row may legitimately issue a download during the same probe; assert that no request was made with the rejected `/mods/<name>` parameter rather than asserting that the client made no download calls at all.
- Test semantic-invalid metadata separately from syntax-invalid metadata. A syntactically valid JSON object with missing/`null` identity fields must yield an empty entry and allow later metadata sources (for example, the manifest) to be tried; returning a loader-only placeholder counts as a false successful parse.
- Scalar metadata fields (`version`, IDs, names, ranges) must reject dict/list values instead of JSON-stringifying them. Otherwise an invalid embedded version can override a valid filename inference and be falsely labeled `jar_metadata`.
- Exercise legal folded `MANIFEST.MF` attributes; continuation lines beginning with one space are part of the preceding value and must be reconstructed before parsing.
- Include plus-separated filename fixtures such as `mod+1.20.1+0.5.1.jar` when checking filename inference, not only hyphenated examples.

## 6.2 Python-runtime compatibility gate

If the candidate comments or code implies a Python `<3.11` path, a bare `except ModuleNotFoundError: tomllib = None` is a blocker. Independently inspect the requirements/runtime metadata for a conditional `tomli` (or equivalent) fallback or an explicit Python `>=3.11` floor, then simulate the missing-parser branch against a valid Forge/NeoForge archive. A valid `mods.toml` returning `no_supported_metadata` proves the fallback is silently disabling required functionality.

## 6.3 Final candidate closure

After all read-only probes, re-enumerate the candidate root and recompute every packet/source/test/report hash. Run Python with `PYTHONDONTWRITEBYTECODE=1` (and `-B` where available); use AST parsing rather than `py_compile` when the candidate root must remain artifact-clean. Confirm the live file set still equals the declared packet set and compare the final source diff against the hashed base. For FastMCP, inspect the installed object shape (`ToolManager._tools`/`Tool.parameters` and `output_schema`, or `await mcp.list_tools()`/`inputSchema` and `outputSchema`) instead of assuming one version's attributes.

## 7. Reporting shape

Report in this order:

1. PASS/FAIL advisory verdict;
2. source/test hash matches and post-probe recheck;
3. authorization/path, bounds, parser, provenance, schema, and scope results;
4. concrete findings with severity, file:line, trigger, impact, and remediation direction;
5. test commands and bounded outputs;
6. missing runtime/scope evidence and effect authority (always withheld for this review class).

Separate confirmed source defects from test/evidence gaps and from unavailable runtime or baseline evidence. A non-Git candidate with only a two-file hash packet can still support a source review, but it cannot support a whole-candidate scope or acceptance claim.
