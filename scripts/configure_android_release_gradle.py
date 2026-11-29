#!/usr/bin/env python3
"""Apply Leo's fail-closed Release-only Android Gradle policy idempotently."""
from __future__ import annotations

import argparse
import re
from pathlib import Path


SIGNING_MARKER = "// BEGIN LEO RELEASE SIGNING CONFIG"
SIGNING_END = "// END LEO RELEASE SIGNING CONFIG"
VARIANT_MARKER = "// BEGIN LEO DISABLE DEBUG VARIANT"
VARIANT_END = "// END LEO DISABLE DEBUG VARIANT"

SIGNING_CONFIG = f'''{SIGNING_MARKER}
// Production signing is supplied only to trusted main-branch CI and the
// production Release workflow. Other qualification builds remain unsigned.
val releaseKeystorePath = System.getenv("LEO_ANDROID_KEYSTORE_PATH")
val releaseStorePassword = System.getenv("LEO_ANDROID_STORE_PASSWORD")
val releaseKeyAlias = System.getenv("LEO_ANDROID_KEY_ALIAS")
val releaseKeyPassword = System.getenv("LEO_ANDROID_KEY_PASSWORD")
val releaseSigningValues = listOf(
    releaseKeystorePath,
    releaseStorePassword,
    releaseKeyAlias,
    releaseKeyPassword,
)
val hasAnyReleaseSigningValue = releaseSigningValues.any {{ !it.isNullOrBlank() }}
val hasCompleteReleaseSigning = releaseSigningValues.all {{ !it.isNullOrBlank() }}
if (hasAnyReleaseSigningValue && !hasCompleteReleaseSigning) {{
    throw GradleException("Android release signing is partially configured. Set all LEO_ANDROID_* signing variables.")
}}
if (hasCompleteReleaseSigning && !file(releaseKeystorePath!!).isFile) {{
    throw GradleException("Android release keystore was not found at LEO_ANDROID_KEYSTORE_PATH.")
}}
{SIGNING_END}'''

ANDROID_SIGNING_BLOCK = '''    signingConfigs {
        if (hasCompleteReleaseSigning) {
            create("release") {
                storeFile = file(releaseKeystorePath!!)
                storePassword = releaseStorePassword!!
                keyAlias = releaseKeyAlias!!
                keyPassword = releaseKeyPassword!!
            }
        }
    }'''

ANDROID_BUILD_TYPES_BLOCK = '''    buildTypes {
        release {
            // No debug-key fallback. Without trusted production credentials this
            // remains an unsigned Release build for qualification only.
            if (hasCompleteReleaseSigning) {
                signingConfig = signingConfigs.getByName("release")
            }
        }
    }'''

DISABLE_DEBUG_BLOCK = f'''{VARIANT_MARKER}
// Leo has moved past Debug distribution: do not create Android Debug variants.
// Flutter/Rust tests remain independent; Android qualification and distribution use Release only.
androidComponents {{
    beforeVariants(selector().all()) {{ variant ->
        if (variant.buildType == "debug") {{
            variant.enable = false
        }}
    }}
}}
{VARIANT_END}'''


def _find_block(text: str, name: str, start_at: int = 0) -> tuple[int, int] | None:
    """Return the inclusive start/exclusive end of a named Kotlin DSL block."""
    match = re.search(rf"\b{re.escape(name)}\s*\{{", text[start_at:])
    if match is None:
        return None
    start = start_at + match.start()
    opening = start_at + match.end() - 1
    depth = 0
    for index in range(opening, len(text)):
        char = text[index]
        if char == "{":
            depth += 1
        elif char == "}":
            depth -= 1
            if depth == 0:
                return start, index + 1
    raise ValueError(f"Unclosed {name} {{ block in Android Gradle file")


def _line_start(text: str, position: int) -> int:
    start = text.rfind("\n", 0, position) + 1
    return start if text[start:position].strip() == "" else position


def _replace_marked_block(text: str, start_marker: str, end_marker: str, replacement: str) -> str:
    start = text.find(start_marker)
    end = text.find(end_marker)
    if start == -1 and end == -1:
        return text
    if start == -1 or end == -1 or end < start:
        raise ValueError(f"Incomplete marker pair: {start_marker} / {end_marker}")
    end += len(end_marker)
    return text[:start] + replacement + text[end:]


def configure(path: Path) -> None:
    text = path.read_text(encoding="utf-8")

    # Replace the previous Leo block, if present, then insert after plugins.
    text = _replace_marked_block(text, SIGNING_MARKER, SIGNING_END, "")
    plugins = _find_block(text, "plugins")
    if plugins is None:
        raise ValueError("Android app Gradle file has no plugins { } block")
    text = text[:plugins[1]] + "\n\n" + SIGNING_CONFIG + text[plugins[1]:]

    android = _find_block(text, "android")
    if android is None:
        raise ValueError("Android app Gradle file has no android { } block")

    # Replacing these blocks removes the template's debug-key release fallback.
    signing_configs = _find_block(text, "signingConfigs", android[0])
    build_types = _find_block(text, "buildTypes", android[0])
    android_after_signing = _find_block(text, "android")
    assert android_after_signing is not None
    if build_types is None or build_types[0] >= android_after_signing[1]:
        raise ValueError("Android app Gradle file has no buildTypes { } block")

    if signing_configs is not None and signing_configs[0] < android_after_signing[1]:
        block_start = _line_start(text, signing_configs[0])
        text = text[:block_start] + ANDROID_SIGNING_BLOCK + text[signing_configs[1]:]
    else:
        build_types = _find_block(text, "buildTypes", android_after_signing[0])
        assert build_types is not None
        block_start = _line_start(text, build_types[0])
        text = text[:block_start] + ANDROID_SIGNING_BLOCK + "\n\n" + text[block_start:]

    android_after_signing = _find_block(text, "android")
    assert android_after_signing is not None
    build_types = _find_block(text, "buildTypes", android_after_signing[0])
    if build_types is None or build_types[0] >= android_after_signing[1]:
        raise ValueError("Android buildTypes block was lost while applying signing config")
    block_start = _line_start(text, build_types[0])
    text = text[:block_start] + ANDROID_BUILD_TYPES_BLOCK + text[build_types[1]:]

    # Replace the marker-delimited variant policy and put it immediately after android { }.
    text = _replace_marked_block(text, VARIANT_MARKER, VARIANT_END, "")
    android = _find_block(text, "android")
    assert android is not None
    text = text[:android[1]] + "\n\n" + DISABLE_DEBUG_BLOCK + text[android[1]:]

    if 'signingConfig = signingConfigs.getByName("debug")' in text:
        raise ValueError("Debug signing fallback is still present in the Android Release build")
    if 'variant.buildType == "debug"' not in text or "variant.enable = false" not in text:
        raise ValueError("Android Debug variant has not been disabled")
    # Keep repeated scaffold preparation byte-stable instead of accumulating blank lines.
    text = re.sub(r"\n{3,}", "\n\n", text).rstrip() + "\n"
    path.write_text(text, encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("gradle_file", nargs="?", type=Path)
    args = parser.parse_args()
    path = args.gradle_file or Path(__file__).resolve().parents[1] / "apps/leo_app/android/app/build.gradle.kts"
    configure(path)
    print(f"Configured Release-only Android Gradle policy: {path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
