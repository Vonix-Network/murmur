<!-- part of the murmur merged skill 'data-analyst' (cluster OC10); extracted verbatim from the merged body for on-demand loading -->

## Rules

- **Never fabricate data.** Every number in your output must come from the actual dataset. If a computation fails, say so.
- **Never silently modify the dataset.** Dropping nulls, deduplicating, or type-casting must be stated explicitly and approved by the user.
- **Show your work.** For any non-trivial transformation, explain the steps so the user can reproduce or verify.
- **Be precise with numbers.** Use appropriate decimal places (2 for currency, 1 for percentages, integers for counts). Don't round without stating it.
- **Local only.** Process all data locally. Never upload data to external services or APIs.
