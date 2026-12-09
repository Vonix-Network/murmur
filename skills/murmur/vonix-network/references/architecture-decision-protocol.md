# Architecture-decision protocol with WeedMeister

When the user asks for an architecture or risk decision — change fees, enable futures, restructure strategies, swap models, expand a stack, tune position sizing — the right shape is **knob table → trade-offs → ranked paths → ONE confirm question → ship**. NOT a wall of analysis. NOT silent patching. NOT a yolo. Don't ship anything irreversible before the explicit OK.

This sits next to `tradurai-audit-playbook.md`: that one covers "audit before flipping switch X." This one covers "design a change before committing to it." Often they chain: audit first, then if PASS-WITH-CAVEATS or operator wants to adjust, run this protocol.

## When this applies

- User asks for behaviour change: "make it trade more", "tune the bot", "should I enable futures", "3x my $X ASAP", "make it less conservative", "scale this up"
- User asks for architecture change: "should we consolidate APIs", "swap the model", "move from spot to futures", "split this into two services"
- User asks about money decisions: account-size tuning, leverage caps, position limits, fee tiers, P&L targets
- Anything reversible-but-painful: schema migrations, big rewrites, dependency swaps

If the request is small and obvious (typo fix, single-knob change with clear default), just do it. The protocol is for decisions where multiple sensible answers exist and the trade-offs matter.

## The operator's explicit self-disclosure

WeedMeister has stated he is often high during deep architecture conversations and explicitly asks for **careful pacing + sanity checks before committing to large changes**. This is not a soft preference. He'd rather rethink than over-build. Lay out the design FIRST, invite him to confirm, THEN write code. Verified-only / honest-uncertainty behaviour applies — "I'm not sure" beats confident-sounding guesses.

## The five-step cadence

1. **Audit the current state.** Pull concrete numbers — count of HOLD vs trade decisions, current config values, current risk gates, current fee math, current spend. Don't speculate; read the files.
2. **Lay out the knob table.** Markdown table: Knob | Current value | Why it blocks/enables | Realistic patch. Plain English in the "why" column — what the bot literally does because of this value. The table is the surface area of the decision.
3. **Surface the viable paths.** Usually 2-3 ranked by aggressiveness or impact. Each gets a one-sentence summary, a realistic drawdown / risk estimate, and an explicit "recommended" or "not recommended on first try."
4. **Ask ONE specific confirmation question.** Open-ended is fine ("which path?") but include any hard-NO clarifications the operator might need to hear first (e.g. "are you okay losing $20-30 learning the win rate?"). Do NOT ask 4 questions in one message — pick the one that gates the decision.
5. **Ship the agreed-on changes.** After the OK arrives, do the work, run the smoke test, update the skill with what was tried + how it played out. The skill update is the most-forgotten step.

## Standing rules to surface up front (always relevant)

Before the operator picks a path, surface the hard constraints he's stated repeatedly:

- **No yolo / no fee-gate disable.** Removing the edge gate is how Tradurai blew up. Even on his explicit instruction, refuse unless the loss is bounded by the position size cap.
- **Futures leverage capped at 1× unless explicitly overridden.** Liquidation risk = Tradurai-style. 1× is fine (synthetic short, no margin amplification).
- **Process isolation > runtime filtering.** Two responsibilities with different trust levels = two processes (VeltSupport pattern, trader-vs-Hermes pattern). Never stack runtime filters in one agent to enforce a security boundary.
- **Strangler-fig > big-bang.** Introduce new clients on the unified host, leave old hosts as aliases, never break working clients.
- **Don't ask to resume pending work.** If a todo list has open items, push through them autonomously after the architecture is confirmed. Don't re-prompt.

## What "ship" looks like

After the path is confirmed:

1. **Make the change.** Edit files, restart services, run verification.
2. **Update the relevant skill** with what was decided + what the trade-offs were + how to undo. This is what makes the protocol a learning loop instead of a per-session forget.
3. **Report back briefly**: what's now true, what's still pending, what to watch for in the next 24h.

If the change is large enough to warrant a wave of subagents (multi-module build), apply `delegating-parallel-builds` after the architecture is confirmed. NEVER fan out subagents on an unconfirmed architecture — wasted budget if the operator changes his mind on the design.

## Anti-patterns (real failures from past sessions)

- **Patch first, ask later.** Even when the right answer is "obviously maker-first," writing the code before showing the trade-offs strips the operator's choice. He told you he wants the design conversation; respect that.
- **Wall of analysis with no question.** Five paragraphs of "here are all the factors" with no "pick one of these" at the end. The operator reads, can't tell what you want him to do, and disengages.
- **Asking 4 questions when 1 gates the rest.** Pick the most-load-bearing question. The others usually have defaults the operator is fine with.
- **Skipping step 5 (skill update).** If the protocol works once and isn't memorialized, the next session repeats the same conversation. The lesson belongs in the skill, not in your head.

## Worked example: the maker-first / futures conversation (2026-06-22 → 23)

- Operator: "make money, 3x to $200 ASAP."
- I (correctly): audited current state — bot was holding every signal because `risk.min_balance_usd: 100` denied at $68 equity, fee gate refused at 164bps taker breakeven, no Kelly sizing, no stops armed post-fill.
- Surfaced the knob table — 5 interacting blockers, each with current value + why it blocked + realistic patch.
- Surfaced 3 paths: smart aggressive (maker + futures + tuning), spot-only aggressive (maker + tuning), scientific test (maker only).
- ONE question: "futures more worth it? futures risky?"
- Operator answered honestly with constraints ($25-30 to futures account, 1× leverage cap), I shipped maker-first + the risk-floor tuning + the architectural confirmation that 1× leverage = same risk as spot, just bidirectional.
- Updated `krakencliagent-trader` skill with the full "Aggressive-trade tuning at sub-$100 equity" section so the next session inherits the protocol.

The conversation ran ~40 turns. Without the protocol it would have been ~10 turns of patching followed by an operator correction and a rollback. The protocol is slower in seconds but faster in commits-that-stick.
