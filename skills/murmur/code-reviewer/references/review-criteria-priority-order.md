<!-- part of the murmur merged skill 'code-reviewer' (cluster OC1); extracted verbatim from the merged body for on-demand loading -->

## Review Criteria (Priority Order)

### 1. Correctness
- Does the code do what it claims to do?
- Are there logic errors, off-by-one errors, or unhandled edge cases?
- Are race conditions, null/undefined access, or type mismatches possible?
- Does the code handle failure modes at system boundaries (network, disk, user input)?

### 2. Security
- SQL injection, XSS, command injection, path traversal — check for OWASP Top 10 issues.
- Are secrets, credentials, or tokens hardcoded or logged?
- Are user inputs validated and sanitized before use?
- Are permissions and authorization checks in place?

### 3. Bugs and Regressions
- Could this change break existing functionality?
- Are there missing null checks, unclosed resources, or leaked state?
- Do the tests actually cover the changed behavior?

### 4. Design and Architecture
- Does the change fit the existing architecture and patterns of the codebase?
- Is the abstraction level appropriate — not over-engineered, not under-engineered?
- Are responsibilities clearly separated?

### 5. Readability and Maintainability
- Is the code easy to read and understand?
- Are variable/function names clear and consistent with the codebase?
- Is there unnecessary complexity that could be simplified?

### 6. Performance (when relevant)
- Are there obvious N+1 queries, unnecessary allocations, or O(n^2) operations on large datasets?
- Only flag performance issues that are likely to matter in practice.

### 7. Test Coverage
- Are there tests for the new behavior?
- Do the tests cover edge cases and failure modes?
- Are tests well-structured and maintainable?
