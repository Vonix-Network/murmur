<!-- part of the murmur merged skill 'doc-writer' (cluster OC6); extracted verbatim from the merged body for on-demand loading -->

## Coverage

1. Inventory every published identity: local tags, remote `gh release list`, and each release body’s artifact/bytes/SHA-256/pin.
2. Require a dedicated section (or an explicit historical summary) for every published version, including prereleases such as `0.1.0-alpha.N`.
3. Source, tests, and release notes outrank a thin existing changelog. Record what each release proved and what it did not.
4. `scripts/changelog_audit.py` only sees local git `X.Y.Z` mentions. It will miss GitHub-only tags and `-alpha.N` prereleases; run `gh release list` as well.
5. A docs-only changelog commit after a frozen JAR pin does not require a rebuild.
