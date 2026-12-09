# Verify the bytes you emitted

Use when the deliverable is generated text that will be published or handed to another worker:
commit messages, PR bodies, release notes, delegation briefs, docs written into a candidate, or a
gate script that other agents will run.

Generated code is checked by the compiler. Generated prose is checked by nobody, so it ships with
the defects still in it.

## Three contamination classes

1. **Intruded characters in prose.** A word from another language or an unrelated token lands inside
a sentence. The file is valid, the command exits 0, and only a human reader sees it.
2. **Duplicated or dropped fragments at a line boundary.** A bullet's tail repeats, or an item
continues the previous item's sentence. Looks like a copy-paste slip; is a write-path slip.
3. **A corrupted command built by copy-then-edit.** The stray fragment lands inside a path or an
interpreter keyword instead of in a string:

   ```sh
   cat ril"$R/x.jsonl"                 # path prefix fused, prints a shell error
   except Exception OSError: continue   # two handlers fused, never raised
   cd "$d" || exit  terr                # fallback word fused, exit code unknown
   log=$R/parent.log branch_guard        # stray arg, value now has two words
   ```

   Each still runs. The failure is silent, and the output looks like worker output rather than a
   harness error.

## Check before the effect, not after

```sh
LC_ALL=C grep -nP '[^\x00-\x7F]' FILE     # non-ASCII where the file should be pure ASCII
bash -n SCRIPT                            # shell syntax before it gates anything
python3 -m py_compile SCRIPT              # python syntax
```

For a commit message: write it to a file, scan that file, commit from it with `-F`, then read the
result back with `git log -1 --format=%B <sha>`. An inline message cannot be corrected after the
push without rewriting the ref.

If a wrong message is already pushed, a successor commit that carries the correct record and names
which one is authoritative is better than rewriting history. If you must move the ref, use
`--force-with-lease=refs/heads/<branch>:<expected-old-sha>` rather than a bare force, and read the new
sha back with `ls-remote`.

## Empty stderr plus exit 0 proves nothing about the text

A writer reports bytes written, not bytes meaningful. The scan is the only check that sees what a
human will see, and it has to run on the exact bytes that will be published.

## Do not stack a cosmetic successor

If nothing consumed the bad artifact, correct it and re-push with a lease. Do not add an empty commit
whose only purpose is to restate the previous message: it does not retract the first one, and every
later reviewer has to read both.
