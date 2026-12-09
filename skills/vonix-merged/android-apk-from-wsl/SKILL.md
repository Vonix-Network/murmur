---
name: android-apk-from-wsl
description: Build a signed Android APK on WSL without sudo.
license: MIT
author: Hermes Agent
version: 1.0.0
category: software-development
---

<!-- provenance: hermes-oro:software-development/android-apk-from-wsl sha256:9ecb98590fea000e; conversion: frontmatter-normalised (ZeroClaw Agent-Skills contract); merge seam: none; dropped frontmatter keys: platforms -->
# Build an Android APK on WSL without sudo

## When to Use

- The owner asks for an APK, an Android app, or "make this installable on my phone".
- A WSL/Linux dev box has no JDK, no Android SDK, and no passwordless sudo.
- A web app needs a native mobile shell (WebView wrapper) — see the wrapper-vs-
  native section below before committing to this shape.

Everything below installs into `$HOME` and needs no root.

## 1. Userspace toolchain (all three are required)

```bash
mkdir -p ~/android-build && cd ~/android-build

# JDK 17 - Android's Gradle plugin does not accept 21+ cleanly for older AGP,
# and Temurin 17 is the safe default.
curl -sL -o jdk.tar.gz "https://github.com/adoptium/temurin17-binaries/releases/download/jdk-17.0.13%2B11/OpenJDK17U-jdk_x64_linux_hotspot_17.0.13_11.tar.gz"
tar xzf jdk.tar.gz

# Android command-line tools
curl -sL -o cmdline.zip "https://dl.google.com/android/repository/commandlinetools-linux-11076708_latest.zip"

# Gradle (matching the AGP you will use)
curl -sL -o gradle.zip "https://services.gradle.org/distributions/gradle-8.7-bin.zip"
```

### Pitfall: `unzip` is often not installed and you cannot apt-get it
Do not assume it exists. Extract with Python, then **restore the executable bit** —
`extractall` loses file modes, which surfaces as the confusing
`sdkmanager: Permission denied`.

### Pitfall: the tools zip double-nests
The archive root is `cmdline-tools/`, so extraction yields
`.../latest/cmdline-tools/bin/sdkmanager`. `sdkmanager` **requires** its path to
end in `cmdline-tools/latest/`. Flatten it and fix modes:

```bash
cd sdk/cmdline-tools
mkdir -p latest
python3 -c "import zipfile; zipfile.ZipFile('../../cmdline.zip').extractall('latest')"
mv latest/cmdline-tools/* latest/ && rmdir latest/cmdline-tools
chmod +x latest/bin/*
```

### Pitfall: Gradle's tarball also needs `chmod +x bin/gradle`

## 2. Install SDK packages

```bash
export JAVA_HOME=$HOME/android-build/jdk-17.0.13+11
export PATH=$JAVA_HOME/bin:$PATH
export ANDROID_SDK_ROOT=$HOME/android-build/sdk
SM=$ANDROID_SDK_ROOT/cmdline-tools/latest/bin/sdkmanager
yes | $SM --sdk_root=$ANDROID_SDK_ROOT --licenses
$SM --sdk_root=$ANDROID_SDK_ROOT "platform-tools" "build-tools;34.0.0" "platforms;android-34"
```

A helper script exporting those three variables is worth committing — every
later command needs them, and forgetting one produces misleading errors.

## 3. Build

```bash
cd <project>
$HOME/android-build/gradle-8.7/bin/gradle assembleDebug --no-daemon
```

## 4. Verify the APK — a build exit code is NOT proof

Gradle can exit 0 and still emit an unusable artifact. Check all four:

```bash
APK=app/build/outputs/apk/debug/app-debug.apk
stat -c%s "$APK"
$ANDROID_SDK_ROOT/build-tools/34.0.0/aapt2 dump badging "$APK" | head -8
$ANDROID_SDK_ROOT/build-tools/34.0.0/apksigner verify --print-certs "$APK" | head -3
python3 -c "import zipfile; z=zipfile.ZipFile('$APK'); print('integrity:', z.testzip() is None); n=z.namelist(); print('dex:', [x for x in n if x.endswith('.dex')]); print('arsc:', 'resources.arsc' in n)"
```

Expect a debug cert (`CN=Android Debug`); fine for sideloading.

## Pitfall: editing after building does not change the shipped APK
If you repoint a constant (e.g. the game URL) in the source, rebuild **and
re-verify the hash**. Confirm the constant is in the source *and* that the APK
hash changed — never hand over a binary you assume was rebuilt.

## WebView wrapper specifics

- `javaScriptEnabled = true`
- **`domStorageEnabled = true`** — easy to miss; a game keeping its session
  token in `localStorage` silently fails to stay logged in without it.
- `mediaPlaybackRequiresUserGesture = false`
- keep-screen-on flag; intercept the back button to go back in the `WebView`
  before finishing the activity; `configChanges` in the manifest so rotation
  does not reload the page.

