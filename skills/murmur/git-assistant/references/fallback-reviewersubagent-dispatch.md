<!-- part of the murmur merged skill 'git-assistant' (cluster OC4); extracted verbatim from the merged body for on-demand loading -->

## Fallback: reviewer-subagent dispatch

When CodeRabbit is unavailable, dispatch a reasoning model as the reviewer. The prompt template that produces useful output (not hallucinated):

```
GOAL: Audit the diff between <base-ref> and <head-ref> for production-blocking issues.

CONTEXT:
- Repo path: /path/to/repo
- Language(s) and frameworks
- PR purpose (one paragraph — what bug it fixes / feature it adds)
- Reviewer focus areas (user-specified, e.g. "concurrency in deferred-X pattern", "SQL injection on the query path", "resource leak audit")
- Out-of-scope: what NOT to review (files reviewed in prior waves, generated code, vendored deps)

DELIVERABLE: Severity-ranked findings report in markdown:
- 🔴 CRITICAL: blocks release (data loss, sec issue, crash on common path, broken contract)
- 🟠 HIGH: should fix before release (resource leak, broken edge case, missing error path)
- 🟡 MEDIUM: nice-to-fix (unclear naming, missing doc, minor cleanup)
- 🔵 LOW: post-release (style, minor improvement)

For each finding: file:line, severity, problem, fix. Be SPECIFIC — call out exact code.

CONSTRAINTS:
- Read-only — do NOT modify files.
- Do NOT review files outside the diff.
- Budget ~30 min, aim for ≤20 findings — quality > quantity.
- DO NOT fabricate findings. If the PR is clean, say so.
- Return ONLY the markdown report.
```

The "DO NOT fabricate" line matters. Without it some models invent plausible-looking concerns to fill the deliverable. With it, the model will say "0 CRITICAL, 0 HIGH, 2 MEDIUM, 6 LOW — no blocking issues" when that's true.

**Tool budget:** the dispatched subagent typically uses ~20-25 tool calls (mostly `git diff`, `read_file`, `search_files`) and takes 8-15 minutes for a ~1000-LOC diff. Larger diffs may need to be split.

**Trust calibration:** the subagent's report is a credible substitute for low/medium-stakes solo or small-org reviews. For regulated code (financial, medical, security-critical) you want a human reviewer regardless of the tool.
