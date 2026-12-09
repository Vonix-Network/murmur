---
name: android-emulator-build-gates
description: Use when an APK must build and run headless.
category: software-development
---

<!-- provenance: hermes-oro:software-development/android-emulator-build-gates sha256:1cda0e0c59e25891; conversion: frontmatter-normalised (ZeroClaw Agent-Skills contract); merge seam: none -->
# Android emulator build gates

An APK that assembles is not an app that runs. When the owner asks whether it can open on a desktop, distinguish a Linux/Windows desktop application from an Android emulator: an APK is not a native desktop executable. Check the exact APK's signing state, `adb`/emulator availability, disposable device images, and headless acceleration before proposing runtime proof; do not open a GUI window on the owner's display by default. An unsigned release cannot be installed as-is; a suitable test-signed build is a separate artifact and installation is a separate effect. Drive the actual primary action and setup flow on a disposable headless device when authorized and available, then send screenshots if the owner wants to see it. Permission-dependent service crashes and controls hidden by the keyboard can survive compilation and unit tests.

## 1. Preflight and install a disposable desktop emulator

When the owner explicitly asks to see an APK on their desktop, treat that as authority for a **disposable emulator window and installation of an exact test-signed APK only**, not for changing a physical device, signing a release, deploying a backend, or reaching provider accounts. Confirm which display is the owner's, record the exact APK hash and package identity, and check KVM accessibility, memory, persistent-disk headroom, available SDK/JDK, and whether a system image or AVD already exists. Keep the SDK/AVD under task-owned storage and preserve unrelated windows/processes; start the GUI only after the emulator package, image and exact APK pass their gates.

For a current command-line tools release, read the Linux archive URL **and SHA-256** from the official Android Studio download page, download with TLS, verify the checksum before extraction, and verify ZIP integrity. If extracting with Python `ZipFile.extractall`, restore executable mode on `cmdline-tools/latest/bin/sdkmanager` and `avdmanager` from each ZIP entry's `external_attr >> 16` before invoking them; Python's extractor can leave these vendor scripts non-executable despite a valid archive. Run `sdkmanager --version` as read-back. Install `emulator`, `platform-tools`, and one architecture/API-compatible `system-images;android-<api>;<variant>;x86_64` with `--sdk_root=<owned-sdk>`. Use only existing approved license receipts or obtain the required license decision; never silently pipe automatic acceptance. Read back emulator, image and adb paths and invoke their live help before AVD creation. After installing the SDK, create and boot a disposable AVD, install the exact test-signed APK, verify package/signature and stable app PID, and capture its rendered UI; installed tools alone are not an opened desktop preview. If a stage is unfinished, report that stage without promising the next as completed.

For desktop viewing, run one named AVD on the explicitly authorized display; verify boot, exact installed package/signature, app process and rendered user path. **Prove the app headlessly first, then switch the same AVD to GUI:** the emulator's `-no-window` flag is a startup mode, not a detachable window. Stop only the owned headless PID via `adb -s <exact-serial> emu kill`; verify PID and ports are gone; relaunch that AVD without `-no-window` on the authorized display. Do not launch two writable instances of one AVD. Use an even console port accepted by `emulator -help-port`, reserve its adjacent ADB port, and recheck availability before launch. Keep the unsigned release untouched and use a separately identifiable debug-signed candidate for a disposable test. If installation or startup fails, retain the log and artifact identity, and do not substitute a screenshot or a desktop shell as proof the APK ran.

## 1a. Move the toolchain off tmpfs first

On hosts where `/tmp` is tmpfs (check `df -h /tmp`), a full SDK + AVD exceeds it and
the emulator aborts with `Your device does not have enough disk space to run avd`.
This looks like a card blocker but is a host property you can fix:

```bash
DEST=$HOME/.cache/android-toolchain
for d in jdk sdk gradle gradle-home; do
  [ -d /tmp/android-toolchain/$d ] && [ ! -d $DEST/$d ] && cp -a /tmp/android-toolchain/$d $DEST/ && rm -rf /tmp/android-toolchain/$d
done
echo "sdk.dir=$DEST/sdk" > android/local.properties   # never commit local.properties
```

Moving ~7 GB off tmpfs also frees the RAM it was pinning. Keep `ANDROID_AVD_HOME`
and the AVD data on real disk too.

## 2. Boot headless and wait for real readiness

```bash
emulator -avd zeon -no-window -no-audio -no-boot-anim -no-snapshot \
  -gpu swiftshader_indirect -memory 1536 -port 5558 &
emulator -accel-check          # must say "KVM ... is installed and usable"
```

