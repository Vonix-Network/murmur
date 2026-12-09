<!-- part of the murmur merged skill 'web-researcher' (cluster OC5); extracted verbatim from the merged body for on-demand loading -->

## Source notes

These two documents shipped with the grounded-citations skill (supports `platforms: linux, macos, windows`; related skills: arxiv, pdf, reddit-reading, rss-feeds, youtube-content). They explain where a rendered block belongs and why the numbering scheme is shaped this way.

### Citation formats per output target

The ledger is format-agnostic: `sources.py render --style ...` emits the block,
this file says where it goes and what the inline marker looks like.

#### Markdown / chat answers

Inline `[n]` immediately after the sentence. Block at the end:

```
