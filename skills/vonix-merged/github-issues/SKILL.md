---
name: github-issues
description: Manage GitHub issues with gh; use when creating, triaging, labeling, assigning, or closing issues.
license: MIT
author: Hermes Agent
version: 1.1.0
category: github
---

<!-- provenance: hermes-oro:github/github-issues sha256:58c8af9ee4e0c7a2; conversion: frontmatter-normalised (ZeroClaw Agent-Skills contract); merge seam: none; dropped frontmatter keys: platforms -->
# GitHub Issues Management

Create, search, triage, and manage GitHub issues through the approved `gh` route. Direct REST fallback instructions are intentionally absent because they create an operational credential-handling path. If `gh` is unavailable, STOP and request owner setup outside Hermes.
---

## Effects and owner authority

This is a candidate/draft runbook. Creating, editing, assigning, commenting on, closing, reopening, or bulk-mutating issues are external effects. Hermes MUST NOT execute them unless a separate named owner authorization covers the exact repository, issue scope, and action.

## 1. Viewing Issues

**With gh:**

```bash
gh issue list
gh issue list --state open --label "bug"
gh issue list --assignee @me
gh issue list --search "authentication error" --state all
gh issue view 42
```

> REST fallback omitted: use the approved `gh` route. If it is unavailable, STOP and request an owner-approved secret-safe wrapper.

## 2. Creating Issues

**With gh:**

Hermes MUST draft the title and body only by default. Creating an issue is an external effect. The command below is an **OWNER-AUTHORIZED EXAMPLE ONLY** and requires separate named owner authorization for the exact repository and issue.

```bash
# OWNER-AUTHORIZED ONLY; do not execute as a default Hermes action.
gh issue create \
  --title "Login redirect ignores ?next= parameter" \
  --body "## Description
After logging in, users always land on /dashboard.

## Steps to Reproduce
1. Navigate to /settings while logged out
2. Get redirected to /login?next=/settings
3. Log in
4. Actual: redirected to /dashboard (should go to /settings)

## Expected Behavior
Respect the ?next= query parameter." \
  --label "bug,backend" \
  --assignee "username"
```

> REST fallback omitted: use the approved `gh` route. If it is unavailable, STOP and request an owner-approved secret-safe wrapper.

### Bug Report Template

```
## Bug Description
<What's happening>

## Steps to Reproduce
1. <step>
2. <step>

## Expected Behavior
<What should happen>

## Actual Behavior
<What actually happens>

## Environment
- OS: <os>
- Version: <version>
```

### Feature Request Template

```
## Feature Description
<What you want>

## Motivation
<Why this would be useful>

## Proposed Solution
<How it could work>

## Alternatives Considered
<Other approaches>
```

## 3. Managing Issues

### Add/Remove Labels

**With gh:**

Editing labels is an external effect. Hermes MUST draft the command; these are **OWNER-AUTHORIZED EXAMPLES ONLY** for the exact repository and issue.

```bash
# OWNER-AUTHORIZED ONLY; do not execute as a default Hermes action.
gh issue edit 42 --add-label "priority:high,bug"
# OWNER-AUTHORIZED ONLY; do not execute as a default Hermes action.
gh issue edit 42 --remove-label "needs-triage"
```

> REST fallback omitted: use the approved `gh` route. If it is unavailable, STOP and request an owner-approved secret-safe wrapper.

### Assignment

**With gh:**

Changing assignment is an external effect. Hermes MUST draft the command; these are **OWNER-AUTHORIZED EXAMPLES ONLY** for the exact repository and issue.

```bash
# OWNER-AUTHORIZED ONLY; do not execute as a default Hermes action.
gh issue edit 42 --add-assignee username
# OWNER-AUTHORIZED ONLY; do not execute as a default Hermes action.
gh issue edit 42 --add-assignee @me
```

> REST fallback omitted: use the approved `gh` route. If it is unavailable, STOP and request an owner-approved secret-safe wrapper.

### Commenting

**With gh:**

Posting a comment is an external effect. Hermes MUST draft the comment text; the example below is an **OWNER-AUTHORIZED EXAMPLE ONLY** for the exact repository and issue.

```bash
# OWNER-AUTHORIZED ONLY; do not execute as a default Hermes action.
gh issue comment 42 --body "Investigated — root cause is in auth middleware. Working on a fix."
```

> REST fallback omitted: use the approved `gh` route. If it is unavailable, STOP and request an owner-approved secret-safe wrapper.

### Closing and Reopening

**With gh:**

Changing issue state is an external effect. Hermes MUST draft the command; these are **OWNER-AUTHORIZED EXAMPLES ONLY** for the exact repository and issue.

```bash
# OWNER-AUTHORIZED ONLY; do not execute as a default Hermes action.
gh issue close 42
# OWNER-AUTHORIZED ONLY; do not execute as a default Hermes action.
gh issue close 42 --reason "not planned"
# OWNER-AUTHORIZED ONLY; do not execute as a default Hermes action.
gh issue reopen 42
```

> REST fallback omitted: use the approved `gh` route. If it is unavailable, STOP and request an owner-approved secret-safe wrapper.

### Linking Issues to PRs

Issues are automatically closed when a PR merges with the right keywords in the body:

```
Closes #42
Fixes #42
Resolves #42
```

To create a branch from an issue:

**With gh:**

Creating or checking out a branch is local state preparation. Pushing it remains an external effect and requires separate named owner authorization.

```bash
gh issue develop 42 --checkout
```

**With git (manual equivalent):**

```bash
git checkout main && git pull origin main
git checkout -b fix/issue-42-login-redirect
```

## 4. Issue Triage Workflow

When asked to triage issues:

1. **List untriaged issues:**

> REST fallback omitted: use the approved `gh` route. If it is unavailable, STOP and request an owner-approved secret-safe wrapper.

2. **Read and categorize** each issue (view details, understand the bug/feature)

3. **Draft labels and priority** (see Managing Issues above); apply them only with separate named owner authorization.

4. **Draft an assignment** if the owner is clear; apply it only with separate named owner authorization.

5. **Draft triage notes** if needed; post them only with separate named owner authorization.

## 5. Bulk Operations

For batch operations, combine API calls with shell scripting:

**With gh:**

Bulk issue closure is an external effect. The following is an **OWNER-AUTHORIZED EXAMPLE ONLY** for a separately authorized exact repository, label, and set of issues; Hermes MUST draft it and MUST NOT execute it by default.

```bash
# OWNER-AUTHORIZED ONLY; do not execute as a default Hermes action.
# Close all issues with a specific label
gh issue list --label "wontfix" --json number --jq '.[].number' | \
  xargs -I {} gh issue close {} --reason "not planned"
```

> REST fallback omitted: use the approved `gh` route. If it is unavailable, STOP and request an owner-approved secret-safe wrapper.

## Quick Reference Table

| Action | gh | approved route |
|--------|-----|----------------|
| List issues | `gh issue list` | approved route |
| View issue | `gh issue view N` | approved route |
| Create issue | `gh issue create ...` | draft/owner-authorized only |
| Add labels | `gh issue edit N --add-label ...` | draft/owner-authorized only |
| Assign | `gh issue edit N --add-assignee ...` | draft/owner-authorized only |
| Comment | `gh issue comment N --body ...` | draft/owner-authorized only |
| Close | `gh issue close N` | draft/owner-authorized only |
| Search | `gh issue list --search "..."` | approved route |
