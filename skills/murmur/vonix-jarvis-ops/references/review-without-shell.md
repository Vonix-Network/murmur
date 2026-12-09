# Peer-CLI reviews when the host blocks execution

Use when an external reviewer (`codex exec`, peer CLIs) must review code but cannot run commands —
process creation is rejected by sandbox/approval policy, so `git`, `python`, `node`, `curl` and even
file reads through a shell all fail.

## Do not spend turns on sandbox flags

Read-only, `workspace-write`, `-c approval_policy="never"`, `--dangerously-bypass-approvals-and-sandbox`
were each tried here and each still returned `Rejected(... ) blocked by policy` for process creation.
One attempt is enough to establish it; after that, switch to an evidence pack.

## Evidence pack (parent gathers, reviewer reasons)

Write the brief to a file, then append the evidence to the *same* prompt instead of asking the model
to collect it:

1. git head + `git status --short`
2. file inventory with line counts (exclude `.cache`, `__pycache__`)
3. `python -m py_compile` for every module; `node --check` for every shipped JS file
4. the project's own live gate script output (here `tools/verify-plugin.py`) verbatim
5. per-file def/route/class outline (`grep -nE "^(def |class |@router\.|  function )"`)
6. full text of the files that matter most

Then state plainly in the prompt: *you cannot run commands on this host; the above is observed
fact gathered by a trusted parent; if you cannot write the plan file, print the complete plan in your
final message.* The reviewer still produces a real review — it just reasons over evidence instead of
executing.

## Capture the deliverable

- The file write will likely also be refused (`writing is blocked by read-only sandbox`). Treat the
  final stdout message as the candidate: extract from the first plan heading to the trailing
  `tokens used` marker, write it to the intended path yourself, and prepend a provenance header
  (model, flags, git revision, that the host blocked execution and the parent gathered evidence).
- Record the sha256 of the saved file and quote it in the report; label the content a candidate, not
  accepted design — the reviewer's claims still need independent verification.

## What such reviews are actually good for

They reliably find *design and semantics* defects from source reading: credential-source precedence,
missing 404/400 mapping, unbounded or silently truncated reads, protocol-framing assumptions
(LF-only SSE parsers), stale-response races in UI fetches, cross-profile data access. They cannot
verify runtime behaviour, so anything involving live state stays the parent's gate.

## Then act on it immediately

Triage the report into "fixed + verified now" and "needs an owner decision", and say which is which.
The cheap high-value fixes (precedence, status codes, framing, guards, visible truncation labels) are
worth landing in the same session; ambiguous product gaps become questions for the owner.
