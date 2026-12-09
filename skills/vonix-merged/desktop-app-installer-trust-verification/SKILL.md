---
name: desktop-app-installer-trust-verification
description: Vet third-party software before installing it.
license: MIT
author: Oro / Vonix
version: 1.1.0
category: security
---

<!-- provenance: hermes-oro:security/desktop-app-installer-trust-verification sha256:badb94a0d7719e68; conversion: frontmatter-normalised (ZeroClaw Agent-Skills contract); merge seam: none; dropped frontmatter keys: platforms -->
# Desktop app installer trust verification

Use when the owner asks "is this safe to install" about a third-party desktop
application (Electron, Tauri, .NET, native, a game
runtime/compatibility layer), or hands over a release page and says
*review for viruses and install*. Covers both shapes of object: a published
release artifact, and a repo that only has source.

Sibling scope: `third-party-agent-adoption-review` judges whether an agent stack is
*appropriate* to adopt and stops before effects. This skill answers the narrower,
mechanical question — **is the artifact on this release page the bytes the author
built, and does it do anything hostile** — and then performs the install when the
owner authorized it.

## When to Use

- the owner hands over a release page and says *review for viruses and install*;
- the owner asks "is this safe to install" about a third-party desktop app;
- the owner hands over a bare GitHub repo — **no releases, no tags** — and asks
  whether it is safe and/or *find me a proper <tool> instead*;
- a release artifact must be trusted before it lands on the owner's machine;
- an already-installed third-party app needs its provenance re-checked.

Do not use for: a project already owned by Vonix (ordinary code review), or judging
whether an agent stack is *appropriate* to adopt (`third-party-agent-adoption-review`).

## The governing rule

**A virus scan answers the weakest question available.** ClamAV against a modern
release finds known malware and nothing else; the interesting failures (a tampered
build, a hijacked release, a modified vendored runtime, a postinstall hook) are all
clean to a signature scan. Rank the evidence you collect in this order and lead the
report with the strongest:

1. **Can I rebuild the shipped code and get the same bytes?** — proves the artifact
   derives from the public source at the public tag.
2. **Is the artifact signed by the key published in the source?** — proves the
   release pipeline, not a laptop, produced it.
3. **Is every bundled third-party component byte-identical to its upstream?** —
   catches a tampered runtime smuggled in with a legitimate app.
4. **Does the package's own manifest agree with the installed files?** — catches
   post-build modification.
5. **Does a signature scan find anything known-bad?** — the floor, not the answer.

Say which of these you ran. "Scanned clean" alone is a weak claim and should not be
phrased as a clean bill of health.

When there is **no artifact at all**, gates 1–4 are impossible — say that plainly and
substitute the source gates in *Source-only projects* below. "No provenance evidence
exists" is a finding, not a gap in your work.

## Step 0 — the machine gate, before any deep review

Read what the project says it runs on and compare it with the owner's live host
**first**. A Windows-only crate (MSVC target, Windows SDK, D3D12 shader-model floor)
cannot be installed on the owner's Linux workstation even built from source, and the
entire artifact question is moot. Take the floor from the project's own agent docs,
README, and CI workflow (they disagree with the README more often than not), then
decide whether the review is worth the depth.

When the answer is "this cannot run here", lead with it and keep the rest short. The
owner asked whether to bother, not for an audit.

### Scope lock and owner intent

Lock the requested scope before probing. If the owner withdraws an API, integration,
or adoption goal and asks only for a virus check and installation, stop the withdrawn
work immediately; do not continue endpoint, entitlement, or bypass research. Install
only after the owner explicitly authorizes installation and the artifact gates pass.

## npm CLI and registry-package review

