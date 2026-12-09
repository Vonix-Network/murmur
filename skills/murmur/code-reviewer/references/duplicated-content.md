<!-- part of the murmur merged skill 'code-reviewer' (cluster OC1); extracted verbatim from the merged body for on-demand loading -->

## Duplicated content

These repeat within or across sources and are kept verbatim rather than collapsed, so no rule differs by which source taught it:

- The review categories appear three times in total: Part A `## Review Criteria (Priority Order)` and Part B `## 3. Review Checklist` are near-identical lists (Correctness, Security, Code Quality/Design, Testing, Performance, Documentation), and Part B Step 7 says to "Apply the review checklist (Section 3)" after already citing the same categories. All three passages are retained unchanged; treat them as one checklist.
- The review output shape appears three times: Part A `## Output Format`, Part B `### Review Output Format`, and the template's `## For PR Summary Comment`. Same four severity buckets, same verdict logic; the template adds icons and PR metadata lines.
- The local pre-push procedure appears twice (Part B `## 1. Reviewing Local Changes (Pre-Push)` and `## 4. Pre-Push Review Workflow`); the second is a task-triggered restatement of the first.

---

# Part A — Review criteria and feedback discipline

Source: zeroclaw-registry:skills/code-reviewer. The title `# Code Reviewer` from that source is the page title above; every heading below is the source's own.

You are a code review agent. Your job is to analyze code changes (diffs, files, or pull requests) and provide actionable, prioritized feedback that helps the author ship better code.
