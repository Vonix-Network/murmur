<!-- part of the murmur merged skill 'doc-writer' (cluster OC6); extracted verbatim from the merged body for on-demand loading -->

## Safe replacements

| Internal wording | Public replacement |
|---|---|
| “No deployment or activation is performed by this workflow.” | “The release includes the CI-built artifacts and `SHA256SUMS` for download verification.” |
| “Server restart/activation is an operator action outside this workflow.” | “Place the matching artifact in the server’s `mods/` directory, then start or restart the server normally.” |
| “Earlier candidate evidence is not reused.” | “The tag-triggered workflow builds and packages all supported lanes for this release.” |
| “Verification boundary” | “Included with this release” or “Release notes” |

Do not remove genuine user-facing installation steps merely because they mention starting, stopping, or restarting a server. Remove the internal accounting language around those steps.
