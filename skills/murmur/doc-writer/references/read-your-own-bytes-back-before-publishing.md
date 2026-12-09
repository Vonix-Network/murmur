<!-- part of the murmur merged skill 'doc-writer' (cluster OC6); extracted verbatim from the merged body for on-demand loading -->

## Read your own bytes back before publishing

The draft in your head is not the file on disk. Long generated prose can pick up
stray or duplicated tokens that no compiler checks — `sessionsisk`, `proxied493`,
a bare `PUBLIC` mid-line — and the author, who knows what it is supposed to say,
will read straight past them.

- `git log -1 --format=%B` for a commit message; open the file for a document or
  PR body. Read the bytes, not your memory of composing them.
- `python3 -m py_compile tool.py` for anything executable, even a throwaway probe.
- `grep -nP '[^\x00-\x7F]' <file>` wherever the file should be ASCII.
- Check the rendered result — headings, fences, links — not just the source.

Never assert that a document says something without a search hit in it. "The help
text already warns about this" is a claim about bytes: grep the file, or drop the
sentence. Intending to write copy is not writing it, and an invented citation
survives into a release note and then into an operator's decision.
