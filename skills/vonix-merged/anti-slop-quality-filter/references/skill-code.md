# Code comments concern (antislop-code)

Filters comments that read as generically AI (decorative, restating the obvious, stiff, loud) while preserving comments that carry real information.

**Scope guardrail: this concern only modifies comments. Never modify executable code, identifiers, imports, formatting, indentation, whitespace, control flow, or logic. When in doubt, leave the code untouched.**

## Comments that add nothing

- **Decorative separators** — banner comments from repeated characters, ALL CAPS labels, or box drawing around a section name: `// =======================` around `Authentication`, `// -------- WORKFLOW --------`, `/* ---- ROUTES ---- */`. The decoration is the message. Fix: a single plain line, or remove entirely if the label adds nothing (R-31).
- **Restating the obvious** — `// Initialize the variable` above `let count = 0`, `// User class` above `class User {}`, `// Validate user` above `function validateUser()`, `const userAge = 25; // User age is 25`. Doubles the reading load. Fix: remove, leave the code alone.
- **Workflow narration** — `// Step 1: Validate input`, `// Step 2: Process request`, `// First...`, `// Next...`, `// Finally...`. The control flow is visible in the code; numbering it reads as a checklist. Fix: remove. If the flow is genuinely hard to follow, that is a structure problem, not a missing comment.
- **Empty labels** — `// Main logic`, `// Core logic`, `// Business logic`, `// Helper function`, `// Entry point`, `// Note: This is important.` The label names a category, not a fact. Fix: remove unless it carries specific information: "Note: retries happen only on 5xx" earns its place; "this is important" does not.
- **Vague placeholders** — `// TODO: Improve this`, `// Future improvements`, `// Additional optimization can be added here`, `// Add more validation`. A vague TODO names a feeling, not a task. Fix: remove; keep a TODO only when it names a specific task with enough context to act on.
- **Signature echo** — JSDoc repeating `@param price The price.` and `@returns Total price.` for a function whose name and parameters already say it. Fix: simplify or remove the echo; keep documentation that explains business rules, edge cases, assumptions, algorithms, limitations, side effects, API behavior, or security implications. Never strip real documentation.
- **Decorative emoji** — `// ✅ Validation`, `// 🚀 Performance`. Visual noise, and that specific set is the AI default vocabulary. Fix: plain English, or remove if the label adds nothing.
- **End markers** — `} // end if`, `# End of function`, `// End processOrder`. The closing brace already ends the block. Fix: remove; keep one only in a long file where it genuinely prevents confusion, not as a habit.

## How it should read

- **The over-explained comment** — one comment running several lines, stacking reasons, context, and history around a fact that fits in one line. Every sentence is true; the length is the tell. Fix: cut to the constraint alone, one line, two at most, never three. Keep the platform trap, the silent failure, the protocol rule, the performance cost; drop the issue number, version history, and reasoning chain.
- **Line-by-line narration** — a comment on every trivial statement. When every line is commented, none of the comments matter. Fix: one concise comment per logical block, none if the block needs none.
- **Stiff or loud wording** — "This function is responsible for validating whether the supplied credentials are valid before continuing with the authentication process", `// MAIN LOGIC` in caps. Reads as generated, not as an engineer leaving a note. Fix: short sentence-case lines in a natural developer voice, explaining why rather than what.

## Not a ban (preserve these)

Never remove comments that explain: business logic and intent, architectural decisions, security considerations, performance trade-offs, concurrency behavior, protocol details, API contracts, workarounds, edge cases and assumptions, licensing and legal notices.

Example that must stay:

```js
// Stripe may retry webhook deliveries for up to three days.
// Ignore duplicate events using the event ID.
```

A comment earns its place when it explains something the code does not already show: the reason, the constraint, the non-obvious behavior.

**Value is not length.** Earning a place says what may stay, never how long it may run. A workaround note is one line about the workaround, not a paragraph about it. The example above is two lines because two facts are real, not because two lines is a target. This is the most common reason a comment survives a review it should not: the content is legitimately valuable, so the length goes unexamined.

## Code comment checklist (all must be yes)

- Does every comment add information the code does not already show? (R-31)
- Avoids decorative separators, ALL CAPS banners, and box-drawn headers?
- Avoids restating the obvious line, declaration, or signature?
- Avoids step-by-step workflow narration?
- Avoids empty labels and vague TODOs that name no task?
- Avoids decorative emoji and end markers?
- Comment density one per logical block, not one per line?
- Every comment one line, or two only when the second carries a new fact?
- Remaining comments read short, natural, sentence case?
- Scope guardrail held: only comments changed, the code untouched?
