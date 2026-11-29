#!/usr/bin/env python3
"""Configure a generated Flutter Windows CMake project for Release only."""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

RELEASE_GENERATOR_BLOCK = """get_property(IS_MULTICONFIG GLOBAL PROPERTY GENERATOR_IS_MULTI_CONFIG)
if(IS_MULTICONFIG)
  set(CMAKE_CONFIGURATION_TYPES "Release" CACHE STRING "Leo supported Windows configuration" FORCE)
else()
  set(CMAKE_BUILD_TYPE "Release" CACHE STRING "Leo supported Windows configuration" FORCE)
endif()"""

MINIMUM_RE = re.compile(
    r"(?m)^(?P<indent>[ \t]*)cmake_minimum_required\(VERSION\s+"
    r"(?P<major>\d+)\.(?P<minor>\d+)(?P<tail>[^\r\n]*)\)"
)
POLICY_VERSION_RE = re.compile(
    r"(?m)^(?P<prefix>[ \t]*cmake_policy\(VERSION\s+)"
    r"(?P<major>\d+)\.(?P<minor>\d+)"
    r"(?P<suffix>\.\.\.\d+\.\d+\s*\))"
)
CONFIGURATION_BLOCK_START_RE = re.compile(
    r"(?m)^[ \t]*get_property\(IS_MULTICONFIG\s+GLOBAL\s+PROPERTY\s+GENERATOR_IS_MULTI_CONFIG\s*\)[ \t]*$"
)
IF_DIRECTIVE_RE = re.compile(r"(?m)^[ \t]*if\s*\(")
ENDIF_DIRECTIVE_RE = re.compile(r"(?m)^[ \t]*endif\s*\(")


class CMakeConfigurationError(RuntimeError):
    pass


def replace_generator_configuration_block(content: str, newline: str) -> str:
    """Replace Flutter's nested Debug/Profile/Release selection as one block."""
    marker = CONFIGURATION_BLOCK_START_RE.search(content)
    if marker is None:
        if RELEASE_GENERATOR_BLOCK in content:
            return content
        raise CMakeConfigurationError(
            "Flutter Windows CMake generator configuration block was not found."
        )

    depth = 0
    end = None
    directives = sorted(
        [*IF_DIRECTIVE_RE.finditer(content, marker.start()), *ENDIF_DIRECTIVE_RE.finditer(content, marker.start())],
        key=lambda item: item.start(),
    )
    for directive in directives:
        is_if = bool(IF_DIRECTIVE_RE.match(directive.group(0)))
        depth += 1 if is_if else -1
        if depth == 0:
            line_end = content.find("\n", directive.end())
            end = len(content) if line_end == -1 else line_end + 1
            break
        if depth < 0:
            break

    if end is None:
        raise CMakeConfigurationError(
            "Flutter Windows CMake generator configuration block is incomplete."
        )

    replacement = RELEASE_GENERATOR_BLOCK.replace("\n", newline) + newline
    return content[: marker.start()] + replacement + content[end:]


def configure(content: str) -> str:
    newline = "\r\n" if "\r\n" in content else "\n"

    minimum = MINIMUM_RE.search(content)
    if minimum is None:
        raise CMakeConfigurationError(
            "Windows CMakeLists.txt has no cmake_minimum_required(VERSION ...) declaration."
        )

    major = int(minimum.group("major"))
    minor = int(minimum.group("minor"))
    if (major, minor) < (3, 15):
        updated_minimum = (
            minimum.group("indent")
            + "cmake_minimum_required(VERSION 3.15"
            + minimum.group("tail")
            + ")"
        )
        content = content[: minimum.start()] + updated_minimum + content[minimum.end() :]

    policy = POLICY_VERSION_RE.search(content)
    if policy is not None:
        policy_major = int(policy.group("major"))
        policy_minor = int(policy.group("minor"))
        if (policy_major, policy_minor) < (3, 15):
            replacement = policy.group("prefix") + "3.15" + policy.group("suffix")
            content = content[: policy.start()] + replacement + content[policy.end() :]
    else:
        has_cmp0091 = re.search(
            r"(?m)^[ \t]*cmake_policy\(SET CMP0091 NEW\s*\)", content
        )
        if has_cmp0091 is None:
            project = re.search(r"(?m)^[ \t]*project\s*\(", content)
            if project is None:
                raise CMakeConfigurationError(
                    "Windows CMakeLists.txt has no project() declaration for CMP0091 insertion."
                )
            content = (
                content[: project.start()]
                + "cmake_policy(SET CMP0091 NEW)"
                + newline
                + content[project.start() :]
            )

    content = replace_generator_configuration_block(content, newline)

    # Fail closed: the multi-config generator has only Release, while a
    # single-config generator explicitly selects Release as CMAKE_BUILD_TYPE.
    release_configurations = re.findall(
        r'(?m)^\s*set\(CMAKE_CONFIGURATION_TYPES\s+"([^"]+)"', content
    )
    release_build_types = re.findall(
        r'(?m)^\s*set\(CMAKE_BUILD_TYPE\s+"([^"]+)"', content
    )
    if release_configurations != ["Release"] or release_build_types != ["Release"]:
        raise CMakeConfigurationError(
            "Windows runner could not be restricted to the Release configuration only."
        )

    minimum = MINIMUM_RE.search(content)
    if minimum is None or (int(minimum.group("major")), int(minimum.group("minor"))) < (3, 15):
        raise CMakeConfigurationError("Windows CMake minimum version must be at least 3.15.")

    policy_version = POLICY_VERSION_RE.search(content)
    has_cmp0091 = bool(re.search(r"(?m)^[ \t]*cmake_policy\(SET CMP0091 NEW\s*\)", content))
    if policy_version is None and not has_cmp0091:
        raise CMakeConfigurationError("CMP0091 must be enabled for Windows dependencies.")
    if policy_version is not None:
        policy_version_value = (int(policy_version.group("major")), int(policy_version.group("minor")))
        if policy_version_value < (3, 15):
            raise CMakeConfigurationError("Windows CMake policy version must be at least 3.15.")

    return content


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("cmake_file", type=Path)
    args = parser.parse_args()

    try:
        original = args.cmake_file.read_text(encoding="utf-8-sig")
        configured = configure(original)
        args.cmake_file.write_text(configured, encoding="utf-8", newline="")
    except (OSError, UnicodeError, CMakeConfigurationError) as error:
        print(f"ERROR: {error}", file=sys.stderr)
        return 1

    print(
        "Windows runner prepared with Release-only CMake configuration "
        "and CMake >= 3.15/CMP0091 compatibility."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