For npm-distributed CLIs, pin the version, inspect the registry manifest and lifecycle
scripts, review the main wrapper **and** any platform-specific optional package, fetch
with `npm pack --ignore-scripts`, hash against registry integrity, scan tarballs and
extracted payloads, then install only the exact reviewed version with
`npm install --global --ignore-scripts`. Read back the command, version, global package
list, and the hash of the actual nested platform executable; a wrapper hash is not the
payload hash. Treat missing source/repository metadata as a provenance limitation, not
as a malware finding, and report “no known malware indicators found” rather than a
guarantee. Full commands and decision points: `references/npm-registry-cli-review.md`.

## Source-only projects — no release, no binary

The object is a repo with source and zero releases. Every gate that depends on a
shipped artifact is unavailable, so the substitute questions are: *does this tree
execute anything at build time, does it ship any binary anywhere in history, and does
the code do anything hostile?*

The short version — full command set and interpretation table in
`references/source-only-repo-triage.md`:

1. Confirm there is genuinely nothing to download (releases and tags both zero) and
   say so first: for the owner the actionable safety fact is that any "installer"
   offered elsewhere is third party.
2. Prove nothing runs at build time: no `build.rs`, no postinstall hook, no download
   in the generator scripts. A dependency's `build.rs` that compiles vendored C via
   `cc` is normal — open it, name the files, and say they are upstream.
3. Prove no binary ever entered history (`git rev-list --objects --all | cat-file`).
4. Run the printable-obfuscation scan (bidi/format chars, base64 runs,
   `include_bytes!`), the egress/persistence/elevation/credential greps, and
   `cargo audit` / advisory scan on the lockfile.
5. Quote the project's own sandbox statement if it has one. "Runs app code with the
   same rights as your user account, is not a sandbox" is the most important line in
   the report, because an owner reading "works on files you own" will assume
   containment that does not exist.

## Procedure

### 1. Pin the release, not the page

The HTML releases page is JS-rendered and returns an empty asset list. Use the API:

```bash
gh release view vX.Y.Z -R OWNER/REPO --json tagName,createdAt,isPrerelease,author,assets \
  --jq '{tag:.tagName,pre:.isPrerelease,assets:[.assets[]|{name,size,dl:.downloadCount,url}]}'
```

Record: exact tag, publish time, asset names and sizes, and the source commit
(`gh api repos/OWNER/REPO/git/ref/tags/vX.Y.Z`, or clone and `rev-parse`). Tools do
not reliably populate `digest`; compute hashes yourself and label them as computed.

Rule out the cheap red flags before going deeper: repository age, whether it is a
fork, recent commit velocity, and whether the release was produced by CI. A repo
that is three weeks old with 100+ tags in a week is a factory.

**Measure the root commit.** A first commit holding tens of thousands of lines
before any history exists means the tree is unaudited generated code — no reviewer,
no review trail, and a contributor flood behind it. Report that as a trust-methodology
caveat and keep it strictly separate from any malware claim: flood authorship is a
"nobody has read this" problem, not a hostile act, and conflating the two destroys the
credibility of the parts that are real findings.

### 2. Prove the CI built it

```bash
gh run list -R OWNER/REPO --limit 10 \
  --json workflowName,event,headBranch,headSha,status,conclusion,createdAt
```

Look for the **release workflow** run on the tag's commit with `conclusion: success`,
then read its job log for the actual packaging lines (`Built application at: …`,
`Bundling …`). A green badge is not the same as a log line showing the artifact was
produced. Note which legs were allowed to fail — many projects mark the Linux leg
`continue-on-error`, so a successful overall run does not mean the Linux file built.

### 3. Reproducibility gate — the strongest evidence available

For anything with a JS/TS payload (Electron/Tauri sidecars especially), rebuild the
bundled code at the pinned commit and compare hashes:

```bash
git clone --quiet URL src && cd src && git checkout --quiet vX.Y.Z
git rev-parse HEAD
cd <dir-with-lockfile> && npm ci --no-audit --no-fund
<the project's own bundle script>          # never invent an esbuild line; use theirs
sha256sum dist/*.mjs
sha256sum <extracted-shipped-copy>/*.mjs   # from the release artifact
```