Poll `adb -s <exact-serial> shell getprop sys.boot_completed` for `1` **and** `init.svc.bootanim` for `stopped`; `adb devices` showing `device` is not booted. A cold boot may take longer than a first estimate, so keep the owned emulator running while CPU and guest state show progress. Scope **every** install, launch, dump, and shutdown command to that verified serial; never let an unqualified `adb` select an owner's physical device. After a GUI relaunch, boot-check and read back the installed package again before starting the Activity.

## 3. Drive the UI without coordinates

The soft keyboard resizes the layout between taps, so any coordinate captured once is
stale by the next field. Re-dump before every action and locate nodes by text:

```python
adb(serial, "shell", "uiautomator", "dump", "/sdcard/u.xml")
adb(serial, "pull", "/sdcard/u.xml", local)
# then parse with ElementTree and tap (x1+x2)//2, (y1+y2)//2
```

Pitfalls that cost real time:
- A field that already holds text **does not expose its `hint`** — match by position
  index instead (e.g. the URL field ships pre-filled).
- `input text` needs `%s` for spaces.
- Hide the keyboard (`keyevent 111`) before dumping, or every bound shifts.
- `keyevent 67` (backspace) in a loop is the reliable clear; `KEYCODE_MOVE_END` first.

## 4. Prove the crash is gone, not just that the app launched

Capture the PID before and after the action and compare. `am start` returning success is only intent delivery; a PID sampled immediately may be empty while the Activity is starting. Wait briefly, then require a stable `pidof <exact-package>`, `dumpsys activity activities` showing the target as `topResumedActivity`, and a fresh UI hierarchy with app-owned controls before calling it launched. If a system-UI not-responding dialog overlays a cold boot, inspect its hierarchy, choose **Wait** on the owned emulator only, and re-dump rather than counting the overlay as the app or terminating unrelated processes:

```bash
PID1=$(adb shell pidof <pkg>); adb shell input tap X Y; sleep 10
PID2=$(adb shell pidof <pkg>)   # equal == no restart
adb logcat -d -b crash          # must be empty
```

Then find the positive evidence in logcat, e.g. `Background started FGS: Allowed`
and `dumpsys activity services <pkg>` → `isForeground=true types=…`. An empty crash
buffer alone does not prove the feature ran.

## 5. Prove backend identity before pairing

`10.0.2.2` reaches the host's loopback from inside the emulator; it does **not** establish which product owns a port. Before pairing, trace the APK's configured base URL to the exact listening PID with `ss -ltnp`, read `/proc/<PID>/exe` and `/proc/<PID>/cwd`, and compare its binary/source identity and auth routes with the candidate the device expects. A `401` proves an auth gate answered, not that the listener is the current backend. If a port is held by an older or different product, STOP; do not request or enter a live owner password, mint a pairing code, or grant a device against it. Do not replace the listener to make the default URL work. For a synthetic test, use a separate disposable compatible backend and a fresh loopback port, then verify the actual pairing request and device-scoped grant with synthetic credentials only. A real-account pairing effect needs its own exact backend, account and device authority.

Use the exact emulator serial for every read and write. Verify the guest can reach the proven host route before blaming the app; `10.0.2.2` from the host itself is not a valid emulator-reachability test. `toybox nc` is often available in the guest, but check its live help. If using HTTP for a disposable fixture, check the APK's network security configuration instead of weakening TLS or the backend auth gate. Never reuse an occupied host port.

## 6. Durable outbound turns need an ambiguous-result gate

Persist an outbound key and request before a network call; local UUIDs or an `Idempotency-Key` header do not prove the server deduplicates. Inspect the exact server route: require atomic durable principal-scoped key/request-hash mapping, acceptance replay, collision refusal, and authoritative reconciliation before automatically retrying an ambiguous POST. Without that contract, retain and block uncertain outcomes, and expose a recovery path. Test 409 retention with a mutation that removes the queued item, verify the mutated suite fails, then restore and rerun. A synthetic loopback emulator test can prove actual app wiring and stable key transmission, not production server deduplication or crash atomicity. Record the exact APK installed, since a later rebuilt APK may have different bytes.

## 7. Report artifact, signing and runtime separately

Inspect the exact APK rather than inferring its state from the Gradle task name. Debug builds are normally debug-signed; a release variant with no signing configuration can be unsigned. Run `apksigner verify --verbose <artifact>` using the installed JDK on the PATH, require exit zero plus a real signing-scheme result and signer count for a test APK, and distinguish signature rejection from a launcher/tool error. Failure to start Java is not proof that the APK is unsigned. A free debug signature is suitable only for a disposable emulator; do not present it as a release identity. Release signing does not require a paid signing service, but it requires a protected, stable signing key for future updates and separate exact-release authority. Do not create or use that key because the owner merely authorized an emulator preview.

Freeze the requested artifact into a durable delivery directory, verify its copied SHA-256 and ZIP integrity, and read its package/version/minimum/target SDK metadata. Attach those exact bytes with a source-grounded capability summary. If unsigned, lead with **not installable as-is**; do not silently sign or install it. Keep build/structural checks, actual launch/feature execution and real-phone microphone/background behavior as distinct observed claims.

