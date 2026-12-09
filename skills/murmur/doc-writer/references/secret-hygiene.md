<!-- part of the murmur merged skill 'doc-writer' (cluster OC6); extracted verbatim from the merged body for on-demand loading -->

## Secret hygiene

The generator should read only safe metadata:

- git remote/branch/HEAD/dirty count/last commit
- safe manifests (`package.json`, `Cargo.toml`, `pyproject.toml`, `gradle.properties`, `settings.gradle`, `pom.xml`, compose files)
- marker file names

Never read or print:

- `.env`
- private keys / PEMs
- Hermes config secrets
- database URLs
- live service secret configs
- process environments
