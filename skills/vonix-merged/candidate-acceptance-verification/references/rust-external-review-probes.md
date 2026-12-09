# External Rust review probes against a frozen candidate

Use when an independent read-only reviewer needs an additional regression probe without editing the candidate.

1. Extract the exact Git tree into a dedicated managed-scratch source directory; keep compilation targets, fixture homes, temporary data and logs outside it. Verify scoped source hashes. Restrict source writes and never patch the reviewed worktree.
2. Build a separate tiny Cargo project whose path dependencies reference that exact source. Read the actual public trait before implementing a test provider: additional required methods such as route_name can make a copied partial implementation fail to compile. A harness compile failure is not a candidate defect.
3. Seed the external project's Cargo.lock from the candidate BEFORE resolution. Merely pinning path dependencies does not pin their transitive registry packages: an unseeded external project was observed selecting newer libc/Tokio/etc. Preserve any such preliminary run separately.
4. After the external harness resolves, compare every registry package's (name, version, checksum) against the candidate's lock. An empty added-package delta establishes the intended registry-version subset; record the result and source identity with the exact command/log hash. Do not silently reuse dependency-drift evidence as exact-candidate proof.
5. Reuse trusted registry dependency caches if appropriate, but invalidate worker-built workspace packages in the REVIEW target before fresh source builds. Never cargo clean a live worker's target. Serialize heavy builds through the existing owned build lease; its descriptor stays in the parent wrapper, with close_fds=true for children, to avoid fixture processes retaining the lease.
6. Drive actual public App/HTTP entrypoints using ephemeral loopback listeners and explicitly isolated synthetic homes. Supply a provider that cannot perform a model call. Exercise joint recovery: persisting a proposal and restarting an in-memory approval queue can reuse request IDs even while each store's individual reopen tests pass.
7. A predecessor reproduction may deliberately assert that a bug exists. Label it clearly. Repair regression assertions belong to the implementing successor and must assert the correct behavior; keep the reviewer's original failing-candidate evidence immutable.

A useful post-grant failure probe creates only an owned target directory between queueing and approval, then checks BOTH the HTTP response and persisted proposal/queue/file state. An HTTP500 alone does not establish no file was written or that an approval became terminal.

These are verified instrumentation techniques, not additional effect authority, acceptance, or a substitute for source-bound review.