**Byte-identical output is the result you want.** If it matches, the shipped JS is a
deterministic function of public source + lockfile, and the quarantine question is
answered for that component.

Details that matter:
- Use the project's bundle script (`sidecar/bundle.sh`, `build.sh`), not a hand-rolled
  esbuild invocation — bundling flags, externals, and the `createRequire` banner are
  part of the identity.
- A version mismatch in your toolchain (`node -v`) usually does not change esbuild
  output; note the version you used anyway.
- **Block install scripts.** Modern npm refuses postinstall hooks by default and only
  warns (`install-scripts … not yet covered by allowScripts`). Confirm nothing ran.
  If the bundle still matches with every hook blocked, no dependency's postinstall
  contributes to the shipped code — worth one line in the report.

If you cannot reproduce the JS, say so and downgrade the verdict rather than
substituting "tests passed" for it.

Run the project's own test suite at the same pin. Compilation and tests are
*separate* evidence from byte-identity; do not merge them into one claim.

### 4. Signature verification — and the base64 gotcha

Tauri/Electron updaters sign with **minisign**. The pubkey is published in
`tauri.conf.json` as base64:

```bash
python3 -c "import json;print(json.load(open('src-tauri/tauri.conf.json'))['plugins']['updater']['pubkey'])" | base64 -d
# untrusted comment: minisign public key: <KEYID>
# RWRf... (the key itself)
```

**The `.sig` asset is base64-wrapped too**, so passing it straight to `minisign -x`
fails with the confusing `Untrusted signature comment too long`. Decode it first:

```bash
base64 -d App.AppImage.sig > app.minisig
minisign -Vm App.AppImage -x app.minisig -P "RWRf..."
# Signature and comment signature verified
```

That error message is **not** a bad signature. Do not report it as a failure or as
"unverifiable" — it is a format mismatch you must decode past.

Then bind the artifact to the update feed: decode the signature inside the published
`latest.json` and confirm it is **byte-identical** to the `.sig` asset. If they
match, the feed and the binary are anchored to one key.

```bash
gh api repos/O/R/contents/latest.json?ref=updates --jq '.content' | base64 -d \
  | python3 -c "import json,sys,base64;print(json.load(sys.stdin)['platforms']['linux-x86_64']['signature'])" \
  | base64 -d > feed.sig
cmp -s app.minisig feed.sig && echo IDENTICAL
minisign -Vm App.AppImage -x feed.sig -P "RWRf..."
```

**Not every asset is signed.** `.deb`, `.rpm` and `.exe` are typically unsigned — only
the AppImage and the updater bundles carry minisign. When the install target is
unsigned, verify the *signed sibling* plus reproducibility, and say plainly which
file the signature actually covers. Never imply the `.deb` was signature-verified
when only the AppImage was.

### 5. Verify bundled third-party runtimes against upstream

A desktop app that ships its own Node/Python/ffmpeg is the classic place to hide a
substitution. Hash it and compare to the vendor's published manifest:

```bash
sha256sum app/usr/bin/roamies-node      # the app's copy
curl -sSL https://nodejs.org/dist/vX.Y.Z/SHASUMS256.txt | grep linux-x64.tar
# then unpack the official tarball and hash its bin/ entry
curl -sSL -o node.tar.xz https://nodejs.org/dist/vX.Y.Z/node-vX.Y.Z-linux-x64.tar.xz
sha256sum node.tar.xz                   # must equal the line above
```

A match to `SHASUMS256.txt` is a strong result: the runtime is stock. The tarball
hash is the gate; the extracted binary hash then equals the app's copy.

Same technique for any vendored model, DLL set, or external binary.

### 6. Package integrity and blast radius

For `.deb`:

