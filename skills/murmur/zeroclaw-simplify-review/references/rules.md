<!-- part of the murmur merged skill 'zeroclaw-simplify-review' (cluster OC2); extracted verbatim from the merged body for on-demand loading -->

## Rules

- Read changed files and adjacent code before judging the patch.
- Prefer existing ZeroClaw patterns over new abstractions.
- Treat security, privacy, persistence, localization, and public API behavior as higher-risk surfaces.
- Do not nitpick formatting that the formatter or linter owns.
- Keep the output concise enough for a contributor or maintainer to act on.

The packaged registry README adds the install command and permission notes for this skill:

```bash
zeroclaw skills install zeroclaw-simplify-review
```
