#!/usr/bin/env python3
"""Refuse a release whose tag, galaxy.yml version and CHANGELOG disagree."""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

import yaml

SEMVER = re.compile(r"^(0|[1-9]\d*)\.(0|[1-9]\d*)\.(0|[1-9]\d*)$")
HEADING = re.compile(r"^## (\S+)(?: - \d{4}-\d{2}-\d{2})?\s*$")


def galaxy_version(root: Path) -> str:
    meta = yaml.safe_load((root / "galaxy.yml").read_text(encoding="utf-8"))
    version = meta.get("version")
    if not isinstance(version, str):
        raise ValueError("galaxy.yml version must be an X.Y.Z string")
    return version


def changelog_section(root: Path, version: str) -> str:
    lines = (root / "CHANGELOG.md").read_text(encoding="utf-8").splitlines()
    start = None
    for index, line in enumerate(lines):
        match = HEADING.match(line)
        if match and start is not None:
            return "\n".join(lines[start:index]).strip()
        if match and match.group(1) == version:
            start = index + 1
    if start is None:
        raise ValueError(f"CHANGELOG.md has no '## {version}' section")
    return "\n".join(lines[start:]).strip()


def check(root: Path, tag: str) -> str:
    if not SEMVER.fullmatch(tag):
        raise ValueError(f"tag {tag!r} is not X.Y.Z")
    version = galaxy_version(root)
    if version != tag:
        raise ValueError(f"tag {tag!r} does not match galaxy.yml version {version!r}")
    section = changelog_section(root, version)
    if not section:
        raise ValueError(f"CHANGELOG.md section for {version} is empty")
    return section


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("tag")
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[2])
    parser.add_argument("--notes-out", type=Path)
    args = parser.parse_args(argv)
    try:
        notes = check(args.root, args.tag)
    except ValueError as error:
        print(f"release refused: {error}", file=sys.stderr)
        return 1
    if args.notes_out:
        args.notes_out.write_text(notes + "\n", encoding="utf-8")
    print(f"release {args.tag} matches galaxy.yml and CHANGELOG.md")
    return 0


if __name__ == "__main__":
    sys.exit(main())
