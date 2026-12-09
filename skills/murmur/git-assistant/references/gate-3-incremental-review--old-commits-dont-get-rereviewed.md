<!-- part of the murmur merged skill 'git-assistant' (cluster OC4); extracted verbatim from the merged body for on-demand loading -->

## Gate 3: incremental review — old commits don't get re-reviewed

CodeRabbit's reply often includes:
> Note: CodeRabbit is an incremental review system and does not re-review already reviewed commits. This command is applicable only when automatic reviews are paused.

When the first auto-review was skipped due to a gate, CodeRabbit may still consider the commits "already reviewed" (i.e. "I saw them and decided not to review"). Subsequent `@coderabbitai review` triggers will pass-through.

**Force a full review with `@coderabbitai full review`** (the word `full` is significant). This re-reviews from scratch, ignoring the incremental cache.

If `full review` ALSO returns "finished" with no artifacts, you're hitting Gate 2 (credit exhaustion). Stop guessing — check the first comment for the warning.
