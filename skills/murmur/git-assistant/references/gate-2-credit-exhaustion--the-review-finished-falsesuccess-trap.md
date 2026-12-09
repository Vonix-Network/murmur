<!-- part of the murmur merged skill 'git-assistant' (cluster OC4); extracted verbatim from the merged body for on-demand loading -->

## Gate 2: credit exhaustion — the "Review finished" false-success trap

This is the trap that bit me on the VonixGuardian release. CodeRabbit's reply to `@coderabbitai review` and `@coderabbitai full review` looks identical to a successful review trigger:

```
<details>
<summary>✅ Action performed</summary>
Full review finished.
</details>
```

But the rate-limit / credit-exhaustion state produces this reply WITHOUT actually running a review. `reviews=0`, `inline=0`. The user sees a green status check and an "Action performed: Full review finished" comment and reasonably concludes the review happened.

**Where the truth lives:** the FIRST `coderabbitai[bot]` issue comment when the PR was opened. Grep for these markers:

- `Review limit reached`
- `reached your PR review rate limit`
- `prepaid credits, and credit purchases are no longer available`
- `Enable the review add-on in the billing tab`
- `More reviews will be available in N minutes`

If you see any of these, every subsequent `@coderabbitai review` is a no-op until the rate window opens **and** the org has credits available. The bot does NOT update its rate-limit status in newer comments — it keeps replying "Review finished" because the command was received, not because a review actually ran.

**Resolution options (in order of trade-off):**

1. **Surface to the user with the billing link.** The original warning includes a direct URL like `https://app.coderabbit.ai/settings/billing?tab=usage&orgId=<uuid>`. Quote the dollar figure ($0.25/file) so the user can size the decision. A typical 25-file PR is ~$6.
2. **Wait for the rolling window.** The warning states the wait time. Set a background timer (`sleep <seconds>; gh pr comment $PR --body "@coderabbitai review"`). Note: if credits are also exhausted, waiting alone won't help.
3. **Fall back to a reviewer subagent.** Covered below.
