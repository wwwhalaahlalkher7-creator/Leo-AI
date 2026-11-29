# Toolchain compatibility matrix — Leo Alpha v0.22.0

## Pinned Leo build requirements

| Area | Current project requirement | Release policy |
|---|---|---|
| Dart / Flutter | Dart `>=3.13.0 <4.0.0`; CI pins Flutter `3.47.1` | Run format, analyze and tests on the pinned Flutter toolchain. |
| Rust | Rust `1.100.0` from the repository toolchain file | Run workspace tests, target checks and Clippy with locked dependencies. |
| Flutter Rust Bridge | `2.13.0` | Generate bindings from the committed Leo API and validate generated outputs. |
| Java / Android Gradle | Java 17; generated Flutter Android runner | Android package ID and namespace are both `ai.leo.app`. |
| Android SDK | Compile SDK 36; minSdk 28 | Build ARM64 (`arm64-v8a`) Release APK only. |
| Android NDK | `30.0.16248370` | Pin the same NDK for native adapter and Flutter packaging. |
| CMake | `>=3.22` | Required for the pinned llama.cpp native adapter build. |
| Windows C++ | MSVC Build Tools and Windows SDK | Build x64 native adapter and Flutter Windows Release application; package Release output only. |

## Dependency and ownership notes

- Leo's native adapter uses the pinned upstream llama.cpp revision recorded in `native/llama/UPSTREAM_PIN.md`; its MIT license notice remains required.
- The Leo project owner confirmed first-party ownership of the Leo source. No separate internal-project license or attribution is required for Leo-owned code.
- Keep the original third-party license files and notices for any reused assets or code that actually remain in Leo. A complete generated transitive-license report still requires dependency resolution on the pinned toolchain.

## Build environment observed in this session

| Tool | Observed state |
|---|---|
| Flutter | Not installed / not on PATH |
| Dart | Not installed / not on PATH |
| Rust/Cargo | Not installed / not on PATH |
| Java | OpenJDK 21.0.12.1 available; source CI baseline requests Java 17 |
| CMake | 3.31.6 available |
| Ninja | 1.12.1 available |
| C++ compiler | `/usr/bin/c++` available |
| Android SDK / NDK / adb | Not available on PATH |
| Windows MSVC toolchain | Not available in this Linux environment; Windows CI job is configured to build the native DLL and Flutter runner |
| Python | 3.13.5 available |
| pytest | 9.0.2 available |

This environment can run host-side Python/C++ contract scripts but cannot execute Flutter/Dart/Rust or Android/Windows platform builds. The FRB generator and real Android NDK build are configured in CI; those checks remain pending until a CI run or a machine with the pinned SDKs executes them.


### Local-memory native dependency

- `leo-memory` uses `rusqlite = 0.43.0` with the `bundled` feature; SQLite is compiled into the target build rather than requiring a separately installed SQLite DLL/shared library.
- Android builds therefore require the pinned NDK C compiler; Windows builds require the MSVC C/C++ build tools already present in the Windows runner.
- The `rusqlite` wrapper is MIT-licensed and the bundled SQLite core is public domain; notices are retained in `licenses/`.


### Capability Hub v0.11.0 additions

| Component | Version/requirement | Purpose | Local verification |
|---|---|---|---|
| `rusqlite` | `=0.43.0`, `bundled` feature | Persistent scoped Leo-consent store in `leo-capabilities` | Source/contract reviewed; Cargo unavailable |
| Flutter plugin channel | `ai.leo/platform_capabilities` | Shared method channel for Android and Windows capability handoffs | Dart/native source contract tests passed; plugin builds pending |
| Android native plugin | Kotlin Android library, compile SDK 36, min SDK 28 | SAF, contacts, dialer, mail/SMS drafts, app launch, HTTP/HTTPS | Not built locally; Android Gradle/SDK unavailable |
| Windows native plugin | C++17/Windows SDK, COM file picker and ShellExecute handoffs | Selected file reads and registered app/web/mail/tel handoffs | Not built locally; MSVC/Windows SDK unavailable |

The Android plugin metadata now points to the concrete `FlutterPlugin` class `LeoPlatformCapabilitiesPlugin`; Windows uses the generated C-API registration class `LeoPlatformCapabilitiesPluginCApi`. Android visibility is limited to a `MAIN` + `LAUNCHER` intent query; no `QUERY_ALL_PACKAGES` or broad storage permission is declared. The Windows adapter uses a strict web scheme allowlist (HTTP/HTTPS), dedicated mail and telephone handoffs, and a restricted registered-app target pattern.


### Structured Tool Execution Gateway v0.12.0 additions

| Component | Behavior | Local verification |
|---|---|---|
| `tool_call_protocol.dart` | Versioned one-call envelope, 16 KiB UTF-8 limit, exact argument schemas, allowlisted tools and input bounds | Dart unit test authored; not run locally because Dart is unavailable; Python source contract checks run |
| `ToolExecutionGateway` | Typed dispatch through `CapabilityHubService` only; maximum three sequential calls per user turn; bounded untrusted results | Python static/contract suite; Flutter integration tests and platform smoke tests pending |
| Chat integration | Suppresses raw tool-call blocks, sends tool results as untrusted `tool` messages, and avoids persisting raw payloads/results in the user transcript | Source contract checks; Flutter runtime test pending |
| Tool audit | App-private metadata-only history, maximum 100 records; no user arguments or operation content | Source/privacy contract checks; device storage review pending |

