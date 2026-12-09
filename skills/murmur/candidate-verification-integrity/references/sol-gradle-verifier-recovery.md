# Exact Sol verification with restricted Gradle environments

Use this reference when an exact pinned candidate needs an independent Codex/Sol review and the required clean Gradle gate is blocked by verifier-environment state rather than candidate code.

## Contract

- Keep the candidate pin, packet, artifact, route, and reviewer role unchanged. A verifier-workspace repair does not create a successor pin when candidate identity and scope are unchanged; a source, artifact, packet, prompt, route, or authority change does.
- Treat `FileNotFoundException`/read-only Gradle locks, symlink-escape write denial, and Gradle loopback `SocketException: Operation not permitted` as verification-environment blockers, never as candidate defects and never as evidence of acceptance.
- Try the managed disposable workspace first. Preserve the frozen packet read-only, keep the source mirror parent-prepared and hash-bound, and write only to explicitly generated roots.

## Protected Routera/Codex injection

Use the approved protected secret-scope path. A launcher may retrieve `ROUTERA_CODEX_KEY` inside a short-lived child and immediately inject it into the Codex environment, but must never parse a credential-bearing config file, print the value, persist it, or include it in a prompt/log. Use a fixed-marker route probe before the substantive review and read back the transcript header and marker. Require the exact route identity `codex exec` + provider `routera` + model `openai/gpt-5.6-sol`; aliases, Luna, model strings in prompts, and clean transport exits are not proof.

The launcher shape is intentionally narrow:

```text
get protected key through the secret scope
set child-only ROUTERA_CODEX_KEY/HOME/CODEX_HOME
exec Codex with the fixed marker or pinned review brief
capture only sanitized stdout, structured output, and route identity
```

If the secret-scope binding is unavailable, stop with a route blocker. Do not fall back to config scraping or broad filesystem searches.

## Writable Gradle home

A symlink from a verifier-local `GRADLE_USER_HOME` to a host cache can be readable but still fail when the sandbox rejects writes through the escaped target. Use a fresh local home under the allowed disposable area, such as `/tmp/<run>-gradle-home`, and copy the required pinned Gradle distribution into its local `wrapper/dists` tree. Make only that disposable home writable. Do not copy or expose unrelated credential/config trees merely to reuse caches; a clean dependency download is preferable to a secret or scope violation.

Run the exact project command with the pinned toolchain and record cwd, exit code, and complete observed result:

```text
JAVA_HOME=/usr/lib/jvm/java-17-openjdk-amd64 \
GRADLE_USER_HOME=/tmp/<run>-gradle-home \
./gradlew --no-daemon clean test build
```

Do not substitute `test` output from a parent or worker when the independent command has not reached project tasks. Once the local distribution launches, a later loopback/daemon denial is still a blocker until an explicitly contained fallback is used.

## Controlled fallback after loopback denial

If the managed Codex sandbox denies the Gradle daemon socket, use one fresh same-pin invocation in an externally controlled disposable verifier workspace only when all of these hold:

1. the frozen packet is read-only and outside mutation scope;
2. the source mirror is a fresh parent-owned copy with a complete per-file manifest and pre/post hashes;
3. the exact artifact is copied and hashed before and after;
4. generated roots are explicitly declared (`build/`, `.gradle/`, `run/`, `run-server/`, and any project log root); and
5. the structured verdict records the fallback mode, source/packet mutation status, exact route, and effect authority.

Use the fallback to overcome the verifier harness boundary, not to widen candidate scope or authorize network/production effects. If source or packet hashes drift, discard the verdict and do not restore-and-accept silently.

## Project-generated log boundaries

Some test suites write or rotate `logs/` in the project root, including files that are also carried as frozen runtime evidence. Do not let test logging mutate the immutable evidence packet. Prepare the mirror with runtime evidence logs validated directly from the frozen packet and an empty `logs/` directory reserved as generated output. Maintain two explicit lists:

- source/config/test/resource files whose hashes must remain unchanged during the build;
- frozen evidence logs whose hashes are checked only in the packet and whose contents are not replaced by generated test logs.

Exclude only the declared generated `logs/` root from source-drift checks; do not use a broad wildcard that hides code, resources, metadata, or reports. Read and hash the frozen runtime logs separately, and record that they were not substituted by generated test output.

## Final acceptance closure

After Sol returns a complete structured verdict:

1. parse the JSON and require exact pin, artifact, route, read-only/effect-withheld status, fresh gate results, findings, limitations, and a final verdict marker;
2. rehash the live candidate against every pinned candidate entry, recompute the canonical pin digest, compare branch/HEAD/tree and the raw `git diff --binary` digest (do not use `.strip()` before hashing), and rehash the exact artifact;
3. require no open blockers, no packet/source drift, and independent fresh build/test/scan evidence;
4. write a parent-owned acceptance record outside the candidate source tree, then read it back and verify its key fields and hash; and
5. keep deployment, publication, upload, restart, credential, billing, DNS, and production-world effects explicitly withheld.

A fresh build JAR whose only differences from the pinned artifact are manifest/ZIP timestamps is a reproducibility residual, not a substitute for the pinned artifact. Report it separately and continue auditing the exact pinned artifact.
