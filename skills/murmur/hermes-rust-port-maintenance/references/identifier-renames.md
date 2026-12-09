# Identifier renames: shims, counting, and the phases that get skipped

Depth for the rename rule in SKILL.md. Use when a product, crate set, env-var
prefix or data path is renamed across a live repository — especially when a
deployment already reads the old names.

## Count occurrences, not lines

`grep -rc` and `grep -c` count **matching lines**. A line holding the pattern
twice counts once, so the estimate comes out short, and two different greps over
the same tree produce two different "correct" numbers. Pin the definition before
quoting a figure:

```python
import subprocess, re
out = subprocess.run(['git','grep','-n','env::var','--','crates'],
                     capture_output=True, text=True).stdout.splitlines()
print('lines      :', len(out))
print('occurrences:', sum(len(re.findall(r'env::var(_os)?\(', l)) for l in out))
```

Then split the total three ways, because only the first group is migration work:

| Group | Disposition |
|---|---|
| Reads of the renamed prefix (`NEW_*`) | migrate onto the shim |
| Test / fixture keys | leave; they have no deployment twin |
| Names with no twin (`PATH`, tool vars, third-party) | leave; a shim here invents a fallback for a name that never existed |

## The shim covers environment variables, not the default data path

This asymmetry is the one that gets recorded wrongly. With an env shim in place,
ask separately whether *home* resolution consults the old directory.

- Deployment that **sets** the old path variable → covered by the env shim.
- Deployment that **relied on the default** → stranded: its state stays in
  `~/.old` while the binary looks in `~/.new`.

A config shim invites the reader to assume the data moved too. State the
asymmetry explicitly in the design record, the changelog and the commit message.

## Shim contract, each clause worth its own test

- Canonical wins when set and non-empty.
- Legacy read only when canonical is absent or empty.
- Warn **once per variable**, naming both — not once per call site. Hundreds of
  identical warnings means the real one is never read.
- **Empty canonical falls through**, deliberately: treating empty as "explicitly
  unset, do not fall back" gives one syntax two contradictory meanings and lets a
  blank `NEW_HOME=` strand a deployment whose old variable is still correct.
- Whitespace is **not** empty. A single space stays a value; trimming is the
  caller's business.

Mutation-prove the precedence: invert the order so legacy wins and require the
ordering tests to go red before restoring them.

## Prove it on the binary, not only in unit tests

Run the real binary with **only legacy variables set** and read the resolved value
out of a log line. Use a subcommand that resolves config — `--help` exits before
reading any of it and proves nothing.

```
OLD_BIND=127.0.0.1:9911 app serve
  → WARN reading the retired variable name; … canonical=NEW_BIND legacy=OLD_BIND
  → INFO listening address=127.0.0.1:9911
NEW_BIND=127.0.0.1:9922 OLD_BIND=127.0.0.1:9911 app serve
  → INFO listening address=127.0.0.1:9922        (no warning)
```

## Three commits, not one

| Commit | Contents | Why separate |
|---|---|---|
| `refactor!:` | both rename phases | behaviour-preserving bulk |
| `style:` | import re-sorts | the new names change `use` sort order, so `cargo fmt --all` touches roughly half the tree and buries the reviewable change |
| `feat:` | compatibility shim | a behaviour change, needing its own tests to be verifiable |

Prove the split before committing: grep the staged `style:` diff for a call the
shim introduces and require zero hits.

## Pre-existing red tests are not your regression

A workspace suite already failing before the rename will fail after it and bury
the real failures. Record the baseline first. Then for each failure:

1. Read the panic for a **fixture precondition** (`set X_SCRATCH`, absent env var,
   missing fixture) rather than a wrong answer.
2. Prove it pre-existing from the old ref:
   `git show <old-ref>:path/to/file | grep -n 'the expect text'`.
3. Re-run that crate with the precondition supplied and report both numbers.

Keep the papercut fix out of the rename commits.

## A language package directory is more than a path

Renaming `…/vendor/oldname/` also requires the `package`/`import`/`namespace`
declaration in every file beneath it. Rename the directory alone and the compiler
reports an unresolved package, not a missing file — a different error that reads
like a code defect rather than a rename gap.

## Polling for a build or test to finish

`pgrep -f <pattern>` matches the shell command *containing* the pattern, so a
foreground poll reports the job running forever. This reads as a hung build and
invites a duplicate run against the same target directory.

```bash
ps -eo pid,etime,comm | awk '$3=="cargo"'      # real process identity
wc -l /tmp/run.log                              # is the output still growing?
```

A `pgrep` hit whose cmdline is your own `bash -c` wrapper is the tell. Prefer the
harness's own tracked background job over a hand-rolled poll.
