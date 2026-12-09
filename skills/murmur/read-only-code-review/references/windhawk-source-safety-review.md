# Windhawk and injected Windows-mod source-safety review

Use this branch for a single-file Windhawk C++ mod or similar injected desktop customization where the owner asks whether the source is safe, benign, or worth hardening. This is a read-only source review: it does not approve a compiled DLL, packaging, signing, or supply-chain provenance.

## 1. Pin the exact candidate

Record:

- exact local path or immutable public raw URL;
- full-file SHA-256, byte/line scope, and dirty/redaction state;
- visible metadata (`@id`, version, author, `@include`, compiler options);
- whether the source is the official copy, a fork, or a pasted/redacted excerpt.

If README/settings blocks are replaced by placeholders such as `/*...*/`, do not call that file the complete official source. Review the available C++ body, but tell the owner to use the complete official source for installation.

## 2. Static threat sweep

Read the entire candidate, not only its metadata or advertised behavior. Search and trace for:

- network APIs, URLs used as code/data endpoints, sockets, HTTP clients, and outbound logging;
- file writes, registry writes, services, scheduled tasks, autorun, and other persistence;
- process or shell execution (`CreateProcess`, `ShellExecute`, `WinExec`, `system`, and equivalents);
- keyboard, raw-input, clipboard, credential, token, browser, or secret access;
- remote-memory allocation/writes, remote threads, token privilege changes, and injection;
- obfuscation, encoded payloads, dynamic symbol resolution outside the advertised dependency path, and hidden child processes.

Classify expected Windows APIs separately from suspicious behavior. For a visual mod, DWM, Direct2D/GDI, UI Automation, window enumeration, `PrintWindow`, bounded process-name queries, and local worker threads may be functional necessities; they still require privacy and stability review.

## 3. Windhawk-specific checks

Treat `@include *` as a broad in-process trust boundary. Trace every hook and identify the calling process, target window, and cross-process trigger path. Check:

- whether the mod captures full window pixels and how long those pixels remain in memory;
- whether snapshot/cache state is bounded by bytes, windows, or only eventual cleanup;
- worker registration versus unload signaling, join/drain behavior, and any hard timeout before DLL unmapping;
- every GDI, COM, D2D, window, allocation, and timer result before dereference or state mutation;
- `HWND` reuse and whether cached state is bound to a stronger identity than a reusable handle;
- thread priority, synchronous UI Automation/`PrintWindow` work, and worst-case geometry/resource use;
- temporary window properties and whether pre-existing values are preserved;
- actual `@include`/`@exclude` behavior versus the mod's own per-owner-window exclusion settings.

Report confirmed crash/privacy/resource defects as engineering risks, not malware indicators. A mod can be likely benign yet unsafe to run broadly.

## 4. Provenance and independent Sol review

For a consequential owner-facing verdict, compare the functional source body to the current official raw source when a public repository is supplied, but do not treat a matching source body as proof of a compiled artifact. Record the reference URL and commit/branch identity.

If the owner asks whether Sol agrees, run actual independent Sol rather than inferring agreement:

1. Freeze the exact candidate hash and a read-only JSON review brief.
2. Prove the intended route with a bounded non-sensitive probe first. For the default Codex route, use the exact model `openai/gpt-5.6-sol`, then record the transcript header's actual provider.
3. Run a fresh candidate-pinned review in an isolated read-only directory:

   ```text
   codex exec -m openai/gpt-5.6-sol -s read-only \
     --skip-git-repo-check -C <review-dir> \
     -o <verdict-output> - < review-brief
   ```

4. Require the verifier to independently hash the candidate, read all lines, search the threat surface, distinguish malicious indicators from stability/privacy risks, and return structured JSON with `MUTATIONS_MADE=false`.
5. Parent-validate the JSON, candidate hash, model/provider header, output path, and scope. A Sol self-report, transport success, or model name alone is not a verdict.

Use bounded verdict language: `LIKELY_BENIGN` means no malicious indicators were found in the exact source; it does not mean no crash risk, no sensitive in-memory capture, no runtime incompatibility, or safe supply chain.

## 5. Owner guidance after review

For personal testing, prefer the official Windhawk listing and unchanged official source before forking. Start with launch animation disabled, multi-monitor and auto-hide-taskbar features disabled, moderate duration/tile settings, and explicit exclusions for sensitive or unstable apps.

For a custom fork, keep the official installation untouched; use Windhawk editing mode's `mod.wh.cpp`, preserve the complete metadata/readme/settings blocks, change `@id`/`@name` for a distinct fork, compile with the Windhawk sidebar or `Ctrl+B`, and re-run the exact-source review before enabling it. Never install a redacted/pasted excerpt as though it were the complete official mod.

## Stop conditions

Stop or downgrade the claim when the candidate hash mismatches, source sections are missing, the official reference cannot be distinguished from a fork, protected data enters an unapproved review route, Sol route proof is missing, verifier output is partial/malformed, or the review only covers a compiled artifact without source correspondence.
