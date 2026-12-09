# Onboarding Wizard Polish Checklist

Polished in commit `7e7d469`. Use this as a reference for future wizard/stepper QA passes.

## Wizard steps (current shape)

| Step | Title | Key fields |
|------|-------|------------|
| 1 | Welcome | Read-only intro |
| 2 | Organization Profile | Name, display name |
| 3 | Connect Your Server | Bot token (MaskedTokenField, write-only), server address (IP:port), server name |
| 4 | Configure Agents | Trust tier selector (Observe/Propose/Act) + agent cards with enable/disable |
| 5 | Done | Completion summary |

## Polish decisions (reusable patterns)

### Step 3 — Server address
- Placeholder: `play.ashfall.gg:25565`
- Helper text: "IP or hostname, optionally with :port"
- Reason: users didn't know whether to include port

### Step 4 — Trust tiers
- Each tier selection shows a dynamic one-line description:
  - Observe: "Agents monitor and report only — no automatic actions."
  - Propose: "Agents suggest actions for your approval before executing."
  - Act: "Agents take action autonomously within their configured scope."

### Step 4 — Agent cards
- Each card shows a one-line role description (Typography caption)
- Orchestrator: 🔒 LockRoundedIcon + Tooltip "Always active — cannot be disabled" (replaces Switch)
- Disabled agents: `opacity: 0.55` with `transition: 'opacity 0.15s ease'`

### Step 5 — Done state
- Stepper icon overridden to green checkmark (not orange "5")
- Copy says "Head to the console to see it in action." (no "open chat" without a chat button)

### MaskedTokenField
- Helper text: "Stored with envelope encryption" (not "KEK")
- Decorative success icon: `aria-hidden="true"`
