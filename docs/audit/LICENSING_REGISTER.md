# Licensing and notices register — pre-Release

The J.A.R.V.I.R reference ZIP was removed from the current Leo source package on 2026-11-29. The historical entries below are retained because early migration records mention code/UI areas reviewed or adapted. Removing the ZIP does not itself prove that every retained source fragment is unrelated to that project; preserve applicable upstream notices for any code or assets that were actually copied/adapted, until a file-level provenance review establishes otherwise. This is separate from the owner's ownership decision for the internal Leo prototype and from licenses of independent dependencies.

| Source | Evidence in supplied archive | Current finding | Migration rule |
|---|---|---|---|
| J.A.R.V.I.R | Root `LICENSE` | MIT text present; copyright notice belongs to Hermes Mobile. `THIRD_PARTY_NOTICES.md` says JARVIS began from `veficos/hermes-mobile` and integrates Hermes Agent. | Preserve original license and notices for any reused code; do not rebrand away attribution. Review each vendored dependency. |
| J.A.R.V.I.R third-party | `third_party/xterm/LICENSE`, `third_party/mermaid/LICENSE`, JetBrainsMono font license | Individual notices are present in the archive. | Retain notices if assets/code are copied. |
| Leo-owned source | Authored and owned by the Leo project owner | First-party Leo code has no separate third-party project licence or attribution requirement. The owner confirmed that the earlier internal prototype/project is not a Leo dependency and grants no separate claim over Leo. | No external project attribution is required for Leo-owned code. Binary distribution must still include the actual third-party notices and package obligations. Publishing Leo source still requires a separate explicit source-license decision. |

**Ownership decision (2026-11-29):** Leo is the owner's independent first-party project. No separate internal-project license, attribution notice or external prototype archive is required for Leo-owned code. This decision does not remove or replace licenses for independent third-party components actually included in Leo.

This is an engineering license register, not legal advice. SPDX metadata alone is not a substitute for retaining the actual license text and notices.


## Leo Alpha v0.6.0 additions

- `rusqlite` `0.43.0`: MIT license; the wrapper license text is preserved in `licenses/rusqlite-MIT.txt`.
- Bundled SQLite core: public domain according to the official SQLite copyright notice; see `licenses/SQLite-Public-Domain.md`.
- Dependency license metadata is recorded in `docs/audit/DEPENDENCY_REGISTER.csv`. A complete generated transitive-license report still requires Cargo resolution on the pinned toolchain.


## Leo Alpha v0.14.0 additions

- `crypto` `3.0.8`: BSD-3-Clause; used for incremental SHA-256 model-pack integrity manifests. The upstream license text is retained in `licenses/crypto-BSD-3-Clause.txt`.
- `cross_file` `^0.3.5`: BSD-3-Clause; dev dependency used by the `PlatformFile` fake in voice-pack tests. A notice is retained in `licenses/cross_file-BSD-3-Clause.txt`.

These notices document the declared direct dependency license metadata. The full resolved transitive dependency tree still requires a Dart/Flutter package resolution and generated notice audit on CI.


## Leo Alpha v0.15.0 additions

- Added an optional user-imported Silero VAD ONNX model reference from the upstream `k2-fsa/sherpa-onnx` model inventory. The model weights are not bundled or redistributed by Leo. Review the upstream repository/model notices and any model-specific terms before redistributing the weights or packaging them in a future installer.


## Leo Alpha v0.21.0 additions

- `flutter_secure_storage` `11.2.0`: BSD-3-Clause; used for local encrypted task checkpoints on Android and Windows. The upstream BSD 3-Clause license is retained in `licenses/flutter_secure_storage-BSD-3-Clause.txt`. Package platform/security/build requirements are documented in `docs/audit/TOOLCHAIN_MATRIX.md`.


## ADR-0031 addition: bundled Moonshine Base (Arabic) ASR

- Model: `sherpa-onnx-moonshine-base-ar-quantized-2026-02-27` (encoder and merged decoder in `.ort`, `tokens.txt`), distributed unmodified with the pinned SHA-256 values in `config/bundled_assets.json`.
- Licence: Moonshine AI Community License (the upstream `LICENSE` is copied to `licenses/Moonshine-AI-Community-License.txt`). It allows research and non-commercial use free of charge, and limited commercial use only below US $1,000,000 annual revenue. The project owner stated on 2026-11-30 that Leo AI is non-profit, so it is treated as a Non-Commercial Purpose. If Leo ever becomes commercial or monetized, this must be re-reviewed before release.
- Obligations: ship a copy of the licence and the attribution notice (`licenses/moonshine-NOTICE.txt`), and prominently display "Powered by Moonshine AI" in the user interface, about page or product documentation. **Release blocker:** the in-app "Powered by Moonshine AI" line is not implemented yet.
- This is an engineering licence register, not legal advice.
