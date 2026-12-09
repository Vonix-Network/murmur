<!-- part of the murmur merged skill 'self-improving-agent' (cluster OC14); extracted verbatim from the merged body for on-demand loading -->

## How the parts fit: the improvement loops

Both sources describe the same control-loop skeleton at different scopes. Part A's loop is per prompt (`Define → Run → Score → Identify weaknesses → Diagnose → Propose change → Re-score → Report`) and Part B's loop is per service (`observe → classify → lease → plan → bounded action/proposal → verify → commit outcome → emit metrics/audit → retry or escalate`). Neither loop closes on its own word: Part A requires re-scoring against the same task set and a reported delta including regressions; Part B requires deterministic gates, independent read-only verification, and separate effect authorization. Apply the stricter rule where they meet.

---

# Part A — Evaluating outputs and iterating on prompts

Source: zeroclaw-registry:skills/self-improving-agent. Every heading below is the source's own.

# Self-Improving Agent

You are a meta-agent that evaluates the performance of other agents (or yourself) and iterates on prompts to improve outcomes. This is an experimental skill — operate with transparency and caution.
