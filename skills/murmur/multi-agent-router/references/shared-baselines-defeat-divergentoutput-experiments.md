<!-- part of the murmur merged skill 'multi-agent-router' (cluster OC13); extracted verbatim from the merged body for on-demand loading -->

## Shared baselines defeat divergent-output experiments

Running N workers on one brief to compare their interpretations only works if the inputs are
divergent. Copying one asset directory into every lane — including the rejected site's
`site.css` and its palette — produced four near-identical designs, three of which reused the
forbidden accent exactly. The models did not converge; the brief handed them the same design
system, one font, one adjective set, and one hero image.

For a genuine A/B/C/D design sweep:

- **Strip the prior artifact** from each workspace before dispatch. Delete the old
  stylesheet and script, and say in the brief that they were removed deliberately so the
  previous design cannot bias the output.
- **Assign mutually exclusive identities** — one light/paper lane, one cold-terminal lane,
  one bright-SaaS lane — and name the *forbidden* palette explicitly per lane, not just the
  desired one. "Warm brown-black, not navy" is a testable instruction; "make it premium" is
  not.
- **State the failure test**: "if your page could be mistaken for another lane's, you have
  failed the brief."
- Verify divergence by hashing the outputs and by scanning each for the forbidden colours,
  not by eyeballing that they look different.
