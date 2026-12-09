<!-- part of the murmur merged skill 'doc-writer' (cluster OC6); extracted verbatim from the merged body for on-demand loading -->

## State the transfer, and state where authority stops

Open with who decides. A document that never says produces one of two failures: an agent
that waits for permission it was already given, or one that takes authority it was not.

```markdown
**<Agent> owns autonomous development on <project>.** It is not a contributor, a reviewer,
or a tool being evaluated — it owns the work.

<Control-plane> remains owner-facing: acceptance records, effect authority, and anything
irreversible still route through the owner. <Agent> does the development.
```

Then draw the line concretely, because "autonomous" is where the ambiguity hides. Separate
the reversible from the irreversible and name both sides: development, refactors, tests,
docs, and commits are inside; deploys, credential changes, DNS, destructive migrations,
live money, and production data are not, unless the owner says so in as many words.

**Do not infer broader authority from a broad phrase.** "Fully in charge of development"
does not mean "may deploy". If the answer matters, state the boundary you applied and invite
one sentence of correction — that is cheaper than the wrong guess in either direction.
