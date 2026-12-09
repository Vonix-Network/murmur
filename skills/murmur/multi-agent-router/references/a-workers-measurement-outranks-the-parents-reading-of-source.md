<!-- part of the murmur merged skill 'multi-agent-router' (cluster OC13); extracted verbatim from the merged body for on-demand loading -->

## A worker's measurement outranks the parent's reading of source

A parent who has not run the deployed process is quoting a default, not a fact. Two figures
diverge constantly: the value in a config default and the value the live process enforces (a
rate limit read from source said 600/60s; the running service reported 10000/10000s, and a
`Retry-After` of 960 agreed with the live one). When a worker reports a measurement that
contradicts a figure in your brief, **adopt the measurement, say in the report that the brief
was wrong, and re-derive anything that depended on it** — do not restate the original figure
because it came from you or from a code read.

The same applies to your diagnosis of a defect. A parent's mechanism claim ("the client
mishandles the server's 409") can be disproved by a worker that instruments the real path
("the client never sends the request — an early `if (busy) return;` drops it first"). Both
sentences describe the same symptom and lead to different fixes; the one backed by an
observation of the running system wins.

Where this bites hardest is the report: attributing a failure to the wrong layer sends the next
worker to repair working code while the real fault stays. State the layer you verified and the
layer you inferred, separately.
