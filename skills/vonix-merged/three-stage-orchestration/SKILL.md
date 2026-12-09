---
name: three-stage-orchestration
description: Use for Luna→Grok→Luna workflow. Plan, advise, execute.
license: MIT
author: Oro / Vonix
version: 1.0.0
category: hermes
---

<!-- provenance: hermes-oro:hermes/three-stage-orchestration sha256:a76f2988e1495107; conversion: frontmatter-normalised (ZeroClaw Agent-Skills contract); merge seam: none; dropped frontmatter keys: category -->
# Three-Stage Orchestration: Luna → Grok → Luna

## Overview

New Hermes workflow pattern that separates planning, advisory review, and execution:

1. **Stage 1 (Plan):** GPT 5.6 Luna creates the implementation plan
2. **Stage 2 (Advise):** Grok 4.7 reviews the plan and suggests execution approach
3. **Stage 3 (Execute):** GPT 5.6 Luna implements based on both inputs

This replaces the previous SOL questions-only route with an active advisory role for Grok.

## Model Roles

| Stage | Model | Role | Provider |
|-------|-------|------|----------|
| Plan | GPT 5.6 Luna | Creates detailed implementation plan | routera_codex |
| Advise | Grok 4.7 | Reviews plan, suggests execution strategy, identifies risks | g0i_openai or closerouter_openai |
| Execute | GPT 5.6 Luna | Implements the plan with advisory context | routera_codex |

## When to Use

Use this pattern for:
- Complex multi-step implementations requiring careful planning
- Work where execution strategy matters as much as the plan itself
- Tasks benefiting from cross-model perspective (Luna's precision + Grok's strategic insight)

## Workflow

```text
owner request
→ Luna creates bounded plan with clear acceptance criteria
→ Grok 4.7 reviews plan: suggests execution approach, flags risks, proposes optimizations
→ Luna executes with both plan and advisory context
→ Independent verification (Terra route for R3+)
→ Owner effect authority (separate from acceptance)
```

## Delegation Pattern

When delegating work using this pattern:

1. **Initial dispatch to Luna:**
   ```
   Goal: Create implementation plan for [task]
   Context: [requirements, constraints, current state]
   Output: Bounded plan with phases, acceptance criteria, risk assessment
   ```

2. **Advisory review by Grok 4.7:**
   ```
   Goal: Review plan and suggest execution strategy
   Context: [Luna's plan, project state, known pitfalls]
   Output: Execution recommendations, risk mitigation, optimization suggestions
   ```

3. **Execution by Luna:**
   ```
   Goal: Implement according to plan with advisory guidance
   Context: [original plan, Grok's recommendations, live state]
   Output: Working artifact with evidence
   ```

## Risk Routing

- **R0-R2:** May skip Grok advisory stage for simple tasks
- **R3+:** Always use full three-stage pattern
- **R4:** Requires independent Terra verification after Luna execution

## Evidence Chain

Each stage must produce verifiable artifacts:
- Stage 1: Plan document with phases and acceptance criteria
- Stage 2: Advisory review with specific recommendations
- Stage 3: Implementation with tool output evidence

The final acceptance requires all three artifacts plus independent verification (for R3+).

## Configuration Notes

- Grok 4.7 availability depends on provider configuration
- Current providers: `g0i_openai` (grok-4.6), `closerouter_openai` (grok-4.6)
- Grok 4.7 model name may vary by provider (check provider docs)
- Fallback: If Grok unavailable, use Grok 4.6 or escalate to owner

## Migration from SOL

SOL was questions-only advisory. Grok 4.7 replaces it with:
- Active execution strategy suggestions
- Risk identification before implementation
- Cross-model perspective on approach

Unlike SOL, Grok 4.7 produces actionable recommendations, not just clarifying questions.