The gateway does not expose shell/PowerShell, arbitrary process execution, file deletion/move/rename, direct email/SMS sending, direct phone calls, microphone capture or general UI automation. Alpha v0.22.0 adds one tightly scoped `workspace.write_file` handoff for `file_operator`: create or replace exactly one UTF-8 text file directly in a folder explicitly selected by the user, bounded to 16 KiB and 10,000 Unicode code points, with a before/after diff and a separate approval for every write. Nested paths, directory creation and bulk writes remain disabled. Android uses a short-lived Storage Access Framework tree grant and fails closed when the provider cannot stage/rename safely; Windows uses a folder picker, rejects reparse points, stages in the selected folder and verifies the final SHA-256. SAF and Windows still have a narrow external-writer race between final recheck and replacement. Email and SMS actions create drafts; phone actions open the dialer. Android-only contacts and SMS tools are blocked on Windows.


### Offline voice dependencies v0.14.0

| Package | Pin | Role | Platform/build notes |
|---|---:|---|---|
| `sherpa_onnx` | `2.0.1` | Local ASR/TTS runtime | Flutter package lists Android and Windows support; ONNX voice weights remain user-imported packs |
| `record` | `7.2.0` | PCM16 microphone capture | Android uses AudioRecord; Windows uses MediaFoundation; Windows permission-query helper is not implemented |
| `audioplayers` | `6.8.1` | Local generated WAV playback | Windows runner preparation enforces CMake >= 3.15 and CMP0091 behavior; generated runner is prepared by `scripts/prepare_windows_runner.ps1` |
| `crypto` | `3.0.8` | Incremental SHA-256 voice-pack digests | Direct dependency; BSD-3-Clause notice retained in `licenses/crypto-BSD-3-Clause.txt` |
| `cross_file` | `^0.3.5` (dev only) | Implements `PlatformFile.xFile` in voice-pack unit tests | Test-only; BSD-3-Clause notice retained in `licenses/cross_file-BSD-3-Clause.txt` |

The voice runtime has not been compiled or run on physical devices in the present Linux authoring environment. Alpha v0.14.0 adds the direct `crypto 3.0.8` dependency for incremental SHA-256 voice-pack manifests. See `docs/audit/ALPHA_0.14.0_WORK_LOG.md`.


### Durable task checkpoint storage — v0.21.0

| Component | Version/requirement | Role | Platform/build notes |
|---|---|---|---|
| `flutter_secure_storage` | `^11.2.0` | OS-backed encrypted key/value storage for at most eight local agent checkpoints | Android default uses RSA-OAEP key wrapping and AES-GCM payload encryption; secure-storage SharedPreferences are excluded from backup/device transfer by the generated Android manifest rules. Windows requires the C++ ATL optional component in Visual Studio Build Tools. Plugin documents Android, Windows and other platform support; Leo only enables this store on its Android/Windows targets. |

The generated Android runner must be prepared with `scripts/prepare_android_runner.sh`; it sets `android:allowBackup="false"` and writes explicit SharedPreferences exclusions for cloud backup and device transfer. Do not enable application backup for the secure checkpoint preferences without designing a corresponding Keystore/key migration path. The secure store is a local recovery mechanism, not cross-device sync.


### Safe workspace editing — v0.22.0

| Component | Behavior | Local verification |
|---|---|---|
| `workspace_write_policy.dart` | Shared filename/path validation, UTF-8 byte/codepoint bounds and bounded diff preview | Dart tests authored; Python source contracts passed; Dart unavailable locally |
| Rust orchestration | Exact `workspace.write_file` schema, `file_operator` role gate and bounded proposal validation | Rust tests authored; Cargo unavailable locally |
| Android adapter | User-selected SAF document tree, ephemeral token, bounded read/stage/replace/rollback and no persisted tree grant | Kotlin source/contract inspection; Android SDK/Gradle compilation and device tests pending |
| Windows adapter | User-selected canonical folder, reparse-point rejection, staged write, ReplaceFile/MoveFile and post-write hash check | C++ source/contract inspection; Windows SDK/MSVC compilation and device tests pending |
| Capability Hub | First-use consent, selected-workspace scope, diff review and separate approval for every write | Python source contracts passed; Flutter integration tests pending |

Limits are intentionally restrictive: one direct-child text file per action, 160 UTF-8 filename bytes, 16 KiB content, 10,000 Unicode code points, 64 KiB preview of existing content. No directory creation, nested paths, delete/move/rename, shell, process execution or bulk writes. Platform filesystem race limitations remain documented in ADR-0027.


### Android qualification build gate preparation (2026-11-18; policy superseded 2026-11-29)

- The generated app Gradle file and `scripts/build_android_native.sh` pin/check NDK `30.0.16248370`; CI installs Android SDK platform 36, Build Tools `36.0.0` and CMake `3.22.1`. The llama.cpp checkout revision, ARM64 ABI and API 28 target remain pinned.
- `scripts/verify_android_runner.py` validates the public app ID `ai.leo.app`, compile SDK 36, API 28 minimum, disabled backup, SharedPreferences cloud/device-transfer exclusions and restricted permissions.
- `scripts/verify_android_apk.py` validates APK archive integrity, required Leo/C++ native libraries, 64-bit AArch64 ELF headers for every native library, single-ABI packaging and no bundled local model/voice weights; the build emits SHA-256 manifests for the Release APK and native libraries.
- The initial 2026-11-18 preparation briefly added Debug plus Release qualification artifacts. That historical mode is retired by the owner decision dated 2026-11-29: Android Debug variants are disabled, Android and Windows runners are restricted to Release configurations, and current CI builds Release only. These checks remain source/CI gates; physical-device/host qualification is deferred until after the first public Release. See `docs/testing/ANDROID_QUALIFICATION_PROTOCOL.md` and `docs/audit/ANDROID_QUALIFICATION_PREP_WORK_LOG.md`.
