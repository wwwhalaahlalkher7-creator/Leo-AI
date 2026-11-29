# Required Release-experience work — do not omit

**Created:** 2026-11-29  
**Target:** Before publishing Leo v1.0.0 to the public  
**Status:** Open checklist; these items are mandatory Release preparation, not completed work.

## First launch and model setup

- [ ] Build a clear first-run flow that explains that Leo uses a user-selected local GGUF model.
- [ ] Explain how to open Model Library, import a GGUF file, choose resource settings and load/unload a model.
- [ ] Provide recovery guidance for unsupported, damaged, incompatible or too-large model files.
- [ ] Publish a curated list of recommended models, with model family, quantization, file size, context size, language quality, platform support and approximate RAM requirements. Verify every value against the exact model revision before publishing.
- [ ] Provide trusted model source links and a clear way to verify download integrity (SHA-256 where published). Do not bundle weights in the base app package.
- [ ] Explain that optional ASR/TTS voice packs are separate downloads/imports and are not included in the base APK/Windows archive.

## Device and platform requirements

- [ ] Document supported Android versions, CPU ABI and minimum storage requirements.
- [ ] Document practical RAM/storage recommendations by model size and quantization; distinguish minimum launch requirements from a comfortable inference recommendation.
- [ ] Document Windows architecture and runtime requirements, including any Microsoft Visual C++ runtime prerequisite that the final package needs.
- [ ] Verify installation, launch, model import, inference, app restart and uninstall behavior on supported systems before claiming support.

## User documentation and support

- [ ] Publish a user guide for chat, history, model management, memory, skills, permissions/capabilities, voice and offline behavior.
- [ ] Add a troubleshooting guide for model load errors, low memory, missing native runtime, audio-device failures and corrupted imports.
- [ ] Explain what is stored locally, where users can export/delete it, and the limitations of encrypted backups.
- [ ] Provide a support/contact route and a safe diagnostic-report procedure that excludes prompts, model output, private paths, keys and personal data by default.

## Brand, packaging and release assets

- [ ] Verify the final Leo icon, splash, Android adaptive icon and Windows executable/icon metadata.
- [ ] Document the Android package-ID change: earlier Alpha builds used `ai.leo.leo_app`, while the public application is `ai.leo.app`; these are separate Android app identities and previous private app data will not be carried over automatically.
- [ ] Decide whether the Windows portable ZIP is sufficient for v1.0.0 or whether a signed installer is required; test the chosen install/update/uninstall path.
- [ ] Add Windows code signing if a suitable certificate is available; otherwise clearly account for the unsigned publisher warning in user instructions.
- [ ] Ensure the Windows package contains the Flutter Release runtime files, `leo_llama_backend.dll`, required notices and checksums, with no debug binaries or development-only assets.
- [ ] Verify the Android production keystore/signature, application ID `ai.leo.app`, version/build metadata and APK alignment.
- [ ] Generate and publish SHA-256 checksums for every public artifact.

## Release communications and legal notices

- [ ] Write user-facing Release notes describing the actual shipped features, requirements and known limitations.
- [ ] Keep the language-support statement accurate: the current UI advertises Arabic only. Existing English text/content may remain, but must not be presented as a fully localized English interface.
- [ ] Include the actual third-party licenses/notices required by libraries and native components shipped with Leo, including upstream llama.cpp. Leo-owned source needs no separate internal-project attribution; preserve every independent third-party notice.
- [ ] Recheck the final artifact contents and generated notices from the exact Release commit, not from a previous Alpha or CI run.

## Final sign-off

- [ ] Confirm all sections above are either completed with evidence or explicitly approved as a documented exception before publication.
- [ ] Confirm that the public download page, release notes, checksums and install instructions all point to the same exact Release artifacts.
