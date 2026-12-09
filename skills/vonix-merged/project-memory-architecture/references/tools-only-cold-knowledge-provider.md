# Tools-only cold knowledge provider

Use this reference when reducing Hermes prompt pressure by moving long skill/reference material into searchable storage.

## Boundary

- Keep executable safety, routing, acceptance, effect, credential, deployment, and recovery rules in class-level skills.
- Store long examples, architecture rationale, historical decisions, catalogs, and non-authoritative references in the cold corpus.
- Never let retrieved memory authorize an effect or replace current source/runtime evidence.

## Candidate shape

- One read-only broker/provider per Hermes profile boundary.
- Explicit project/version/scope allowlist.
- Search and status tools only for the first canary; no write or turn-ingestion tool.
- `prefetch=false` and `automatic_ingestion=false` by default.
- Bounded results with source path, digest/revision, truth label, and freshness scope.
- No raw credentials, protected payloads, unbounded transcripts, or volatile task progress.

## Verification contract

Run the provider only in a disposable Hermes home before activation and verify:

1. plugin discovery and provider availability;
2. prompt assembly contains no changing corpus dump;
3. explicit search returns bounded provenance-bearing results;
4. empty-query and unknown-tool negative cases fail safely;
5. scope filtering excludes other projects/versions;
6. status reports the indexed count and read-only mode;
7. database/file modification time is unchanged by search;
8. live Hermes config, gateway, skills, and external providers remain unchanged.

Record the candidate root, exact digest, prompt-size baseline, test outputs, and owner approval boundary. A working isolated provider is not live activation.

## Known Hermes layering

Native skill discovery already gives a compact catalog and loads full skill bodies/references on demand. The cold provider is for the material that should not be present in the hot catalog/body path; it must not become a second always-injected prompt. Session history search is a separate archaeology layer, not canonical project truth.
