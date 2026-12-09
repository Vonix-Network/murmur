# Gateway Candidate Runtime Review

Reusable read-only review recipe for a pinned Python gateway candidate where a reported live/runtime delta is narrow and correctness-sensitive.

## Identity and provenance

1. Hash the exact candidate files independently.
2. Locate the installed source and the actual import origin (`module.__file__` with candidate `PYTHONPATH` explicitly selected for tests).
3. Hash the installed file independently; compare complete files with a full diff. Do not rely on a claimed one-line live delta or parent-provided digest.
4. Record candidate, installed, and imported identities separately. A matching installed file can show that activation did not occur, but does not prove either source is correct.

## Scope trace

For each changed identifier:

- Find its binding in the exact function/method/closure where the changed expression executes.
- Distinguish same-named variables in neighboring methods, nested closures, and context objects; lexical visibility is the gate.
- Trace arguments from the caller into the changed branch and follow the result/predicate through the delivery path.
- Remember that `py_compile` validates syntax/bytecode generation, not runtime branch names. Add a direct branch probe or regression for undefined-local risks.

## Regression coverage

Inspect the test body rather than trusting its filename or summary. The focused test must:

- import the exact candidate module;
- construct the relevant metadata/state;
- enter the changed branch (including queued follow-up or synthetic-resume conditions where applicable);
- assert the externally relevant behavior and the negative/error path;
- be run with `PYTHONPATH=<candidate-root>` and recorded as candidate-only evidence.

Adjacent tests for session flags, recovery notes, or generic acknowledgements do not cover a delivery branch unless they execute that branch.

## Activation boundary

Candidate tests and syntax checks do not prove the installed gateway loaded the candidate. Keep these gates distinct:

- candidate source correctness;
- installed-source parity;
- process/import activation;
- live restart and user-path behavior.

If restart or live messaging is prohibited/unavailable, report activation evidence as unavailable and do not claim deployment or acceptance.

## Verdict discipline

Use `ACCEPT` only when the exact candidate is correct, the changed branch is covered, identity is reconciled, and all required gates pass. Use `REJECT` for a reproduced candidate defect such as an undefined local at the changed site. Use `BLOCKED` when correctness is not decidable because required source, test, identity, or runtime evidence cannot be obtained. A passing adjacent suite cannot override a direct scope defect.
