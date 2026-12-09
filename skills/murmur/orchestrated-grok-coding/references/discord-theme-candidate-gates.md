# Discord theme candidate gates

Use this reference for public BetterDiscord/Vencord CSS theme fixes delegated to Grok or another candidate worker. It records reusable lessons for source-only packaging and visual acceptance.

## Candidate packaging

1. Preserve the requested source commit and keep the implementation worktree separate from the submission worktree.
2. Freeze the worker's source candidate before independent review. Treat worker reports, commits, and logs as evidence to inspect, not as the final source tree.
3. Create a fresh source-only worktree from the pinned base and apply only the allow-listed theme files. Keep worker prompts, evidence logs, result JSON, and temporary verifier files outside the submission tree unless intentionally part of the repository.
4. Before any final cleanup, capture branch, `HEAD`, base ancestry, complete status path set, staged/unstaged state, and per-file SHA-256 values. Any change after that snapshot creates a successor candidate identity.
5. Do not use broad destructive reset/clean commands on a worktree that may contain worker or owner changes. If reconstruction is needed, create another fresh worktree from the base instead of resetting in place. A timed-out or blocked reset is not a candidate defect; stop, inspect, preserve the original, and retry only after explicit authority.

## CSS and import gates

Run these gates independently of the worker:

- Parse every edited CSS file with an installed CSS parser/formatter and run a lightweight brace/parenthesis balance check.
- Remove CSS comments before analyzing active rules/imports. A documentation example such as `url(...)`, `...`, or a commented optional addon is not an active import.
- Resolve active relative imports against the importing file's directory. Check hosted/Pages URLs separately; a local relative import can make checkout testing work while the eventual published remote file remains unavailable until publication.
- Preserve existing CRLF/LF and encoding conventions. `git diff --check` treats CRLF as trailing whitespace in some configurations; use `git -c core.whitespace=cr-at-eol diff --check` plus a separate scan for actual added whitespace. Do not normalize an entire release wrapper just to satisfy the default whitespace check.
- Verify optional addons remain commented unless enabling them is part of the request.

## Page-by-page semantic matrix

Inspect the candidate source and, when possible, the rendered client for:

| Surface | Required review |
| --- | --- |
| Home/Friends | Header, toolbar, tabs, search, Add Friend, People list, Now Playing remain in page flow. |
| DM list / Message Requests | Request row and parent channel row remain in the private-channel list; no viewport-fixed offsets/transforms. |
| Guild text | Channel header and toolbar remain aligned; Friends fixes must not flatten ordinary chat overlays. |
| Forum/announcement | Page header and content remain in their local container. |
| Voice/PIP | Voice/PIP overlays retain their own layer behavior; do not globally reset every absolute/fixed element. |
| Members | Height is contained to the chat column rather than an accidental viewport height. |
| Profiles/popouts | Message/Accept/Add Friend relationship controls stay inside their profile surface. |
| Settings/shop/discover | Containment selectors do not swallow modal or store overlays. |
| Light/dark | Layout fixes work without replacing color tokens. |
| Narrow windows | Header wrapping and secondary columns remain usable without horizontal overflow. |
| Reduced motion/focus | Motion can be disabled and focus-visible controls remain visible/usable. |

Prefer stable semantic selectors (`href`, `role`, `data-*`) over Discord's rotating hashed suffixes. Hashed selectors may be fallbacks, but document the Discord-version assumption and inspect their blast radius.

## Specificity and regression checks

A compatibility layer loaded last can override the offending rule, but broad selectors with `!important` can create new regressions. For every containment rule, ask:

- Is the selector scoped to the intended page root, or can it match ordinary guild chat, dialogs, search, or PIP?
- Does it reset only the offending offsets, or does it change display, flex sizing, height, overflow, or stacking for unrelated children?
- Does a selector that matches `[class*="container_"]`, `[class*="channel_"]`, or `[role="dialog"]` also match surfaces that must stay overlay/fixed?
- Does the rule run after all remote imports in every active subtheme path?
- Are `:has()` selectors supported by the target desktop client and bounded enough to avoid expensive/global matching?

Static source checks must explicitly test negative cases: ordinary guild chat still retains its intended overlay behavior; search/quick-switcher/PIP are not unintentionally flattened; a normal DM row is not repositioned; and optional addons are not enabled.

## Visual acceptance boundary

Static evidence and live visual acceptance are separate gates. The following do not prove the theme renders correctly:

- browser access to Discord's login page;
- source grep or a CSS parser pass;
- a worker's screenshot claim without readable candidate-bound image files;
- a successful worker exit or candidate result JSON;
- a rule-count check showing no `position: fixed` in one new file.

If no compatible BetterDiscord/Vencord desktop client/profile is available, report `PASS_STATIC_BLOCKED_VISUAL` for a static-only candidate or `BLOCKED` when the request requires visual acceptance. Never call it release-ready. The maintainer must test a disposable profile and capture at least Home/Friends, Message Requests/DM list, guild text, forum/announcement, voice/PIP, profile actions, settings, light/dark, and narrow-window states.

## PR submission packet

The PR draft should include:

- exact repository, source commit, candidate branch/worktree, and candidate digest;
- source-only changed paths, excluding worker evidence unless intentionally requested;
- the observed defect and why the existing CSS caused it;
- the page/state matrix and semantic-selector assumptions;
- independent static gate commands/results;
- actual screenshot/runtime evidence or an explicit visual blocker;
- residual Discord hash/version risks;
- owner/maintainer actions and explicit no-push/no-PR status.

Acceptance never authorizes pushing, opening, publishing, merging, or upstream deployment.

## Reusable failure lessons

- A first independent import parser that flags `...` inside a documentation example is a verifier bug; strip comments and exclude ellipsis placeholders before classifying imports.
- CRLF line endings can make a correct patch appear to fail `git diff --check`; distinguish CR-at-EOL from genuine whitespace defects and preserve the repository convention.
- A staged submission worktree can drift from its source candidate through line-ending conversion or partial patches. Rebuild from a fresh pinned worktree rather than trusting a mixed staged/unstaged state.
- A timed-out or blocked destructive reconstruction is not evidence that the source candidate is invalid. Stop, inspect, preserve the original candidate, and obtain authority before any reset/clean/rebuild attempt.
