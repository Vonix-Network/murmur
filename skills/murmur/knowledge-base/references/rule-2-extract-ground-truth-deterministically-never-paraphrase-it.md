<!-- part of the murmur merged skill 'knowledge-base' (cluster OC12); extracted verbatim from the merged body for on-demand loading -->

## Rule 2: extract ground truth deterministically, never paraphrase it

Write an extractor that reads the source and emits JSON: jar/POM metadata, config JSON,
custom data files, registry dumps. Every emitted fact must be copied from a source file.
Resolve display names from the project's own registry dump rather than inventing them.
If a value is absent, emit "not recorded" — never a plausible filler.

- **Parse a structured manifest with a real parser, never a regex over it.** A format that
  repeats the same key in several blocks (`modId` appears once in `[[mods]]` and again in
  every `[[dependencies.*]]` entry) gives a regex whichever match comes first. Measured
  consequence: a mod was published under `modid: neoforge`, so a player asking about the
  modloader would have been told it is a flower mod. Use `tomllib` / `serde` and read the
  identity block only; keep every entry of a multi-mod jar; look inside nested/jar-in-jar
  archives; and report a jar whose identity cannot be resolved instead of guessing one.
- **A build placeholder is not a version.** `${file.jarVersion}` means the author's Gradle
  expansion never ran. Publishing it as a version is a false claim; say "not recorded in the
  jar manifest".
- **Count distinct ids, do not count files.** A jar set of 140 files carried **141** distinct
  mod ids because one jar shipped two mods. Quote the resolved count and how you got it.
- **Cross-check any number you derived a second way before publishing it.** A regex-extracted
  mod count and a TOML-parsed one differing by seven is the tell that the parser, not the
  data, is wrong.
