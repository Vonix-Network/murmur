# Windows AV false positives on Go binaries

Use when a shipped `.exe` is detected by Defender/SmartScreen, when preparing a
Windows release for end users, or when choosing an obfuscation recipe.

## The trigger: `garble -literals`

`garble -literals` encrypts every string literal and emits a runtime decrypt pump
plus large obfuscated data tables. AV heuristics score exactly that shape as a
**self-decrypting payload** — the classic packed-loader signature.

Measured on identical source, same toolchain:

| Build | Own symbols visible | Packed-loader blobs | Size |
|---|---|---|---|
| `go build -s -w` | ~180 | 0 | 9.4 MB |
| `garble -tiny` | **0** | **0** | 8.9 MB |
| `garble -literals -tiny` | 0 | **5** | 24.8 MB |

**Rule: `garble -tiny` WITHOUT `-literals`.** Identifier renaming is what removes
code structure; literal encryption buys almost nothing (the plaintext must be
recoverable at runtime anyway) and costs a malware signature plus ~3x size. A
sudden 3x size jump on a Windows binary is itself the tell that `-literals` is on.

## Diagnostic that needs no Defender

```bash
# Packed-loader shape: large base64-ish blobs. Expect 0.
strings -n 8 app.exe | grep -cE '^[A-Za-z0-9+/]{200,}'
# Leaked project symbols. Expect 0.
strings app.exe | grep -cE 'yourmodule/internal|YourFuncName'
```

Target: **0 blobs, 0 symbols.** Confirm these on the shipped artifact, not only on
an intermediate build.

## Embed a version resource AND the manifest

An unsigned console binary with no publisher, no version resource and no
execution-level declaration is indistinguishable from an unpacked loader. Give
scanners a concrete identity.

```bash
go install github.com/josephspurrier/goversioninfo/cmd/goversioninfo@latest

goversioninfo -platform-specific=false \
  -manifest ./packaging/app.exe.manifest \
  -o ./cmd/app/resource_windows_amd64.syso \
  versioninfo.json
```

Go picks up `*.syso` in the main package automatically. **Delete the `.syso`
after the build** so a stale resource never leaks into a non-Windows target.

### versioninfo.json needs the right schema

A flat `{"Version":..., "StringFileInfo": {"040904B0": {...}}}` produces a
~400-byte stub `.syso` with **no strings in it**, and it fails silently. The
required shape is:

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

Generate the `.syso` and check its SIZE before building: a ~400-byte output means
the schema was wrong. A correct resource with version strings is ~1.2 KB.

### Verification pitfall: the two parts use DIFFERENT encodings

The version resource is stored **UTF-16LE**. The embedded application manifest is
stored as raw **ASCII XML**. Grepping the whole PE for a manifest marker with a
UTF-16 probe returns 0 and looks like the manifest is missing when it is present.
Check each part with its own encoding:

```python
d = open('app.exe','rb').read()
assert d.count('Your Co'.encode('utf-16-le'))                          # version resource
assert d.count(b'requestedExecutionLevel level="asInvoker"')          # manifest
```

Do NOT conclude "manifest missing" from a single-encoding grep — that is a false
negative, and chasing it wastes a rebuild cycle.

## Manifest schema pitfalls

- **Exactly ONE top-level `<application>`.** `longPathAware` and `dpiAwareness` go
  inside it under a single `<windowsSettings>`. Splitting them across sibling
  `<application>` elements (or using an `asmv3:` prefix) makes the loader reject
  or silently ignore the whole manifest.
- Declare `<trustInfo>` then `requestedExecutionLevel level="asInvoker"`.
- **Never set GUI subsystem (`-H windowsgui`) for a TUI** — it breaks console
  attachment for a terminal app.
- `-buildmode=exe` is unnecessary for a normal main package and does not affect
  AV detection.

## Verify the PE without Windows

```bash
file app.exe                       # expect PE32+ ... (console)
```

Confirm the subsystem numerically — read the optional header at offset 68 and
expect `3` (CUI). `2` means GUI, which would break a TUI's console attachment.

```python
import struct
d = open('app.exe','rb').read()
pe  = struct.unpack_from('<I', d, 0x3c)[0]
sub = struct.unpack_from('<H', d, pe + 24 + 68)[0]
assert sub == 3, f"subsystem {sub}: 2=GUI breaks a TUI, 3=CUI is correct"
```

Beware hand-rolling PE section-header parsing to locate `.rsrc` — an off-by-one
in the optional-header size yields garbage section names. Prefer `objdump -h`, or
the string/encoding probes above, over hand-computed offset math.

## What does NOT fix a detection

Renaming the `.exe`, changing the download filename, zipping it, adding README
warnings, or moving it to another CDN. Scanners read the executable, not the
wrapper.

Corollary: an upload/CDN platform may ALSO refuse to carry the file. Discord
blocks executable attachments it suspects, so a flagged `.exe` can fail to reach
the owner at all. When that happens, say so plainly rather than assuming the
build is bad — and deliver via an archive if a copy is still needed.

## If a detection persists after removing `-literals`

The remaining cause is **publisher reputation**, not build shape. Metadata and
manifest changes do not substitute for signing. The reliable fix is Authenticode
signing (see `references/code-protection-and-signing.md`).

Submitting the detected hash to Microsoft's file-submission portal gives an
automated verdict immediately; analyst review takes days (2h only for priority
cases). Worth doing once, but not a release strategy.

## What to tell the owner

State plainly which of the two situations you are in and that you cannot run
Defender from Linux/WSL — the Defender verdict itself requires a real Windows
machine. Report what you CAN prove: blob count, symbol leak, PE subsystem,
embedded metadata. Do not claim the AV problem is fixed until the owner confirms
on Windows.
