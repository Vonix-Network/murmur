# Parallel-lane collision repair and test triage

After a multi-lane wave on a shared tree, the parent's compile gate is not a
formality — it is the only place cross-lane contract disagreements surface.
Lanes never see each other's edits, so two lanes can each be individually
correct and jointly broken.

## Treat every compile error as a contract disagreement, not a typo

The errors a wave produces are semantic: two workers made different
assumptions about one shared symbol, and neither was wrong on its own
contract.

Real shapes, all from one wave:

| Symptom | What actually happened |
|---|---|
| `cannot find symbol: LOG` in `Schema` | One lane read a field a peer was supposed to declare and never did |
| `OrphanReport` declared with 3 fields, call sites pass 6 | **Two lanes disagreed about the same record's shape** |
| `cannot inherit from final class RecordingMutator` | A lane hardened a test helper to `final`; two tests in other lanes subclassed it |
| `cannot find symbol: mutatorAlreadyTouched` | A patch invented a helper that does not exist |
| `cannot find symbol: PurgeScope` | Missing import in a file the lane created |
| `unreported exception` | Checked exception thrown without a `throws` clause |
| `join(timeout)` — no such method | Invented a JDK overload; `CompletableFuture.join()` takes no arguments |

**Before choosing which side is right, grep both sides.** For a record-shape
disagreement, count the call sites against the declaration: the majority call
shape is usually the contract, and the odd one out is the lane that drifted.

```bash
grep -rn 'OrphanReport(' --include='*.java' core/ mc-*/ | head    # every constructor site
```

Do not "fix" a disagreement by widening the declaration to satisfy every call
site — that silently accepts a semantic mismatch. Decide, write down which
lane's contract you kept and why, and put it in the commit message.

**Do not invent helpers while patching.** If the fix needs a predicate, confirm
it exists first; a patch that references a nonexistent method costs a full
compile cycle to discover what a one-line grep would have shown.

## Every failure is one of three things — read the test's own setup first

The dangerous habit is assuming a red test is a stale assertion. It is roughly
as often a **test bug**, and a wave is exactly when test bugs get introduced by
workers who cannot run the suite.

Read the test's fixtures before touching either side:

| Verdict | Evidence | Action |
|---|---|---|
| **Test bug** | Fixture contradicts the test's own intent — reuses one id across N rows so dedupe collapses them; timestamps outside the filter window; omits a field validation requires | Fix the fixture, comment what was wrong |
| **Stale assertion** | Asserts behaviour the release deliberately reversed | Update, with a comment naming the new behaviour and the test that documents it |
| **Code bug** | The invariant the test protects is genuinely violated | Fix the code; leave the test alone |

Worked examples of the test-bug class (easy to misread as a code defect):

- 30 block rows built as `action(id, …)` with `id` never incremented → all share
  one id → position dedupe keeps **1**, and the test reports 29 rows "vanished".
  The dedupe was correct.
- Rows stamped `100L`/`110L` (epoch 1970) asserted against a class-level filter
  of "last 24 hours" → everything filtered out, list empty. The filter was correct.
- Inventory rows supplied without item NBT, refused by **correct** plan-time
  validation that exists precisely so a rollback cannot move the wrong stack.

A test that asserts an invariant like `scanned == planned + skipped` is usually
**right** when it fails. Reconciliation invariants do not go stale on their own;
check the fixture and the accounting before assuming the assertion is outdated.

## Never edit a test to green without saying which verdict applies

Every reversed-policy test edit carries a comment naming the new behaviour and
the test that documents it. A future reader must be able to tell "we changed
the product" from "we changed the goalposts." Both are legitimate; only one is
honest if unlabelled.

When the suite stays red because one fix did not land, **ship the honest state**.
Do not spend unbounded cycles converting a known-red suite to green before
delivering an artifact the owner asked for — but never present the artifact as
release-ready either.

## Delivering a build for testing is not delivering a release

When the owner asks for a jar to test against a real server, the deliverable is
the jar **plus an explicit caveat manifest**. Ship both, and put the bad news
above the good.

Verify these in the exact artifact before sending it:

```bash
J=<built>.jar
echo "bytes: $(stat -c%s $J)"
printf 'class major: '; unzip -p $J <any>.class | od -An -tu1 -j6 -N2 | awk '{print $1*256+$2}'   # 61=Java17, 55=Java11
unzip -l $J | grep -c 'jarjar/sqlite'          # nested driver present?
# every mixin declared in the config must have a real class in the jar
python3 - <<'PY'
import zipfile, json
z = zipfile.ZipFile('REPLACE.jar')
cfg = json.loads(z.read('vg.mixins.json'))
names = set(z.namelist()); pkg = cfg.get('package','').replace('.','/')
missing = [m for m in cfg.get('mixins', []) if f"{pkg}/{m}.class" not in names]
print(f"registered={len(cfg.get('mixins',[]))} missing_class={len(missing)}")
for m in missing: print('  MISSING:', m)
PY
```

`registered=N missing_class=0` is the gate that catches a dormant mixin — a
registration in the JSON with no class behind it compiles fine and never runs.

**Check `mod_version` before shipping.** A build from the 2.3.0 tree with
`mod_version` unbumped installs and reports the *old* version in the mods list,
which reads as "the update did not apply." Either bump it or state the
discrepancy in the manifest.

### The caveat manifest states what was NOT verified

Mandatory sections, in this order:

1. **What was verified in this exact jar** — a table of mechanical facts
   (bytecode target, nested driver, mixin class presence, cell compiles).
2. **Known state** — the exact test count and failure count, and for each
   failure whether it is a stale assertion, a test bug, or a real gap.
3. **Not verified at all** — server boot, live rollback, purge against a real
   database. Name what the owner's test is actually for.
4. **Install path and expected log lines**, including what a *failed* install
   looks like so the owner can tell the difference.
5. **Test order**, most dangerous case first — dry-run a destructive command and
   check the row count does not move, before exercising the real one.

A jar handed over with "here you go" and no caveat manifest is a false
readiness claim. The template is
`templates/test-build-caveat-manifest.md`.
