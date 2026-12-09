<!-- part of the murmur merged skill 'git-assistant' (cluster OC4); extracted verbatim from the merged body for on-demand loading -->

## Gate 1: non-default base branch

**Trigger:** PR's base branch is not the repo's default branch.

**Symptom:** First bot comment contains the line:
> ⚠️ **Review skipped**: Auto reviews are disabled on base/target branches other than the default branch.

The status check still goes ✅ SUCCESS. PR looks reviewed. It isn't.

**Why this happens in practice:** PRs against tag-snapshot baselines (review the v0.1.0 → v1.0.0-rc1 delta against a `baseline-v0.1.0` branch), or PRs into release/ branches for staged work.

**Fix:** push a `.coderabbit.yaml` to the **base** branch (CodeRabbit reads config from base, not head):

```yaml
language: en-US
early_access: false
reviews:
  profile: chill              # 'chill' = less noisy, 'assertive' = more findings
  request_changes_workflow: false
  high_level_summary: true
  poem: false                  # turn this on if you want it
  review_status: true
  collapse_walkthrough: false
  auto_review:
    enabled: true
    drafts: false
    base_branches:
      - main
      - master
      - develop
      - "release/.*"
      - "baseline-.*"
chat:
  auto_reply: true
```

Then trigger: `gh pr comment $PR --body "@coderabbitai review"` and wait ~2-5 minutes.
