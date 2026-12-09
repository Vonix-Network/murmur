<!-- part of the murmur merged skill 'knowledge-base' (cluster OC12); extracted verbatim from the merged body for on-demand loading -->

## Rule 6: index derived content the agent will be asked about

Static wiki pages answer "what is X". Structured questions ("how do I craft/obtain Y") need
rows in the **searchable recipe/item table**, keyed by the pack slug and carrying a
human-readable `ingredients_text` plus a `search_text` for FTS. Without this the agent
returns unrelated mods' recipes. Verify by calling the real search tool afterwards.
