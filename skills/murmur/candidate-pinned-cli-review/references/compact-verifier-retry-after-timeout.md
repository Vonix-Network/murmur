# Compact verifier retry after timeout

Use this when an independent read-only CLI review starts successfully but reaches its bounded timeout without a complete durable verdict.

## Evidence-first recovery

1. Leave the first transcript and output paths intact; never overwrite a non-empty verdict or late output.
2. Confirm the candidate source and frozen snapshot still match their pinned manifest, including status paths, file hashes, generated-artifact count, candidate ID, and pin digest.
3. Read the transcript tail and search for a complete JSON object. A prompt echo, partial JSON, normal wrapper exit, or route marker is not a verdict.
4. Decide whether the problem is candidate drift, packet breadth, or verifier capacity. A route probe proves only that the route can answer a tiny prompt.

## One compact retry

Retry only when the candidate is unchanged and the packet can be materially reduced. Create a versioned run directory and a fresh route probe. The compact brief should:

- name the exact candidate ID, pin digest, manifest digest, snapshot path, and required output path;
- inspect only the acceptance-critical implementation files and narrowly bounded line ranges;
- retain concrete semantic negative probes for each known failure or risk;
- use parent-owned deterministic gate results for full test/build evidence instead of rerunning broad suites;
- forbid cache/environment/parent-tree searches, full repository listings, verbose file dumps, and unrelated runtime work;
- require one JSON object with `ACCEPT`, `REJECT`, or `BLOCKED`, exact identity, checks, findings, unavailable evidence, mutations, and effects.

A tested invocation shape is:

```sh
python3 -c 'import sys; sys.stdout.write(open("verifier-brief.md", encoding="utf-8").read())' \
  | timeout 300 codex exec -m openai/gpt-5.6-sol \
      -c model_provider=routera -c model_reasoning_effort=xhigh \
      -s read-only --skip-git-repo-check --ephemeral \
      -o verdict.json - > substantive-stdout.log 2>&1
```

Use unique output paths for every attempt. Hash the brief, route probe, transcript, verdict, snapshot manifest, and candidate manifest. After completion, require a real verdict file or a complete recoverable JSON object with exact candidate identity. Recheck candidate/snapshot integrity after the retry.

## Fail-closed endpoint

If the compact retry also times out, exits without a complete JSON verdict, or reports only a route marker, record `BLOCKED`. Preserve both transcripts and their hashes. Do not interpret the timeout as candidate rejection, and do not launch a third retry or replace the independent verifier with the implementing worker, Hermes, or an uncontracted model.
