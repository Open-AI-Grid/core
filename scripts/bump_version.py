#!/usr/bin/env python3
"""Bump project version and prepare release notes."""

from __future__ import annotations

import argparse
import datetime as dt
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
VERSION_FILE = ROOT / "VERSION"
CHANGELOG_FILE = ROOT / "CHANGELOG.md"

SEMVER_PATTERN = re.compile(r"^(\d+)\.(\d+)\.(\d+)$")


def parse_version(version: str) -> tuple[int, int, int]:
    match = SEMVER_PATTERN.match(version.strip())
    if not match:
        raise ValueError(f"Invalid version: {version}")
    major, minor, patch = match.groups()
    return int(major), int(minor), int(patch)


def format_version(parts: tuple[int, int, int]) -> str:
    return f"{parts[0]}.{parts[1]}.{parts[2]}"


def bump(parts: tuple[int, int, int], level: str) -> tuple[int, int, int]:
    major, minor, patch = parts
    if level == "major":
        return major + 1, 0, 0
    if level == "minor":
        return major, minor + 1, 0
    return major, minor, patch + 1


def prepend_changelog(version: str) -> None:
    today = dt.date.today().isoformat()
    existing = CHANGELOG_FILE.read_text(encoding="utf-8") if CHANGELOG_FILE.exists() else "# Changelog\n"
    entry = (
        f"\n## [{version}] - {today}\n"
        "### Added\n"
        "- Describe new features here.\n"
        "\n"
        "### Changed\n"
        "- Describe notable changes here.\n"
        "\n"
        "### Fixed\n"
        "- Describe fixes here.\n"
    )

    if "## [" in existing:
        anchor = existing.find("## [")
        updated = existing[:anchor] + entry + existing[anchor:]
    else:
        updated = existing.rstrip() + "\n" + entry

    CHANGELOG_FILE.write_text(updated, encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser(description="Bump semantic version")
    parser.add_argument("level", choices=["major", "minor", "patch"], help="Version segment to bump")
    args = parser.parse_args()

    current = VERSION_FILE.read_text(encoding="utf-8").strip()
    next_version = format_version(bump(parse_version(current), args.level))

    VERSION_FILE.write_text(next_version + "\n", encoding="utf-8")
    prepend_changelog(next_version)

    print(f"Version bumped: {current} -> {next_version}")


if __name__ == "__main__":
    main()
