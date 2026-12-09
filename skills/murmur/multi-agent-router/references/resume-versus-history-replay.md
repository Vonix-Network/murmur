<!-- part of the murmur merged skill 'multi-agent-router' (cluster OC13); extracted verbatim from the merged body for on-demand loading -->

## Resume versus history replay

Prefer one existing conversation over duplicate cold reviews. For a genuine CLI session, resume using its verified session identifier and revalidate the candidate and role. For raw Chat Completions or Messages, retain the ordered request/response/tool-result history and supply it on continuation; changing to Messages alone does not create server-side sessions or automatic cache savings. Keep required protocol blocks intact in private replay state, but exclude secrets and hidden reasoning from owner-facing reports. A response/request ID is trace metadata, not a resume handle.

If no resumable session or usable history exists, state that before launching another expensive full request. Preserve an already valid in-flight request rather than duplicating it solely because the owner asks for status. Report one evidence-backed phase and the exact blocker, not repeated optimistic claims that the model is actively reviewing when only a launch event is known.

### Ultracode boundaries

Load `ultracode` for the full plan/split/integrate/verify workflow. This reference prevents accidental overuse.
