# CodeRabbit OSS slot and split-PR pacing

Use after `references/coderabbit-whole-source-review.md` when the owner authorizes a split because a one-go PR exceeded the 100-file cap.

## Public-repo slot

A `.coderabbit.yaml` footer can show `Plan: Pro Plus` while a **public** repo still has **1 included OSS review**:

- `You've used all 1 included review currently available under your plan`
- `You've used all free OSS reviews`
- `Next review available in: N minutes`

IF the first `coderabbitai[bot]` issue comment contains those markers, THEN do not open more PRs and do not re-comment. Report the exact window and wait, or stop for billing.

## Do not open the split batch at once

Opening three ≤100-file PRs together spends the one slot on whichever PR the bot starts first. The others stay rate-limited.

IF splitting, THEN:

1. Open **one** PR.
2. Wait until `reviews>0` or `inline>0` (Walkthrough / `Actionable comments posted`).
3. Only then open the next PR after the stated window.

`Full review triggered` + `Currently processing` is in-flight, not done.

## Observed 2026-08-16 (`Vonix-Network/VonixGuardian`)

- PR #3 (273 reviewable): skipped — 100-file cap
- PR #4 / #6 (93 / 97): rate-limited — 1 OSS slot
- PR #5 (82): real review — 1 review + 19 inline comments

Retry only PRs that still have `reviews=0` and `inline=0`. Do not re-trigger a PR that already has artifacts.
