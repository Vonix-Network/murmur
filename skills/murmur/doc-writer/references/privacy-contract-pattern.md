<!-- part of the murmur merged skill 'doc-writer' (cluster OC6); extracted verbatim from the merged body for on-demand loading -->

## Privacy contract pattern

Start with the narrow bridge: e.g. `tenant-scoped queue candidate -> fresh scrub -> residue scan -> generalization -> normalized dedup -> curator/owner-authorized write -> transaction/read-back`. Explicitly deny raw home scans, unrestricted cross-tenant reads, secret retrieval, and model-based privacy decisions. Treat purge as a separately observable lifecycle step, not an assumed side effect of process exit.
