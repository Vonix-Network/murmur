# Dirty-worktree lineage audit

Use this reference when a canonical project checkout has mixed modified and untracked paths and the owner is asking whether work was lost, reverted, or never activated.

## Evidence order

1. **Pin the live root and baseline**
   - Confirm the canonical project path, service/runtime path, branch, and `HEAD`.
   - Record `git status --short` and `git status --short --untracked-files=all`.
   - Keep the default status count and expanded file count separate.

2. **Inventory without mutating**
   ```bash
   git status --short
   git status --short --untracked-files=all
   git diff --name-status
   git diff --stat
   git branch -avv
   git log --all --date=iso-strict --pretty=format:'%h|%ad|%s' -30
   ```
   Group paths by source, generated artifact, deploy/rollback evidence, runtime data, tests, and unknown work. Do not reset, clean, checkout over, or delete mixed-workstream paths.

3. **Index candidate lineage**
   For every candidate/acceptance/deployment record in scope, collect:
   - candidate ID and supersession chain;
   - candidate root, branch, commit, tree, and pin/manifest digest;
   - exact changed paths and expected SHA-256 values;
   - acceptance state, deployment/effect state, and runtime-activation state.

4. **Compare exact bytes**
   For each acceptance-relevant path, compare the canonical checkout and candidate checkout to the pinned manifest. Use these classifications:

   - `candidate_match`: canonical hash equals the pinned candidate hash;
   - `candidate_drift`: canonical path exists but differs from the pinned candidate;
   - `candidate_missing`: pinned path is absent from the canonical checkout;
   - `historical_artifact`: retained failed/rollback/archive output, not the active source or artifact;
   - `runtime_data`: attachments, offsets, logs, backups, or other durable state, not implementation source;
   - `unmapped_work`: source or tests with no trustworthy candidate/acceptance lineage.

   A `candidate_match` proves byte preservation only. It does not prove deployment, activation, migration, or runtime health.

5. **Check generated frontend activation**
   Read the active `dist/index.html` and follow its exact JS/CSS references. Hash those files and inspect the compiled bundle for the required route/feature markers. Compare this active entrypoint to any failed or rollback bundles under deploy evidence. Never infer live UI behavior from source presence, a successful build, or an archived bundle.

6. **Check backend activation separately**
   Read service state and health, then inspect startup/runtime evidence for the relevant module. A healthy process proves service health only; it does not prove that every dirty source path is loaded or that a candidate's migrations/effects occurred.

## Decision rules

| Observation | Classification | Report as |
|---|---|---|
| Canonical file equals pinned candidate; deployment not performed | Preserved candidate | Not lost; not activated |
| Candidate file exists only in a candidate/archive root | Candidate-only | Not lost; requires separate effect authority |
| Canonical file differs from pinned candidate | Successor/drift | Do not reuse old verdict; issue successor pin |
| Path absent from canonical tree but present in a retained candidate | Missing from live source | Candidate preserved elsewhere; restoration requires review |
| Only failed/rollback bundle is present | Historical artifact | Attempt evidence, not live state |
| Attachments/offsets/logs/backups are untracked | Runtime data | Preserve; not feature implementation |
| No trustworthy lineage for source/tests | Unmapped work | Preserve and escalate/classify before cleanup |

## Minimum report

Return:

```text
STATUS=<candidate complete|blocked|needs escalation|failed>
ROOT=<canonical path>
BASE=<branch and HEAD>
COUNTS=<default status entries; expanded files>
LINEAGE=<candidate IDs and exact pin/manifest paths>
CLASSIFIED=<path groups and counts>
LIVE_ARTIFACT=<active entrypoint and referenced hashes>
FINDINGS=<confirmed preservation, drift, missing, activation gaps>
BLOCKERS=<exact unresolved mappings>
EFFECTS=NOT_PERFORMED
```

Do not describe a path as deleted or lost until the canonical tree and all retained candidate/archive roots have been checked. Do not report candidate acceptance as deployment authority.