```bash
ar x pkg.deb && tar -xzf control.tar.gz -C ctl && tar -xzf data.tar.gz -C data
cat ctl/control                              # deps, size, maintainer
for f in preinst postinst prerm postrm; do [ -f ctl/$f ] && cat ctl/$f; done
( cd data && md5sum -c ../ctl/md5sums --quiet )   # 0 failures expected
sudo dpkg -V <pkg>                            # empty = installed files match
find data -perm /6000                         # setuid/setgid: expect none
find data -iname '*.service' -o -iname '*autostart*' -o -iname '*.rules'
```

Interpret, do not just list:
- **No maintainer scripts** is a real safety plus — nothing runs as root at install.
- Dependency list tells you what gets pulled in. Simulate first:
  `sudo apt-get -s install ./pkg.deb` — confirm package count and **0 removals**.
- Anything written to `$HOME` before first launch is worth naming; a clean installer
  creates none.

### 7. Antivirus as the floor

```bash
sudo apt-get install -y clamav
sudo freshclam                      # exit 2 is often just a log-lock collision
sigtool --info /var/lib/clamav/daily.cvd | head -6   # confirm DB age and version
clamscan -r --no-summary --infected <payload-and-source>
```

- Check the **database build date** before trusting the result; a stale DB makes the
  scan decorative. If `freshclam` fails on a log lock, the package's own updater
  likely already refreshed it — verify via `sigtool` instead of concluding failure.
- Exit `0` with no output = clean. Exit `1` = infected. Quote the exact pair.
- A recursive scan over a repo with `node_modules` takes 10+ minutes on a large tree.
  Scan the **installed binaries and shipped bundles** in the foreground (seconds) and
  let the full-tree sweep run in the background.
- Signature scan will also flag nothing about the real risk surface. Pair it with
  static triage in step 8.

### 8. Static triage of the payload's behaviour

Where the app's own logic lives (bundled JS is readable):

```bash
# outbound hosts, ranked — the fastest anomaly detector
grep -ohE 'https?://[a-z0-9.-]+' sidekick.mjs | sort | uniq -c | sort -rn

# telemetry SDKs and their default state
grep -rhoiE '(posthog|sentry|mixpanel|segment|amplitude|datadog|bugsnag|firebase)' *.mjs | sort | uniq -c

# execution and exfil primitives
grep -c -F 'eval(' *.mjs ; grep -c -F 'child_process' *.mjs

# payload smuggling
awk 'length($0)>400' *.mjs | wc -l      # base64-ish blob count
```

**Read every suspicious hit before reporting it.** In practice most are false
positives with an innocent explanation, and mistaking one for malware destroys the
report's credibility:

| Hit | Usual truth |
|---|---|
| `sentry`, `datadog`, `OTEL_*` | env-var names inside a vendored SDK, off unless configured |
| `bitcoin`, `wallet` | a secret-**detector** regex list |
| `.ssh`, `id_rsa` | a path-**blocklist** that *refuses* those reads |
| `/telemetry` | an unused SDK endpoint string |
| `eval(` | a bundled parser or the JS engine's own optimized code |

Distinguish *reading* secrets from *refusing* them: a regex that matches `.ssh`
inside a deny-list is protective, and reporting it as credential harvesting is wrong.
Check the surrounding context (`grep -o -E '.{80}pattern.{80}'`) before writing a line
about it.

Also confirm the claimed safety posture in code rather than trusting the README: if
it advertises "commands off by default", find the classifier
(`safety.mjs`-style `SAFE/ASK/BLOCK`) and the default value.

### 9. Platform claims, stability, and capability questions

The review usually does not end at installation. The next questions are *"is <platform> stable?"* and *"can I connect this machine to that machine?"*. Both are evidential questions and neither is answered by the artifact being clean.

- Check the platform floor it declares (e.g. glibc ≥ 2.38 for ONNX Runtime) against
  `getconf GNU_LIBC_VERSION`.
