<!-- part of the murmur merged skill 'git-assistant' (cluster OC4); extracted verbatim from the merged body for on-demand loading -->

## Keeping a repo CURRENT (not just published)

Publishing and currency are different claims. A push says nothing about whether
the repo still matches what runs. When asked whether a repo is "up to date",
compare the service files by hash against the deployed copy and assert the working
tree is clean, then report that — not the push result. Automate it as a step:
gates → secret audit → commit → push → verify from the remote.

Watch the dead-code trap: appending an assertion after `raise SystemExit` leaves it
unreachable, so the test still exits 0 and still prints its pass line. A gate that
trusts the exit code will push a broken test.

The sync-step contract, the test-integrity guard, safe repair of a bad commit you
just pushed, surveying many repos without pushing others' work, and the pre-push
secret audit are below.
