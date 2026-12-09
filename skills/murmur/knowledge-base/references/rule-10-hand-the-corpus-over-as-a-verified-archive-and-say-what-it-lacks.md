<!-- part of the murmur merged skill 'knowledge-base' (cluster OC12); extracted verbatim from the merged body for on-demand loading -->

## Rule 10: hand the corpus over as a VERIFIED archive, and say what it lacks

When the owner wants the knowledge outside the host ("can outside agents look it up", "can I get
a KB zip"), the deliverable is an archive with a verified hash, a leak scan, and an explicit scope
statement — never "here is the wiki folder".

Run the bundled `kb_export_zip.sh <ssh-host> <remote-corpus-dir> <local-out.zip> [scope-note.txt]`
(see [Source index](#source-index));
it tars on the host, compares the hash across the transfer, extracts, leak-scans, zips with the
scope note inside, runs `unzip -tq`, and prints the sha256 to quote. Then report:

1. counts and size with the scope of each count (`3,749 .md across 11 packs`, not "3,749 pages");
2. the integrity evidence — hash, `unzip -tq` clean, entry count;
3. **what the archive does NOT contain**, with row counts for the excluded tables. The prose tree
   and the structured fact tables are two different deliveries: prose answers "what is X" and
   cannot answer "how do I craft/obtain X". Saying that up front is the difference between an
   informed recipient and one who reports the corpus as incomplete.

Pitfalls that cost real time:

- **Scan in tiers or the scan is noise.** Precise credential shapes (`sk-`, `ghp_`,
  `github_pat_`, `xox[baprs]-`, `AKIA…`, `BEGIN … PRIVATE KEY`,
  `discord(app).com/api/webhooks/<17+ digits>`) give near-zero false positives and belong in a
  FATAL check that refuses to package. A keyword pass for `token|password|secret|api_key` over a
  game/mod corpus is mostly legitimate vocabulary — keep it informational for a human to read, and
  never let the noisy pass stand in for the precise one.
- **A mod filename or version string reads as a private IP.** `Mekanism-1.21.1-10.7.19.85.jar`
  matches a `10.x` address regex. Treat private-address hits as candidates to eyeball and read the
  containing line before calling anything exposed.
- **The corpus may already hold a DB dump.** A `raw/articles/*.jsonl` extract duplicates the
  markdown bodies and a `_meta/import-manifest.json` documents provenance — say which is which
  rather than presenting the dump as "more content".
- **Declared-but-empty sections stay in the schema.** `SCHEMA.md` names directories that exist with
  zero files; report the emptiness as a gap instead of implying the taxonomy is filled.
- **Put the scope note in the tree BEFORE zipping.** Adding it afterwards leaves two archives with
  different hashes and no way to tell which one was verified.
- Scratch dirs are pruned on idle; name where the artifact lives and offer to park it durably when
  the owner will need it later.
