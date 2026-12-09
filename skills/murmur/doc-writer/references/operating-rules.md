<!-- part of the murmur merged skill 'doc-writer' (cluster OC6); extracted verbatim from the merged body for on-demand loading -->

## Operating rules

- Start with `git status --short` and preserve unrelated dirty work.
- Never read or print `.env`, private keys, token files, live service config with secrets, DB URLs, or authorization headers.
- Derive commands, config keys, and deployment steps from source or docs.
- Add/update tests when changing behavior, or record manual verification.
- If under `/var/www`, distinguish source from generated live output and verify runtime health after deploy.
