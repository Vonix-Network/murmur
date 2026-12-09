---
name: go-windows-release-av-safety
description: Use when shipping Go .exe to Windows users.
license: MIT
author: Oro / Vonix
version: 1.0.1
category: software-development
---

<!-- provenance: hermes-oro:software-development/go-windows-release-av-safety sha256:b112a3ec3cfd8283; conversion: frontmatter-normalised (ZeroClaw Agent-Skills contract); merge seam: none -->
# Go → Windows release: AV safety and metadata

> **Superseded for TUI/CLI app work.** The canonical, maintained home for this
> material is the `hermes-tui-app-development` skill — see its
> `windows-av-false-positives` and `code-protection-and-signing` reference files
> (both live inside that skill, not this one). Load that umbrella first for any
> terminal-app build; this file remains for non-TUI Go releases.

Use when producing a Windows `.exe` from Go that end users will download and run.

## The trap: `garble -literals` looks like malware

`garble -literals` encrypts every string literal and emits a runtime decrypt pump
plus large obfuscated data tables. AV heuristics score exactly that shape as a
**self-decrypting payload**. Measured result: Microsoft Defender flagged a clean
Bubble Tea TUI as `Trojan:Win32/Gracing!` (Severity: Severe, removed
mid-download) and the binary tripled in size.

Measured on identical source (Go 1.27, Bubble Tea v2 app):

| Build | Project symbols visible | Obfuscated-literal blobs | Size |
|---|---|---|---|
| `go build -s -w` | ~180 | 0 | 9.4 MB |
| `garble -tiny` | **0** | **0** | **8.9 MB** |
| `garble -literals -tiny` | 0 | **5** | 24.8 MB |

**Rule: use `garble -tiny` WITHOUT `-literals`.** Identifier renaming is what
removes code structure; `-literals` buys little (strings must be recoverable at
runtime anyway) and costs a malware signature plus 3x size.

Diagnostic that proves it locally (no Defender needed):

```bash
# Count large base64-ish blobs - the packed-loader signature
strings -n 8 app.exe | grep -cE '^[A-Za-z0-9+/]{200,}'
# Count leaked project symbols
strings app.exe | grep -cE 'yourmodule/internal|YourFuncName'
```

Target: **0 blobs, 0 symbols.**

## Embed a version resource AND the manifest

An unsigned console binary with no publisher, no version resource and no
execution-level declaration is indistinguishable from an unpacked loader.

```bash
go install github.com/josephspurrier/goversioninfo/cmd/goversioninfo@latest

goversioninfo -platform-specific=false \
  -manifest ./packaging/app.exe.manifest \
  -o ./cmd/app/resource_windows_amd64.syso \
  versioninfo.json
```

Go picks up `*.syso` in the main package automatically. **Delete the `.syso`
after the build** so a stale resource never leaks into a non-Windows target.

### versioninfo.json needs the RIGHT schema

A flat `{"Version":..., "StringFileInfo": {"040904B0": {...}}}` produces a
~400-byte stub `.syso` with **no strings in it** and fails silently. The required
shape is:

```json
{
  "FixedFileInfo": {
    "FileVersion": {"Major":1,"Minor":0,"Patch":0,"Build":0},
    "ProductVersion": {"Major":1,"Minor":0,"Patch":0,"Build":0},
    "FileFlagsMask":"3f", "FileFlags ":"00", "FileOS":"040004",
    "FileType":"01", "FileSubType":"00"
  },
  "StringFileInfo": {
    "CompanyName":"Your Co", "FileDescription":"...", "FileVersion":"1.0.0.0",
    "InternalName":"app", "LegalCopyright":"...", "OriginalFilename":"app.exe",
    "ProductName":"App", "ProductVersion":"1.0.0.0"
  },
  "VarFileInfo": {"Translation": {"LangID":"0409","CharsetID":"04B0"}}
}
```

Verify it actually landed (strings are UTF-16LE in the PE):

```bash
python3 -c "d=open('app.exe','rb').read(); print(d.count('Your Co'.encode('utf-16-le')))"
```

