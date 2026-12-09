# Codebase retention and supersession

Use this reference when cleanup includes source checkouts, candidate/test copies, generated project trees, or older Minecraft mod updates.

## Candidate record

Create one record per exact absolute path:

- path, filesystem, type, byte count, mtime;
- repository remote, branch, HEAD, dirty/untracked status;
- target product and Minecraft/loader lane when applicable;
- candidate/pin/release pointer and retained successor;
- service/config references, process cwd/open-FD result, scheduled/deployment references;
- disposition: `LIVE`, `HOT`, `RETAINED`, `REGENERABLE`, `STALE/SUPERSEDED`, or `UNKNOWN`.

Use byte-accurate commands:

```bash
df -P -B1 / /tmp
du -x -B1 -s <candidate>
git -C <candidate> remote -v
git -C <candidate> branch --show-current
git -C <candidate> rev-parse HEAD
git -C <candidate> status --porcelain=v1 --untracked-files=all
findmnt -T <candidate> -no SOURCE,FSTYPE,TARGET
```

## Supersession decision

An older copy is `STALE/SUPERSEDED` only when all of these are true:

- a newer retained copy exists in the same repository/mod lineage and exact target lane;
- the older tree is not live, hot, active, unpublished successor, rollback handle, or evidence source;
- no process cwd, open FD, service, scheduled job, or deployment record references it;
- a complete manifest shows no unique source, configuration, runtime data, upload, backup, evidence, or local-only material;
- the retained copy and evidence are readable and identity-matched.

For Minecraft, do not compare only semantic version strings. Preserve separate loader/version lanes and retain the newest lane-specific source even when another branch has a higher overall version. A dirty or uniquely targeted older tree is `RETAINED` or `UNKNOWN`, not disposable.

## Exact effect gate

Freeze a literal absolute-path allowlist and record the retained successor for every deletion. Immediately before deletion, recheck existence, type, size, process cwd/open FDs, service/config references, candidate identity, and the retained successor. Delete only the allowlist—never a wildcard or enclosing project root. Afterward, confirm every allowlist path is absent, every retained successor is present, protected service state is unchanged, and the filesystem `df` delta matches the observed effect.

When a source clone matches a retained source but has an extra `data/`, config, upload, backup, or evidence file, hold the entire clone unless that extra material is separately proven disposable. A source-only parity check is insufficient because the extra file may be the only retained copy of state.
