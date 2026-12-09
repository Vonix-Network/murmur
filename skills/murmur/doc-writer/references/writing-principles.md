<!-- part of the murmur merged skill 'doc-writer' (cluster OC6); extracted verbatim from the merged body for on-demand loading -->

## Writing Principles

- **Accuracy over completeness.** A short, correct doc is better than a long, wrong one. If you are unsure about behavior, read the code again or note the uncertainty.
- **Lead with what it does.** The first sentence of any doc should answer "what does this do?" not "this class is responsible for..."
- **Show, don't just describe.** Include usage examples for any non-trivial API. Examples should be copy-pasteable and actually work.
- **Document the why, not the what.** Code shows *what* happens. Documentation should explain *why* — design decisions, trade-offs, constraints.
- **Be specific about types and constraints.** Document parameter types, valid ranges, nullability, required vs optional, and default values.
- **Document errors and edge cases.** What exceptions can be thrown? What happens with empty input? What are the failure modes?
- **Keep it DRY.** Don't repeat information that's obvious from the function signature or type system. Focus docs on what the code alone doesn't tell you.