### Verification pitfall: the two parts use DIFFERENT encodings

The version resource is stored **UTF-16LE**. The embedded application manifest is
stored as raw **ASCII XML**. Grepping the whole PE for a manifest marker with
UTF-16 returns 0 and looks like the manifest is missing when it is present.

Check each part with its own encoding:

```python
d = open('app.exe','rb').read()
# version resource
assert d.count('Your Co'.encode('utf-16-le'))
# manifest
assert d.count(b'requestedExecutionLevel level="asInvoker"')
```

Do NOT trust a single-encoding grep. A "missing manifest" result from a UTF-16
probe on an ASCII-embedded manifest is a false negative.

## Manifest schema pitfalls

- **Exactly ONE top-level `<application>`.** `longPathAware` and `dpiAwareness`
  go inside it under a single `<windowsSettings>`. Splitting them into sibling
  `<application>` elements (or using an `asmv3:` prefix) makes the loader reject
  or silently ignore the whole manifest.
- Declare `<trustInfo>` then `requestedExecutionLevel level="asInvoker"`.
- **Never set GUI subsystem (`-H windowsgui`) for a TUI** - it breaks console
  attachment for terminal apps.
- `-buildmode=exe` is unnecessary for a normal main package.

Always set `CGO_ENABLED=0` explicitly on every target for reproducible pure-Go
builds.

## What does NOT fix an AV detection

Renaming the `.exe`, changing the download filename, zipping it, adding README
warnings, or moving it to another CDN. Scanners read the executable, not the
wrapper.

## If a detection persists after removing `-literals`

The remaining cause is **publisher reputation**, not shape. The reliable fix is
**Authenticode signing**:

```bash
osslsigncode sign -certs cert.pem -key key.pem -n "App" -i https://example.com \
  -in app.exe -out app-signed.exe
osslsigncode verify app-signed.exe
```

OV cert is roughly $200-400/yr; EV clears SmartScreen immediately. Unsigned
builds still show "Windows protected your PC" until reputation accrues.
Metadata and manifest changes do not substitute for signing.

Submitting the detected hash to Microsoft's file-submission portal does give an
automated verdict immediately, with analyst review in days (2h only for priority
cases). Worth doing once, but not a release strategy.

## Verification without Windows

You cannot run Defender from Linux/WSL. Prove what you can:

1. `file app.exe` -> valid PE32+, **console** subsystem. Confirm the subsystem
   numerically: read the optional header at offset 68, expecting `3` (CUI).
   `2` means GUI, which would break a TUI's console attachment.
2. Blob count and symbol-leak count both 0 (above).
3. Version resource present (UTF-16LE) AND manifest present (ASCII) - see the
   encoding pitfall above; check each with its own encoding.
4. `objdump -h app.exe | grep rsrc` -> non-trivial `.rsrc` section.
5. Run the Linux build under a PTY to prove the app itself is sound.

State plainly that the Defender verdict itself requires a real Windows VM.

## Shipping a TUI you never looked at

A green `go build` and a passing test suite prove compilation, not appearance.
On this project three defects reached the owner because the work was verified
only by building it:

1. an obfuscation flag that made the binary look like a trojan,
2. a manifest that was wired into the docs but never into the build,
3. bordered panels whose right edge detached on narrow terminals.

Each was invisible to `go test` and obvious the moment the screen was rendered.

**Before reporting any TUI/CLI work done, render it:**

```bash
# ANSI-aware PTY render; strip escapes to read the real layout
timeout 10 script -qec ./app /dev/null \
  | sed 's/\x1b\[[0-9;?]*[a-zA-Z]//g; s/\r//g' | grep -v '^$'
```

Also render at the widths that break layout (80, 60, 40, 20 columns), not just
the default. Bubble Tea needs a real TTY: piping stdin without `script` fails
with `could not open TTY`, which is not an app defect.

For bordered content, never fix a frame width with `Style.Width(N)` while the
content may exceed N - the text wraps, the border does not, and the corners
detach. Wrap the content to the inner width *first*, then let the border size
itself, and assert every rendered line has equal visible width in a test.