- Read whether the platform is labelled beta and list what does not work there.
- **Sweep the open bug issues for that platform before any stability wording.** A CI
  smoke test proves install-and-start, never that the UI behaves. Read the tracker
  and sort the answer into three tiers: CI-verified, user-reported, unverified-by-you.

```bash
gh issue list -R OWNER/REPO --state open --limit 60 \
  --json number,title,labels,createdAt,comments --jq \
  '.[]|"#\(.number) [\(.labels|map(.name)|join(","))] \(.title)"'
gh issue view N -R OWNER/REPO --json body --jq .body      # CPU, OS build, version
```

  Read the reporter's CPU/OS fields in each body. An open bug correlating with a CPU
  generation or OS build is an **undocumented hardware floor** — check the dependency
  tree for the real requirement instead of trusting the README to list one.
- **Quote what the CI smoke test actually asserts, and what it does not.** Find the
  platform job in the release run and read its steps; it typically installs silently,
  checks files land, runs a helper self-test, and confirms the sidecar starts. Files
  present + process alive is not rendering, hotkeys, audio, or permissions. That
  distinction *is* the answer to "is it stable", so state both halves.
- **Do not promise stability the author has not vouched for.** When a maintainer
  comment or the tracker says testing happened on another OS, quote that as a scope
  limit in the answer.
- **Answer "can device A talk to device B" from the shipped transport, not the feature
  list.** Grep for a listener before speculating:

```bash
grep -oE '\.listen\([0-9]+' app.mjs | head                  # TCP/HTTP listeners: usually none
strings -a app-binary | grep -cE 'TcpListener|0\.0\.0\.0:'   # 0 = no inbound service
```

  A desktop overlay with no listener and local IPC-only transport has **no
  cross-machine display mode at all** — say that plainly. Then give the only feature
  that does cross machines (folder-based encrypted memory sync) with its exact scope
  and exclusions in the same breath. Never answer "partially yes, via <thing>" when
  that thing carries one data class and the owner is asking for the whole app.
- **Automatic updates**: on Linux only the AppImage self-updates; `.deb`/`.rpm` installs
  do not. Say which upgrade path the owner now has, or they will silently fall behind.
- Weakened hardening is a caveat, not malware: `app.security.csp: null` means no
  Content-Security-Policy in the WebView. Report it as a known gap.
- **When the owner wants the app on one machine only, check for state before removing.**
  If the copy was never launched there is no `~/<App>` and no data to lose, which makes
  removal cheap to recommend and safe to offer.

  ```bash
  ls -d ~/Roamies ~/.gg 2>/dev/null   # state exists only after first launch
  ```

### 10. Install, then read back

Only after the owner authorized the effect:

```bash
sudo apt-get install -y ./pkg.deb
dpkg -l <pkg> | tail -2
dpkg -V <pkg>                        # empty = files match the manifest
sha256sum /usr/bin/<each-binary>     # must equal the hashes you reviewed
ls ~/.config/autostart ~/Roamies 2>/dev/null   # confirm nothing self-started
pgrep -a <app>                       # confirm you did NOT launch it
```

**Do not launch a GUI app on the owner's machine** unless asked. It is their screen;
an unexpected window is an intrusion, and a half-configured first-run onboarding is
worse than none. Install, verify, and report the launch command.

Re-hash the installed files against the reviewed artifact. Post-install hashes that
match the pre-install review are what closes the loop.

## Pitfalls

- **Do not lead with the virus scan.** It is the weakest gate and a "clean" result
  invites the owner to believe tampering was ruled out when only known signatures were.
- **"Untrusted signature comment too long" is a base64-wrapping problem, not a bad
  signature.** Decode the `.sig` before concluding anything.
- **Do not claim the installed file was signature-verified when only a sibling was.**
  `.deb`/`.rpm`/`.exe` are usually unsigned; name what the signature covers.
