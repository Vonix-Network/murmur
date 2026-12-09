<!-- part of the murmur merged skill 'multi-agent-router' (cluster OC13); extracted verbatim from the merged body for on-demand loading -->

## Use fan-out when

- the user explicitly says `$ultracode`, swarm, fleet, parallel agents, or fan out;
- work has genuinely disjoint ownership and the wall-clock gain is real;
- independent read-only coverage is more valuable than one sequential pass.
