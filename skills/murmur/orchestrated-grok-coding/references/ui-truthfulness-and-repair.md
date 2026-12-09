# UI candidate reconciliation, truthfulness, and same-lineage repair

Use this reference for substantial Grok-built UI candidates with live-data contracts, route slices, or independent verifier gates.

## 1. Reconcile the worker result against Git

A worker report is candidate data, not identity evidence. After the worker quiesces:

1. Read the actual worker log and durable result.
2. Record `git rev-parse HEAD`, `git rev-parse HEAD^{tree}`, and clean status.
3. Compute the exact base-to-candidate path set with:

```bash
git diff --name-only <base>..<candidate>
git ls-files --others --exclude-standard
```

4. Compare that set to the worker-declared `CHANGED_PATHS` and the allowed roots. The sets must match exactly, including files the worker forgot to report. A mismatch invalidates the worker’s scope report; do not silently edit an existing pin. Freeze the actual candidate and issue a parent-owned exact pin/successor metadata record before verification.

## 2. Truthfulness gates for live-data UI

When an endpoint exposes explicit states such as `ok`, `empty`, `unavailable`, `hidden`, or missing data:

- static HTML must use neutral copy that does not claim live activity, counts, presence, unread state, or progress before data arrives;
- JavaScript may use activity copy only when the corresponding response is `ok` and contains the required non-empty payload;
- `empty` and `unavailable` must render explicit quiet/unavailable states;
- missing or malformed data must fall back to neutral copy, never fabricated success;
- tests must assert each status branch and assert that the unconditional activity/count literal is absent from the static shell and renderer.

A polished visual surface can still be incorrect if its copy implies data that the backend did not return. Independent review should inspect user-visible literals, not only API calls and selectors.

## 3. Ordered independent verification

Use one fresh independent read-only verifier against the exact candidate pin. Require a structured recommendation, not acceptance. The verifier should stop on the first required defect and mark later checks `NOT_RUN`; do not reinterpret an incomplete report as a pass or start redundant reviewers.

A parent-owned green test suite does not override a verifier finding. Preserve the rejection until the candidate changes. Do not reuse the rejected candidate’s pin, gates, or verdict after repair.

## 4. Same-lineage repair

For a substantive or coherent verifier finding:

1. Preserve the rejected candidate and verifier result.
2. Confirm the same workspace, scope, route, model, and Grok session lineage are still available.
3. Write a compact repair brief containing the exact finding, independently confirmed source locations, backend contract/state semantics, required regression tests, and unchanged prohibitions.
4. Resume the exact Grok session with the current CLI continuation form, for example:

```bash
grok --continue --cwd /absolute/repo --always-approve --max-turns 50 \
  --disallowed-tools Agent --output-format plain \
  -p "<compact repair packet>"
```

Include the exact owner-authorized model/route flag when the selected route requires it. Do not cold-start a duplicate worker merely because the first candidate was rejected.

5. After the successor commit, recompute HEAD/tree/path set, create a new pin digest, rerun all affected parent gates, and obtain one fresh independent verifier. The previous verifier remains evidence of the defect, not evidence for the successor.

## 5. Browser evidence boundary

Static route checks and HTTP 200 responses do not prove rendered desktop/mobile interaction. If a browser session is genuinely unavailable, record browser evidence as unavailable/blocked and keep acceptance or preview disposition explicit. Do not infer visual success, and do not turn one missing binary into a permanent tool refusal; retry through the approved browser route in a later environment.
