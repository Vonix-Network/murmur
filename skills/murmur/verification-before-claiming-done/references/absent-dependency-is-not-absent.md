# "Not in the repo" is not "not on the host"

## The failure

A candidate's test suite sat behind `#[ignore]` because it needed an external
engine (`cli/genoffice.cjs` + `native/xlsx-sidecar`). I searched the worktree and
the integration tree, found nothing, and reported the feature **undeliverable**
and the tests **ungateable** — twice, confidently.

Both were wrong. The engine was at `/home/vibegonex/.zeon/office-engine` (56 MB),
referenced by env var by design, with the live systemd unit already setting it.
The ignored gates then passed 10/10, and a live import/export produced a valid
12-entry OOXML package. Two reports had to be retracted.

## Rule

Before declaring a dependency missing, absent, or ungateable, exhaust the host:

1. **Read the live unit's environment first.** `tr '\0' '\n' < /proc/<pid>/environ`
   or `systemctl show <unit> -p Environment`. The producer usually names the exact
   path it uses. This is the single highest-yield check and it takes one command.
2. **Search the host filesystem**, not just the repo: `find / -maxdepth 6 -name '<artifact>'`,
   and the obvious install roots (`~/.<app>/`, `/opt`, `/srv`, tool dirs).
3. **Read the gate's own doc comment.** A file that says a dependency is
   *"vendored at a path this candidate does not own"* is telling you it exists.
   Prose like that is a pointer, not an excuse.
4. **A skipped test is not a failed test.** Distinguish "cannot pass here" from
   "cannot pass anywhere" — and prefer running it with the real dependency over
   reasoning about why it might not.

## Why this generalises

`#[ignore]`/skip guards plus an env-var dependency is the standard shape for any
vendored engine, sidecar, licence-gated tool, or big binary blob. The repo is
routinely the wrong search space: the dependency is deliberately outside the
repo, which is precisely why the test is gated rather than deleted. Treat the
env var *name* as the search key and the live process env as the ground truth.

## Counting pitfall (same incident)

`grep -c 'ignore'` over-counted ignored tests because the **string appears in
test bodies and doc comments**. Count `grep -cE '\#\[(tokio::)?test\]'` against
`grep -cE '\#\[ignore|ignore = '` per file, and dedupe the file list — a naive
`find` can list the same file twice and double the total.
