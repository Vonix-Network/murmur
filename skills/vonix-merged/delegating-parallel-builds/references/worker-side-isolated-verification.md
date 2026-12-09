# Worker-side isolated verification — proving your module compiles without editing parent-owned files

The counterpart to `wave-0-shim-commit.md` (which is the PARENT's view). This is
the WORKER's problem: your STOP-AT says "your module compiles clean against the
workspace deps," but the contract also says **do NOT edit `Cargo.toml`, `lib.rs`,
`main.rs`, or `mod.rs`** — the parent wires those. So how do you actually run
`cargo check` on a module that isn't declared anywhere in the module tree?

A file that no `pub mod` points at is never compiled. `cargo check` will happily
pass while your file is full of type errors, because it was never included. A green
build that didn't compile your code is a false pass — the single worst failure mode
for a worker whose deliverable is "syntactically valid Rust."

## The maneuver: temporary-wire → verify → restore to identical bytes

1. **Snapshot the parent file's exact bytes first.**
   ```bash
   cp src/lib.rs /tmp/lib.rs.orig && md5sum src/lib.rs
   ```
   Record the hash. This is your proof-of-restoration at the end.

2. **Temporarily uncomment ONLY your module's declaration.** The parent typically
   ships `lib.rs` with each worker's line pre-commented:
   ```rust
   // pub mod auth;   // Worker 2: agent-token middleware / extractor
   ```
   Uncomment just yours (`patch` old→new on that one line). Touch nothing else.

3. **Run the real check against workspace deps.**
   ```bash
   cargo check --lib 2>&1 | tail -40
   cargo test --lib <your_module>::   # if you added unit tests
   ```
   This uses the manifest edition (2021) and the true dep graph — the ONLY
   authoritative signal. It overrides the write_file inline linter, which defaults
   to Rust edition 2015 and false-flags `async fn` + unresolved `pub mod` (same
   artifact documented in `wave-0-shim-commit.md` gotcha #2). Do not chase red
   inline-lint; trust green `cargo check`.

4. **Restore the parent file to byte-identical state and PROVE it.**
   ```bash
   cp /tmp/lib.rs.orig src/lib.rs && md5sum src/lib.rs
   # hash MUST equal the snapshot from step 1
   ```
   Net change to the parent file: zero bytes. You verified without violating file
   ownership. State this explicitly in your WORKER-N-NOTES.md ("temporarily
   uncommented `pub mod X;`, ran cargo, restored — md5 unchanged").

## Why not just eyeball it / use rustc parse-only

- `rustc -Zparse-only` is **nightly-only** — not available on a stable toolchain.
  Parse-only also only catches syntax, not type/trait errors (e.g. a wrong
  `FromRequestParts` signature parses fine and fails to compile).
- A scratch crate that `include!`s your file drifts from the real dep versions and
  edition. The in-tree `cargo check` against the actual workspace is the only check
  that matches your STOP-AT wording ("against the workspace deps").

## axum 0.7 extractor gotcha (surfaced same session)

axum 0.7 still defines `FromRequestParts` / `FromRequest` with `#[async_trait]`
(it depends on the `async-trait` crate; `axum-core` 0.4 has `#[async_trait]` on the
trait). A native `async fn from_request_parts` in your `impl` block fails to compile.
You must annotate the impl:

```rust
#[axum::async_trait]        // axum re-exports it: `pub use async_trait::async_trait;`
impl<S> FromRequestParts<S> for MyExtractor
where S: Send + Sync + /* your state bound */ {
    type Rejection = StatusCode;
    async fn from_request_parts(parts: &mut Parts, state: &S) -> Result<Self, Self::Rejection> { ... }
}
```

You do NOT need `async-trait` as a direct dep — use `axum::async_trait`. (axum 0.8
switched to native async-fn-in-trait and drops the attribute; check the pinned
version before copying either shape.)

## sqlx: prefer runtime query_as over the compile-checked macro in a worker

`sqlx::query!` / `query_as!` are compile-time checked and need a live `DATABASE_URL`
or a committed `.sqlx/` offline cache at BUILD time. A worker building in isolation
usually has neither, so the macro turns your "does it compile" check into "is the DB
reachable." Use the **runtime** form instead — `sqlx::query_as("SELECT ...").bind(x)
.fetch_optional(pool)` — which type-checks with zero DB access. Note this in your
notes so the parent knows the query isn't schema-verified at compile time.

## The rule

A worker's "it compiles" claim is only true if the module was actually included in a
`cargo check`. Wire it in temporarily, verify, restore to md5-identical bytes, and
say so in your notes. Never claim green on a file the compiler never saw.
