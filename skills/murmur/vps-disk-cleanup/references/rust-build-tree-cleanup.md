# Rust build-tree cleanup

Use this reference when a disk audit finds large Cargo/Rust output under a live or previously deployed workspace.

## 1. Inventory at target-child granularity

Do not start with `rm -rf <repo>/target`. Enumerate the actual children that can have different runtime and retention roles:

```bash
find <repo> -type d \( -name target -o -name target-verify \) -prune -print
for path in <literal-candidate-paths>; do
  du -x -B1 -s -- "$path"
  stat -c '%y %n' "$path"
done
```

For Rust projects, record `target/debug`, `target/release`, `target-verify`, nested crate targets, and any test-scratch target separately. A `*-target` cache outside the checkout is a candidate only when its contents are demonstrably Cargo output (`debug/`, `release/`, `deps/`, or `incremental/`) and its owner/evidence role is known.

## 2. Resolve runtime and fallback identity

Inspect both service managers; do not inspect only active units:

```bash
systemctl show <unit> -p ActiveState -p MainPID -p WorkingDirectory -p ExecStart
systemctl --user show <unit> -p ActiveState -p MainPID -p WorkingDirectory -p ExecStart
grep -RIl -- '<absolute-candidate-path>' \
  /etc/systemd/system /etc/systemd/user ~/.config/systemd/user 2>/dev/null
```

Treat an exact `ExecStart` path as retained even when its unit is inactive: the path may be a manual-start or rollback fallback. If the unit points to `target/release/app`, preserve that release path while independently evaluating `target/debug` or `target-verify`. A repository-root `WorkingDirectory` is not proof that every nested target is live; verify process cwd/cmdline, executable, open descriptors, scheduled jobs, and exact config references for each child.

## 3. Classify hotness and references

A candidate is not ready for deletion when any of these is true:

- a `cargo`, `rustc`, test runner, or deployment process has cwd/cmdline/open files under it;
- a recent file exists in the candidate or a related active build is using the same workspace/cache;
- a systemd, scheduler, launcher, or runtime config names the exact path;
- the candidate contains a retained release/fallback executable or evidence needed for rollback;
- ownership, project identity, or the distinction between build output and evidence is unresolved.

Use a bounded recent-file probe and process readback immediately before mutation:

```bash
find <candidate> -xdev -type f -mmin -720 -print -quit
pgrep -a -f '(^|/)(cargo|rustc)( |$)|gradle|runClient'
# Inspect /proc/*/cwd, /proc/*/exe, cmdline, and fd symlinks for the literal path.
lsof -nP +D <candidate> 2>/dev/null
```

A dirty source checkout does not protect unrelated generated output, but source, untracked files, runtime data, and evidence must remain untouched. A current build in a sibling or related scratch tree protects that related tree even if no process currently has an open handle to one target directory.

## 4. Freeze and execute a literal allowlist

After classification, write one TSV or JSON row per approved path containing the absolute path, expected byte count, mtime, disposition, and evidence reason. Hash the allowlist. Before deletion, recheck every row in one fresh pass:

- path exists, is a directory, and is not a symlink or changed parent;
- current `du -x -B1 -s` equals the pinned expected bytes;
- no process/open-file/scheduler/systemd reference appeared;
- hotness and protected-release checks still pass.

If any row fails, preserve the predecessor packet, remove only that row in a successor allowlist, and rerun the gates. Never edit an in-flight allowlist or compensate by deleting a sibling.

Execute only literal paths from the successor allowlist. Avoid wildcard deletion and never reconstruct paths from a label such as `all target dirs` at effect time. Keep the deleting process cwd in the evidence workspace rather than inside a target tree.

## 5. Verify the effect

Read back every approved path as `ABSENT_CONFIRMED`. Re-check the retained release/fallback binary with `stat` or a hash, service state with `systemctl is-active`, and the current process set. Capture `df -P -B1 / /tmp` before and after the mutation. Report both:

- the recursive allowlist total, which describes candidate contents; and
- the measured filesystem delta, which is the authoritative reclaimed-space figure.

Label post-effect movement from active builds, workers, log rotation, and allocation rounding as concurrent drift rather than cleanup. Report exact deleted paths, exact bytes, retained runtime paths, and the protected/hot remainder.