- **Do not report a detector regex as credential theft.** Check context first.
- **Do not treat a background job's silence as success.** Check its exit code; report
  the scan only when it has actually finished. Foreground-scan the small set of
  installed binaries so the verdict never waits on a 10-minute tree walk.
- **Do not skip the reproducibility gate because a scan was clean.** It is the only
  evidence that ties the bytes to the source.
- **Do not install from a rendering of the releases page** — the asset list is JS-only;
  use the API or you will pin the wrong file or none.
- **Do not run the project's install script to "check" it.** Verify the artifact; a
  `curl | sh` at review time is the exact hazard under review.
- Keep the review artifacts in the profile scratch dir and hash them; the owner's
  report should be reproducible by hash, not by re-downloading.
- **Do not upgrade "the release built and starts" into "this platform is stable."**
  The gap between a green smoke test and a stable desktop app is filled by the open
  bug tracker, the author's own testing disclosure, and the release cadence — report
  all three, because an owner asking for stability is asking about exactly that gap.
- **A rapid release cadence is a stability fact, not trivia.** Many releases in a
  short window means regressions are plausible and untested corners are normal; say
  so when the question is stability, and say when it is *not* the question (a vetting
  review of one pinned version is unaffected).
- **Do not present a Linux review as a hands-on test of another platform.** If the
  install happened on one host, the other platform's evidence is CI logs plus source,
  and it must be labelled that way rather than blended into a single verdict.
- **Check the default polarity of every safety switch, and whether the docs mention
  it.** A privacy/network control written as an opt-out is ON by default; read the
  `enabled()`/`is_*` helper for the exact comparison, then grep the README for the
  flag name. A switch the docs never mention is a switch the user will never flip.
- **A containment claim needs a per-branch check, not a docstring.** When a project
  says writes are jailed, overlaid, or sandboxed, read the resolver and confirm *every*
  path class is contained. The class that bypasses — a translated mount, an absolute
  path, a UNC/device path — is the finding. Grep the tests for `..`; no test means
  untested, and untested containment is a claim, not a property.
- **"Find me a proper <tool>" can have the answer "none is legitimate."** Then name
  what actually exists per generation/class, whose claims you vetted, and the official
  routes. Say the absence is the state of the field, not a gap in your search —
  otherwise the owner keeps hunting and lands on a fake download. For a source-only
  project add the operational rule: clone and build it yourself; anything presenting
  itself as a prebuilt installer is third party and unreviewed.
- **Do not let a leaked-copy artifact in the issue tracker become a malware claim.**
  Logs pasting an obviously pirated build path are tracker noise; note the legal
  exposure separately from the code verdict, and never imply the tool contains the
  crack.

## Report contract

```text
VERDICT=<clean-and-installed | clean-not-installed | suspicious-stop | blocked>
ARTIFACTS=<file, size, sha256 each>
SOURCE=<repo + exact commit/tag>
CI=<release run id + per-leg conclusions>
REPRODUCIBLE=<identical|differs|not-attempted> <hashes>
SOURCE_ONLY=<releases/tags=0; build-time exec=none/…; committed binaries=none/…; provenance=none — clone-and-build is the only trust path>
SIGNATURE=<minisign verified: which files; or unsigned + why acceptable>
BUNDLED_RUNTIMES=<component, upstream hash match>
PACKAGE=<md5sums count, dpkg -V, scripts, setuid, autostart>
AV=<engine, DB version/date, targets scanned, exit codes>
BEHAVIOUR=<hosts, telemetry + safety-switch defaults and their polarity, exec paths, containment/overlay claims, false-positive notes>
PLATFORM=<per-platform: CI-smoke-verified | reported-stable | unverified-by-you>
CAVEATS=<beta status, self-update limits, csp/hardening gaps, undocumented floors>
INSTALLED=<paths, disk, re-hash match, not launched>
OWNER_ACTIONS=<launch command, first-run downloads, upgrade path>
```
