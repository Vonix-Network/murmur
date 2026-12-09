<!-- part of the murmur merged skill 'multi-agent-router' (cluster OC13); extracted verbatim from the merged body for on-demand loading -->

## Owner override of the review route

- An owner instruction naming a forbidden reviewer route ("no Gemini", "no delegated reviewer",
  "do everything yourself") is a hard route constraint for that task, not a preference. Stop the
  named route immediately, do not dispatch a substitute, and perform the review in the parent
  profile. Record the constraint in the workstream handoff so a later continuation does not
  silently reintroduce the forbidden route.
- A parent-performed review still needs the same evidence discipline as a delegated one:
  runtime-confirmed vs source-confirmed vs unverified, plus explicit no-effect-authority
  wording. Doing it yourself does not lower the bar.