Limit the summary to reachable UI/client behavior. Helper classes or networking methods do not establish a usable viewer, file manager or provider picker. Android SpeechRecognizer/TextToSpeech adapters use the installed platform engines; server-side voice providers do not prove a corresponding Android selector exists.

Emulator limitations are not app defects: speech-engine availability and language data can limit recognition proof while error handling remains testable. State the unexercised path rather than claiming voice success from compilation.

## 8. Rust engine and hybrid Android requirements

For a Rust-backed agent product, distinguish a Kotlin remote client, a Rust MCP client, a packaged native engine and a bundled local language model. The presence of `.so` files alone does not establish that JNI loads and reaches the real engine; exercise a real initialization/turn/tool path on Android before claiming embedded execution.

When the owner selects hybrid mode, preserve both explicit paths: an Android-target Rust engine behind a JNI bridge and the existing remote-server path for desktop-only or heavier capabilities. Keep Android UI, permissions, microphone/audio, notifications and foreground lifecycle in platform adapters. Reuse the real engine rather than adding a second toy loop, and keep unsupported desktop capabilities explicit rather than silently invoking a remote host.

Record the architecture decision separately from implementation status and the currently delivered APK. Do not advertise on-device inference without an actual local model/runtime, or imply Rust bypasses Android storage, background or screen-access restrictions. Scope embedding as a bounded successor so it does not overwrite an active integration or retroactively change an earlier artifact's capabilities.

Before accepting a hybrid engine, trace the provider credential from Keystore through native initialization to the actual outbound authorization header. Do not bridge an app credential by calling `std::env::set_var` before a separate `OnceLock::set`: concurrent initializations can both pass the empty check, the losing initializer can change the process-global variable, and a provider that reads that variable per request can use the wrong key. Prefer a per-engine credential passed through the provider's HTTP client; if the provider requires an environment variable, prove atomic ownership, refusal without mutation, and explicit shutdown/key-rotation behavior. Keep synthetic credentials out of logs and compare the actual captured header in a private fixture, not merely the initializer's success result. Drive parallel initialization with distinct synthetic credentials and assert on actual loopback request headers, then repeat after a credential change. A green JVM binding or APK ZIP check cannot prove this security boundary.

When integrating an Android worker whose baseline predates concurrent server/transport repairs, compare each changed path against the current integration tree. Extract and apply only the reviewed, scoped Android-compatibility hunk from a shared file, never copy its whole stale version over the active repair; then rebuild both native ABIs and APKs and rerun affected gates against the merged successor.

### Native APK closure on the merged candidate

1. Pin the merged source and separately validate the parent Cargo workspace and any nested Android-engine `[workspace]`; a green parent `cargo fmt --all`, Clippy, or test run does not cover the nested crate. Build its host `cdylib` before `dlopen` tests; run strict `--all-targets` Clippy and actual integration tests from that manifest.
2. Inspect Gradle's NDK version, requested ABI list, task wiring, and native target paths. Install the exact declared Rust targets with `rustup target add <target> --toolchain <pin>`; verify both the NDK's target clang binaries and the installed `rust-std` targets before invoking `assembleDebug`. Use a cache holding the matching Android Gradle plugin and verify it with a configuration-only `:app:tasks --offline` before a long build. Keep Gradle, SDK, JDK and source identities in the gate record.
3. Run `:app:testDebugUnitTest --rerun-tasks --offline --no-daemon` separately and parse every emitted JUnit XML for nonzero tests, zero failures/errors/skips. `FROM-CACHE` in the assembly log is not a fresh test gate. Run `:app:assembleDebug` and inspect the exact APK ZIP for every declared `lib/<abi>/lib<engine>.so`, not merely the build task's success text.
4. Invoke `apksigner verify --verbose` with the installed JDK. Read the signer certificate metadata: a v2-valid **Android Debug** signature is suitable for the disposable emulator but is not a stable release signature. Compare the exact APK digest before emulator installation, scope every `adb` call to its serial, then check the app PID, UI hierarchy, screenshot, and fresh crash log. A visible on-device-mode toggle that refuses a missing provider key proves the refusal path, not a successful native turn; the native bridge and provider/tool execution still need their own tests.
5. For a host-JVM JNI symbol probe that hardcodes `crate/target/debug/lib*.so`, first build with the required JNI test feature and stage the exact host `.so` under that path (or adapt the harness in a separate gate root); a different `CARGO_TARGET_DIR` alone makes the probe report a missing library. Set a UTF-8 locale for `javac` when the mirror source contains non-ASCII text. Require a real zero-failure JVM invocation, and keep the host-JVM result distinct from an Android-device JNI turn.
