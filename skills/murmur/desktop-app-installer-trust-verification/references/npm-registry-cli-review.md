# npm registry CLI review

Use this reference when the reviewed software is distributed as an npm package,
especially when a small JavaScript launcher selects a platform-specific optional
package containing the real executable.

## 1. Pin and inventory

Read the registry manifest before installing:

```bash
npm view <package> version dist.tarball dist.integrity repository license \
  scripts dependencies optionalDependencies --json
```

Record the exact version, tarball URL, registry integrity, package maintainer, license,
source/repository field, lifecycle scripts, and platform package names. A missing
repository is a provenance limitation; it does not itself establish maliciousness.

Check the local runtime and destination before installing:

```bash
node --version
npm --version
npm config get prefix
command -v <command> || true
npm list --global --depth=0 <package> <platform-package>
```

Do not overwrite an existing installation blindly. If the owner asked for an upgrade,
review the new version separately and preserve the previous version or its rollback
path where the package manager supports it.

## 2. Fetch without executing package code

Use a scratch/quarantine directory and an exact version:

```bash
mkdir -p review
npm pack <package>@<exact-version> --ignore-scripts --pack-destination review
```

List each tarball, extract it without executing it, and inspect every `package.json`:

```bash
tar -tzf review/<package>.tgz
tar -xzf review/<package>.tgz -C review/extracted
```

If `optionalDependencies` select a platform package, fetch that package explicitly and
review it. The top-level launcher can be benign while the platform payload is the
material artifact.

## 3. Integrity and antivirus gates

Compute local hashes and compare the registry's `dist.integrity` (SHA-512, base64) and
any registry-provided signature metadata. Keep SHA-256 as the operator-friendly local
record:

```bash
sha256sum review/*.tgz
python3 - <<'PY'
import base64, hashlib, pathlib
for p in pathlib.Path('review').glob('*.tgz'):
    print(p, base64.b64encode(hashlib.sha512(p.read_bytes()).digest()).decode())
PY
```

Run the installed AV engine against both tarballs and extracted payloads. Record the
engine/database version and exit status. A clean signature result is only known-malware
coverage; it does not replace source, signature, reproducibility, or behavior review.
Do not install a new AV package solely to make a claim unless that installation is
separately authorized.

## 4. Static payload review

For the JavaScript launcher, read the source and inspect `scripts`, `bin`, and update
logic. For a native or bundled payload, run bounded inspection such as:

```bash
file review/extracted/**/bin/<executable>
readelf -h review/extracted/**/bin/<executable>       # ELF; use platform equivalent elsewhere
strings -a -n 8 review/extracted/**/bin/<executable> > review/strings.txt
```

Review outbound domains, persistence/update behavior, shell/process execution,
credential access, embedded runtimes, and unusual obfuscation in context. `spawn`,
shell, HTTP, token, and key strings can be normal in a terminal agent; require nearby
behavior before calling them hostile. Do not execute an untrusted binary merely to
inspect it.

## 5. Install only the reviewed bytes

After the gates pass and owner authority exists:

```bash
npm install --global --ignore-scripts <package>@<exact-version>
```

Do not use an unpinned `@latest`, `curl | sh`, or the package's install script as a
review mechanism. These can select or execute bytes that were not assessed.

## 6. Read-back and hash the real payload

Verify the command, version, package tree, and actual platform executable:

```bash
command -v <command>
<command> --version
npm list --global --depth=1 <package> <platform-package>
sha256sum "<nested platform package>/bin/<executable>"
```

A top-level launcher is often a small wrapper and will intentionally have a different
hash from the nested platform executable. Compare the nested executable with the
reviewed extracted payload. Run only a bounded `--version` or `--help` probe unless the
owner separately authorizes an interactive launch, project access, or first-run setup.

## 7. Report contract

Use these fields:

```text
VERDICT=<no-known-indicators-and-installed | no-known-indicators-not-installed | suspicious-stop | blocked>
VERSION=<exact package and platform versions>
INTEGRITY=<registry digest and computed hashes>
AV=<engine/database, targets, exit results>
STATIC=<wrapper, payload format, domains/exec/update findings>
PROVENANCE=<source/repository, signature, reproducibility status>
INSTALL=<command, installed path, version read-back, payload hash match>
EFFECTS=<interactive launch, credentials, project access: performed/not performed>
CAVEATS=<unknowns and remaining trust limits>
```

Prefer “no known malware indicators found” over “safe” or “clean” when the binary is
proprietary, unsigned, unreproducible, or source-unlinked.
