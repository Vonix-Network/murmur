<!-- part of the murmur merged skill 'doc-writer' (cluster OC6); extracted verbatim from the merged body for on-demand loading -->

## UI acceptance profile

For a MUI admin wiki, verify:

- route and nav entry inside the existing auth-gated shell;
- search, category filtering, shareable document state, related/previous/next navigation;
- desktop index/article/contents-sources columns;
- mobile collapsed document browser and no horizontal overflow;
- status/evidence/visibility/audience badges;
- citation numbering and de-duplication with a selector probe;
- build/typecheck/lint after content authoring, not only after the scaffold worker.

If browser auth blocks a real render, use an explicitly local-only mock gate for visual QA, then rebuild with mocks disabled. Report any missing viewport capture as an evidence limitation; never turn a worker's screenshot claim or a green build into visual acceptance.

# Reference: Workspace AGENTS.md + VPS dashboard pattern

Use when a user wants every workspace/codebase on a VPS to have agent guidance and a visual map of what Hermes/agents have worked on.
