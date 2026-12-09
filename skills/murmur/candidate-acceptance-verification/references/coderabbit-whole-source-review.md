# CodeRabbit whole-source review

Use when the owner asks CodeRabbit to review an entire local tree “in one go.”

## What CodeRabbit actually reviews

CodeRabbit reviews **PR diffs**, not a local dirty tree and not a GitHub repo tree by itself. A one-go full-source review requires the entire source in one PR **and** that PR under the file cap.

## Preconditions

1. Confirm `coderabbitai[bot]` already comments on the **target** repo. Presence on another Vonix repo is not enough.
2. Count **reviewable** files after CodeRabbit path filters (`!**/*.jar`, `!**/*.png`). Wrapper jars and PNGs are ignored.
3. IF reviewable files > 100, THEN STOP. Do not claim a one-go review. Do not split into ≤100-file PRs and call that “one go” unless the owner explicitly authorizes a split.

## Honest skip vs false-success

Verify after any trigger:

```text
reviews=$(gh api /repos/$O/$R/pulls/$N/reviews | jq length)
inline=$(gh api /repos/$O/$R/pulls/$N/comments | jq length)
```

Read the **first** `coderabbitai[bot]` issue comment. That is the truth.

| Bot text | Meaning |
|---|---|
| `Too many files` / `limit of 100` / `Action not completed` / `Review skipped: N files exceed` | Honest skip. Not a review. |
| `✅ Action performed` / `Full review finished` with `reviews=0` and `inline=0` | Credit/rate-limit false-success. Not a review. |
| Formal review + inline comments | Real review. |

`Plan: Pro Plus` in the bot footer does **not** raise the 100-file cap and does not prove credits or metered capacity. The same skip comment can also say usage credits/capacity are unavailable. Surface the billing URL from that comment.

A do-not-merge snapshot on an unrelated CodeRabbit-enabled repo is an allowed review host. The file-count and credit gates still apply.

Observed 2026-08-16: VonixGuardian PR #3 (275 added / 273 reviewable C2ME files) was skipped for the 100-file cap plus credits/capacity, despite Plan: Pro Plus.
