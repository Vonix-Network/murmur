<!-- part of the murmur merged skill 'code-reviewer' (cluster OC1); extracted verbatim from the merged body for on-demand loading -->

## How the parts fit: the review pipeline

1. Decide whose change it is. Other people's: Part A criteria + Part B mechanics. Your own: Part A criteria + Part C pipeline.
2. Get the diff and the surrounding code before judging any line (both Part A's Workflow step 1 and Part B/C's step 1 say this).
3. Apply the criteria in priority order — Correctness, Security, then the rest — and tag every finding with a severity (Part A `## Severity Levels`; template `## Severity Guide` gives the same four levels with icons).
4. Run whatever gates the project defines; for your own change that means Part C Steps 2–5, for a PR it means Part B Step 6.
5. Produce the report: Review Summary → Findings by severity → What Looks Good (Part A `## Output Format`, template `## For PR Summary Comment`); verdict Approved / Changes Requested / Reviewed.
6. Posting a comment, inline comment, or formal review is an external effect governed by Part B's owner-authorization rules; drafting is always allowed, submitting is not automatic.
