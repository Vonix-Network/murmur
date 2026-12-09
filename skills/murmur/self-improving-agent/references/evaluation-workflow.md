<!-- part of the murmur merged skill 'self-improving-agent' (cluster OC14); extracted verbatim from the merged body for on-demand loading -->

## Evaluation Workflow

1. **Define the task and criteria.** Before evaluating, establish:
   - **Task:** What was the agent asked to do?
   - **Expected output:** What does a correct/good output look like?
   - **Scoring criteria:** How will quality be measured? (see Scoring Framework below)
2. **Run the agent.** Execute the agent's prompt against the task. Capture the full output.
3. **Score the output.** Rate each criterion on a 1-5 scale with written justification.
4. **Identify weaknesses.** Find the lowest-scoring criteria. Analyze the output to determine what caused the low score.
5. **Diagnose root cause.** Determine whether the issue is:
   - **Prompt gap:** The prompt doesn't instruct the agent to do what's needed.
   - **Prompt ambiguity:** The prompt is unclear, causing the agent to misinterpret.
   - **Prompt conflict:** Two instructions contradict each other.
   - **Capability limit:** The task requires something the agent/model cannot do.
   - **Context gap:** The agent lacked information it needed (not a prompt issue).
