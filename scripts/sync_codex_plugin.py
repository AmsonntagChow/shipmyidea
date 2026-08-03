#!/usr/bin/env python3
"""Synchronize the canonical ShipMyIdea Skill into the Codex plugin package."""

from __future__ import annotations

import argparse
import filecmp
import shutil
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "skills" / "shipmyidea"
DESTINATION = ROOT / "plugins" / "shipmyidea" / "skills" / "shipmyidea"
IGNORED_NAMES = {"__pycache__"}
IGNORED_SUFFIXES = {".pyc", ".pyo"}


def relative_files(root: Path) -> list[Path]:
    if not root.is_dir():
        return []
    return sorted(
        path.relative_to(root)
        for path in root.rglob("*")
        if path.is_file()
        and not IGNORED_NAMES.intersection(path.relative_to(root).parts)
        and path.suffix not in IGNORED_SUFFIXES
    )


def compare() -> list[str]:
    if not DESTINATION.is_dir():
        return [f"missing packaged skill: {DESTINATION.relative_to(ROOT)}"]
    source_files = relative_files(SOURCE)
    destination_files = relative_files(DESTINATION)
    problems: list[str] = []
    problems.extend(
        f"missing from package: {path}"
        for path in sorted(set(source_files) - set(destination_files))
    )
    problems.extend(
        f"extra in package: {path}"
        for path in sorted(set(destination_files) - set(source_files))
    )
    for relative in sorted(set(source_files) & set(destination_files)):
        if not filecmp.cmp(SOURCE / relative, DESTINATION / relative, shallow=False):
            problems.append(f"content differs: {relative}")
    return problems


def sync() -> None:
    expected_parent = ROOT / "plugins" / "shipmyidea" / "skills"
    if DESTINATION.parent != expected_parent or DESTINATION.name != "shipmyidea":
        raise RuntimeError("refusing to replace an unexpected destination")
    if not SOURCE.is_dir():
        raise RuntimeError(f"canonical Skill is missing: {SOURCE}")
    if DESTINATION.exists():
        shutil.rmtree(DESTINATION)
    DESTINATION.parent.mkdir(parents=True, exist_ok=True)
    shutil.copytree(
        SOURCE,
        DESTINATION,
        ignore=shutil.ignore_patterns("__pycache__", "*.pyc", "*.pyo"),
    )


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--check",
        action="store_true",
        help="fail when the packaged Codex Skill differs from the canonical Skill",
    )
    args = parser.parse_args()
    if not args.check:
        sync()
    problems = compare()
    if problems:
        for problem in problems:
            print(f"ERROR: {problem}", file=sys.stderr)
        return 1
    print(
        "Codex plugin Skill matches canonical Skill"
        if args.check
        else "Codex plugin Skill synchronized"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
