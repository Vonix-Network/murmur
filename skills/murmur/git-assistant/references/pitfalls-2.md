<!-- part of the murmur merged skill 'git-assistant' (cluster OC4); extracted verbatim from the merged body for on-demand loading -->

## Pitfalls

- **Private repos 404 to unauthenticated checks.** Never report a repository as
  missing based on `curl` or an unauthenticated API call; confirm with authed
  `gh api repos/OWNER/REPO` (see the section above).
- **A 404 on one spelling of a repo name proves nothing, even when authenticated.**
  Repo names are commonly hyphenated (`vonix-server-utilities`) while the natural
  product name, the code identifier and the mod id are not
  (`VonixServerUtilities`, `vonixserverutilities`). Probing one variant and
  concluding "the repo does not exist" is a false negative that then gets acted
  on — a real link gets dropped from public docs and the owner has to catch it.
  Probe the name variants before concluding absence (the all-hyphen, all-lower
  and camel-case forms take one loop), and treat any 404 as "this spelling is
  absent" rather than "this repository is absent".
- **Verify the target of a link before publishing it, and verify its absence the
  same way.** Adding a plausible-looking URL to user-facing content is the mirror
  of removing a real one; both need an authenticated check of the exact URL that
  will ship, not a recollection that the project exists.
- **`git fetch <relative-name>` is read as a remote, not a path.** Fetch sibling
  local clones by ABSOLUTE path or the fetch fails with `does not appear to be a
  git repository` despite the directory existing.
- **A `-backup`/`-snapshot` copy is often NEWER than the clean-named repo.** Rank
  copies by commit ancestry and content diff, never by name or directory date;
  report unmerged work in a copy the owner believes is disposable before removing
  anything.
- **A nested split of one project is not a stale duplicate.** Reorganized files
  are all uniquely named, so an "every file is unique" scan proves nothing about
  redundancy. Prefer a reversible move or an explicit owner decision over
deletion when the copy's role is ambiguous.
- **Do not merge unrelated histories by hand.** When there is no common
  ancestor, attach the orphan as a named ref and leave promotion to the owner.
- **Publishing source without the verified artifact is a gap, not completion.** If a verified
  or accepted binary exists for the published code (jar, exe, wheel), the user-facing
  deliverable is that artifact; a source-only repo leaves every consumer building against a
  pinned dependency they may not hold. Attach the exact artifact to a release or state in the
  report that artifact distribution was outside the authorized scope — never report "repo is
  public" as if the deliverable shipped.
