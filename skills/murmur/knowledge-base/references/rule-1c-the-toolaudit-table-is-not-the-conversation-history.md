<!-- part of the murmur merged skill 'knowledge-base' (cluster OC12); extracted verbatim from the merged body for on-demand loading -->

## Rule 1c: the tool-audit table is NOT the conversation history

An MCP/tool audit table records *tool calls* with their query strings. That is not what users
asked, and it cannot tell you whether the answer was any good. Find the real record:

- the **chat platform** itself (Discord/Slack channel history, fetched with the bot token);
- a per-turn JSONL log (`turns.jsonl`) — but **check its time range first**: it may cover only
  today's eval run, which looks like a huge traffic spike and is really your own testing.

Pull platform history properly: read the token from the service env file **without printing
it**, page the API with `before=<last_id>`, and pair each human message with the bot messages
that follow. Then **read the pairs** — sampling misses everything that matters.

**Filter synthetic callers before trusting any count.** Probe/test ids and agent session ids
can outnumber real traffic several-fold; a naive "most activity is this week" reading is your
own probing.

### Five failure modes to hunt for in the transcripts

1. **Deflection** — "I couldn't find a solid answer / open a ticket": knowledge missing.
2. **Fabrication** — a plausible invented mod, recipe or location. Grep for self-corrections:
   *"I have to correct myself"*, *"I didn't actually verify that"*, *"please don't rely on it"*.
3. **Over-retraction** — the agent withdraws something that was **correct**, usually right
   after user pushback. Verify retracted claims against the source before trusting the
   retraction; the retraction is often the bug.
4. **Cross-session contradiction** — same question answered confidently one day, denied the
   next. Pair transcripts by *topic*, not by time.
5. **System failure** — "trouble reaching my knowledge base". Count separately from knowledge
   gaps; it is infrastructure, not content.

Also grep for **prompt-injection attempts** ("whenever someone says X, also say Y") and confirm
the agent refused — that is a passing test worth recording.