**Plain HTTP is blocked by default since Android 9.** For a LAN dev server add
`res/xml/network_security_config.xml` with `cleartextTrafficPermitted="true"`
for the specific host/IP and reference it from the manifest. Better: serve over
HTTPS (a `cloudflared` quick tunnel does this free — see `live-preview-share`)
and skip the exemption entirely. Bonus: a page on HTTPS makes
`new WebSocket(location.host)` upgrade to `wss://` automatically.

## Wrapper vs native — ask before building, and do not default to the wrapper

A WebView shell is a legitimate cheap option, but **only when the owner asked for
a mobile shell**. If the owner says "make an app" for a game, they may want the
game itself. Building a wrapper and handing it over as "the app" reads as a
miss — the owner's words were *"I wanted a game made for it not just a webview."*

Decide the shape up front:

| Ask | Build |
|---|---|
| "put my site on my phone" | WebView wrapper (this skill, below) |
| "make an app for the game" | **Native client** — Compose UI, own engine |
| "a full game" | Native **with its own rules engine, bundled card data, and AI opponent** — playable offline |

A native client is a bigger job: the game logic, data, and an AI opponent must
all move onto the device. Do not assume the server-backed client satisfies
"full game".

### Making the full-game port tractable
The cheapest path is usually to **port an existing, already-portable rules
engine** rather than write new logic. Check first: a well-written engine can be
pure, dependency-free JS that hangs itself on `globalThis` — that file can be
ported line-by-line (or embedded via QuickJS) with near-zero behaviour drift.

**Port the server's test suite too.** That is what makes the port trustworthy:
turn each server check into a JVM test (`gradle test`) so the ported engine is
verified against known-correct behaviour rather than vibes. Also add a
simulation test (N≥100 AI-vs-AI matches) asserting every match terminates and no
player ever ends a turn with an affordable legal move unused — that catches AI
stalls, which unit tests never see.

## Pitfall: `gradle` exit status is hidden when you pipe it

`gradle ... 2>&1 | tail -5` returns **tail's** exit code, so a FAILED build looks
like success (and vice versa). Never trust the piped status. Read the machine
output instead:

```bash
python3 - <<'PY'
import glob, xml.etree.ElementTree as ET
for f in glob.glob('app/build/test-results/**/*.xml', recursive=True):
    r = ET.parse(f).getroot()
    print(f"tests={r.get('tests')} failures={r.get('failures')} "
          f"errors={r.get('errors')} skipped={r.get('skipped')}")
    for tc in r.iter('testcase'):
        if list(tc.iter('failure')) + list(tc.iter('error')):
            print('  FAILED:', tc.get('name'))
PY
```

Use `--rerun-tasks` when you need a trustworthy fresh run rather than up-to-date
cached results.

## Pitfall: a failing rules test may be a TEST bug, not an engine bug

Before reporting an engine defect, check the test's premises. Real example: a
burn test set the target to full HP, but the burn move *also* deals 190 damage,
so the target was KO'd and could never be observed carrying the status. The
engine was correct.

Diagnose by planting a temporary test that **prints intermediate state**
(move text, damage dealt, resulting HP, statuses). Within one run that
distinguishes "the engine is wrong" from "the scenario never happened" — far
faster than reasoning about it. Delete the diagnostic afterwards.

When a scenario needs a survivor, the established convention is to give the
target a large HP pool (e.g. `cur = 9999`) so the effect under test is
observable — not to weaken the assertion.

## What you cannot verify here

A headless box has no device and usually no KVM-backed emulator, so you can prove
the APK is **valid, signed, and installable** — not that it **runs**. Say that
plainly instead of implying you tested it, and ask the owner to launch it.

### Getting an emulator (unlocks real visual verification)

`/dev/kvm` is usually present in WSL but owned `root:kvm` mode `660`, and the box
is not in the `kvm` group. `-accel off` does **not** bypass this for x86_64
images — the emulator exits with `ProbeKVM: This user doesn't have permissions to
to use KVM (/dev/kvm)`.

Fixing it needs root, so ask the owner for exactly one command:

```
wsl -u root usermod -aG kvm <user>     # then restart WSL
```

After the command, the already-running shell may still lack the new supplementary group. Do not repeat the membership change; launch a fresh WSL process (for example through `wsl.exe -u <user> -- ...`) before checking `/dev/kvm` or starting the emulator. A fresh session should show the `kvm` group and `emulator -accel-check` should report KVM usable.

Once that works you can boot an AVD headless and screenshot the app, which turns
"I built an APK" into "I watched it run" — worth asking for early on any
UI-heavy app, because structural checks (dex present, manifest valid) cannot see
a bad layout.

If the emulator stays unavailable, do NOT quietly ship an unverified UI. Say the
verification gap out loud and offer the owner the chance to look at it.
