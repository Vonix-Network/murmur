# VonixGuardian release-state verification pattern

Use this when the user says to continue a push/release/upload sequence after a long or compressed session. The current repo may already have been committed, tagged, pushed, and released by a prior turn or subagent; do not assume the working tree is still dirty just because older context says so.

## Fast release-state audit

From `/root/DEV/VonixGuardian`:

```bash
git status --short --branch
git remote -v
git log -1 --oneline --decorate
git tag --list 'vX.Y.Z'
git ls-remote --heads --tags origin main vX.Y.Z
gh run list --workflow=release.yml --limit 5
gh release view vX.Y.Z --json name,tagName,url,isDraft,isPrerelease,publishedAt,assets
```

Green state for a completed GitHub release:

- `git status --short --branch` is clean and tracks `origin/main`.
- `HEAD`, `origin/main`, and `vX.Y.Z^{}` resolve to the same commit.
- `gh run list --workflow=release.yml` shows the tag-triggered release workflow completed successfully.
- `gh release view vX.Y.Z` is not draft/prerelease unless intentionally requested and contains all 8 jars plus `SHA256SUMS`.

## Artifact verification after release

```bash
rm -rf dist/vX.Y.Z && mkdir -p dist/vX.Y.Z
gh release download vX.Y.Z -D dist/vX.Y.Z --pattern '*.jar' --pattern 'SHA256SUMS' --clobber
(cd dist/vX.Y.Z && sha256sum -c SHA256SUMS)
```

Then inspect at least one representative jar per loader, or all jars when preparing an external upload:

```bash
python3 /root/.hermes/skills/vonix/curseforge-publishing/scripts/inspect_jar.py dist/vX.Y.Z/vonixguardian-neoforge-1.21.1-X.Y.Z.jar
```

Expected identity fields: `mod_id=vonixguardian`, `version=X.Y.Z`, correct loader, correct MC dependency range, and no inspector warnings.

## Fleet-deploy local staging

The GitHub release asset names omit the `-mc<version>-` segment that `fleet_deploy.py` expects. After downloading assets, add symlinks under `dist/vX.Y.Z`:

```bash
cd dist/vX.Y.Z
for jar in vonixguardian-*-*.jar; do
  [[ "$jar" == *"-sources"* || "$jar" == *"-slim"* || "$jar" == *"-all"* ]] && continue
  [[ "$jar" == *"-mc"* ]] && continue
  mc=$(echo "$jar" | grep -oP '\d+\.\d+(\.\d+)?' | head -1)
  loader=$(echo "$jar" | grep -oP '(neoforge|forge|fabric)' | head -1)
  ln -sf "$jar" "vonixguardian-${loader}-mc${mc}-X.Y.Z.jar"
done
```

Verify there are 8 real jar files and 8 symlink aliases:

```bash
find dist/vX.Y.Z -maxdepth 1 -type f -name '*.jar' | wc -l
find dist/vX.Y.Z -maxdepth 1 -type l -name '*.jar' | wc -l
```

## External upload gate

GitHub release completion is not the same as CurseForge/Modrinth upload. For external mod-host upload, require a concrete project ID/slug or configured repo metadata first, then run the platform-specific dry-run/metadata reconciliation. Do not invent a project target from web search results.

If the CurseForge MCP process cannot start because local token/env wiring is missing, treat it as setup work: report the setup blocker and continue only with GitHub release + local artifact staging. Do not write a durable rule that CurseForge upload is unavailable; the setup may be fixed later.
