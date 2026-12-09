<!-- part of the murmur merged skill 'doc-writer' (cluster OC6); extracted verbatim from the merged body for on-demand loading -->

## Reference docs (commands, config, API)

- **Lead with the syntax**, then the effect, then the caveats — not a paragraph of
  context first.
- **A command that needs setup gets a copy-pasteable block, not prose describing the setup.**
  Prose is not a command; a reader must reconstruct the invocation, and the natural reading
  is the bare one. Measured: a release document described four required environment
  variables in a paragraph, so anyone running the stated `cargo test --workspace` saw two
  suites fail on their own preconditions — 24 and 4 failing tests that looked like product
  defects and were not. Write the `export` lines and the final command as one block.
- **Name the failure each precondition prevents.** "Needs `CARGO_TARGET_DIR` set" is a fact;
  "without it the suite refuses to create directories under `/tmp` and 24 tests panic" is a
  reason the reader will not skip the step. Where an unset variable conflicts with advice
  given elsewhere in the same document (a deploy note saying to unset it), say so at the
  point of conflict rather than leaving the two instructions to fight.
- **Document a known flake where the reader will hit it**, with the distinguishing evidence:
  which test, what it prints, whether it passes in isolation, and the conclusion. A
  documented flake is a time-saver; an undocumented one is a false defect report.
- **Every default you state must be the shipped default**, read from the
  config/schema, not from the docs you are replacing.
- **Ranges and validation are part of the contract.** If the code rejects 0, say so;
  do not describe an idealised range the validator does not enforce.
- **Show the real error message verbatim** for failure modes an operator will hit.
  Copy it from the resource bundle; do not paraphrase.
- **Cross-reference by what the reader is trying to do**, not by feature name.
