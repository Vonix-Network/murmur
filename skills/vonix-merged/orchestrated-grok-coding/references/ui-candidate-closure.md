# UI candidate closure after direct Grok CLI work

Use after a direct custom-provider Grok worker produces a public static UI.

## Identity

Record symlinks without dereferencing external targets: `{path,type:"symlink",target}`. Recompute both the full candidate manifest and a pre-UI/base manifest excluding new UI/result paths. The pre-UI digest must equal the predecessor backend pin before review. Canonical pin hashing omits the top-level `pin_digest`; any digest-procedure correction creates a successor pin.

## Parent gates

Independently run:

- JavaScript syntax and source/API/security checks.
- Disposable static HTTP checks for every shipped asset.
- A fixture-backed browser pass for `/wiki` and host-root routes, article/search/compatibility transitions, and 390px mobile width. Use clearly labeled synthetic Preview data only.
- Result JSON schema/path/artifact validation and screenshot existence checks.
- Backend regression tests and candidate route activation checks.

Worker exit status, gate prose, and screenshots are evidence only. Read back files and paths before review. A disposable Venary app may pass HTTP assertions while inherited timers keep Node alive; record HTTP results separately from harness quiescence, clean up the process, and do not turn that harness behavior into a production failure.

If the worker stops after partial UI writes, inspect actual paths and resume the same CLI session with a compact finish brief. Do not launch duplicates or report completion without the durable result file.
