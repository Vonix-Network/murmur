# Archive/world candidate gates

Use for a large Minecraft archive or other mutable data-tree candidate when the source is not a Git repository.

## Candidate identity

Freeze a sanitized JSON pin containing:

- immutable source path, exact expected size, and fresh source SHA-256;
- local transform root and candidate path;
- tool/version and tool digest;
- query/threshold and exact dimension scope;
- source immutability and stop conditions;
- verifier scope and required artifact/read-back gates.

Hash the canonical pin separately. Any source, query, tool, transform root, or candidate change invalidates downstream evidence.

## Mounted source/local transform

If the source is already available on a mounted path, do not automatically make a second full archive copy. First measure local capacity. If the extracted tree plus packaging/validation headroom fits, stream/extract directly from the mounted source into local scratch. Check free space throughout extraction. Remove only failed local staging; never touch the immutable source.

Inspect the actual backing device before making performance claims. Hostnames and path names do not prove NVMe. A local filesystem may still be a rotational virtual disk.

## Transform and verifier boundaries

Stop any previous mutator before starting a new transform. Run one bounded MCASelector process at a time with heap/threads compatible with actual RAM. A successful process exit produces only a candidate; it is not acceptance.

For `InhabitedTime` trimming:

- scan only terrain `region/` directories and `r.*.*.mca` files;
- do not interpret `entities/` or `poi/` files as terrain chunks;
- inspect Anvil location headers and only parse present chunk payloads;
- distinguish zero-filled unused region slots/files from nonzero malformed headers;
- count present chunks below the threshold and require zero before packaging.

If a verifier fails, classify whether the failure is stale/candidate mismatch, verifier scope/semantics, or a real missed deletion. Fix verifier semantics and rerun on the same quiescent candidate before performing another mutation. Never package or publish a candidate with unresolved below-threshold present chunks.

## Final gates

After the verifier passes:

1. create a new archive without modifying the original;
2. compute a fresh candidate SHA-256 and sidecar;
3. run a complete archive reader/structure pass;
4. transfer the candidate to private storage/MNT;
5. read back exact size, digest, sidecar, and structural evidence;
6. only then perform separately authorized publication, DNS, or messaging effects.

Worker prose, watcher exit, process state, source presence, equal sizes alone, and a prior candidate's evidence are not acceptance.
