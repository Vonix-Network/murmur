# Owner authority and evidence boundary

For an explicit owner request that names the exact repository, branch/tag/version, and external effect, record that request as owner-effect authority. Do not tell the owner that permission is missing or ask them to re-authorize the same exact scope. Keep the authority record separate from candidate acceptance and evidence status: authorization permits the named effect, while the operating contract still determines which safety, integrity, packaging, runtime, or independent-review gates are mandatory.

When an owner says verification is unnecessary, do not turn that into a permission dispute or silently claim checks passed. Apply the smallest required evidence profile for the risk, report any unavailable boundary briefly, and keep the final effect record exact. For small NeoForge metadata/range changes, the minimum useful static gate includes embedded metadata, strict numeric version parsing, exact companion/helper guards, package closure, final artifact hash, and remote asset byte-for-byte read-back.

If a first candidate is rejected, issue a successor pin rather than editing the rejected candidate in place. Rebuild and re-check the successor artifact before any publication effect.
