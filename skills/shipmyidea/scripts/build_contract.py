#!/usr/bin/env python3
"""Validate a ShipMyIdea Build Contract or digest a bounded candidate tree."""

from __future__ import annotations

import argparse
import fnmatch
import hashlib
import json
import os
import re
import stat
import sys
import unicodedata
from pathlib import Path
from typing import Any


SCHEMA_VERSION = 1
MAX_INPUT_BYTES = 1_048_576
MAX_TEXT_LENGTH = 4_096
MAX_LIST_ITEMS = 256

CONTRACT_ID_PATTERN = re.compile(r"[A-Za-z0-9][A-Za-z0-9:._/@-]{0,127}")
ID_PATTERNS = {
    "surface": re.compile(r"S-[0-9]{3}"),
    "guard": re.compile(r"G-[0-9]{3}"),
    "evidence": re.compile(r"E-[0-9]{3}"),
}
CANDIDATE_REF_PATTERN = re.compile(
    r"(?:sha256:[0-9a-f]{64}|git:[0-9a-f]{40})"
)
GUARD_STATUSES = {
    "derived",
    "implemented",
    "locally-evidenced",
    "blocked",
}
EVIDENCE_KINDS = {
    "command",
    "test",
    "runtime",
    "code",
    "log",
    "metric",
    "document",
}
EVIDENCE_RESULTS = {"pass", "fail", "mixed", "inconclusive"}
BIDI_CONTROL_CHARACTERS = frozenset(
    "\u061c\u200e\u200f\u202a\u202b\u202c\u202d\u202e\u2066\u2067\u2068\u2069"
)


class ValidationError(ValueError):
    """A validation failure carrying a stable JSON-style path."""

    def __init__(self, path: str, message: str) -> None:
        super().__init__(f"{path}: {message}")
        self.path = path
        self.message = message


class JsonArgumentParser(argparse.ArgumentParser):
    """Make command-line usage errors machine-readable too."""

    def error(self, message: str) -> None:
        emit_error("argument_error", "$", message)
        raise SystemExit(2)


def emit_error(code: str, path: str, message: str) -> None:
    payload = {"error": {"code": code, "message": message, "path": path}, "valid": False}
    print(json.dumps(payload, ensure_ascii=False, sort_keys=True), file=sys.stderr)


def reject_constant(value: str) -> None:
    raise ValueError(f"non-finite number {value!r} is not allowed")


def reject_duplicate_keys(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise ValidationError("$", f"duplicate object key {key!r}")
        result[key] = value
    return result


def require_object(value: Any, path: str) -> dict[str, Any]:
    if not isinstance(value, dict):
        raise ValidationError(path, "must be an object")
    return value


def require_list(value: Any, path: str) -> list[Any]:
    if not isinstance(value, list):
        raise ValidationError(path, "must be an array")
    if len(value) > MAX_LIST_ITEMS:
        raise ValidationError(path, f"must contain at most {MAX_LIST_ITEMS} items")
    return value


def require_exact_fields(value: dict[str, Any], fields: set[str], path: str) -> None:
    missing = sorted(fields - set(value))
    extra = sorted(set(value) - fields)
    if missing:
        raise ValidationError(path, f"missing required field(s): {', '.join(missing)}")
    if extra:
        raise ValidationError(path, f"unexpected field(s): {', '.join(extra)}")


def require_string(value: Any, path: str) -> str:
    if not isinstance(value, str) or not value:
        raise ValidationError(path, "must be a non-empty string")
    if value != value.strip():
        raise ValidationError(path, "must not contain leading or trailing whitespace")
    if len(value) > MAX_TEXT_LENGTH:
        raise ValidationError(path, f"must contain at most {MAX_TEXT_LENGTH} characters")
    if any(
        unicodedata.category(character) in {"Cc", "Cs"}
        or character in BIDI_CONTROL_CHARACTERS
        for character in value
    ):
        raise ValidationError(
            path, "must not contain control, surrogate, or bidirectional-control characters"
        )
    return value


def require_nullable_string(value: Any, path: str) -> str | None:
    if value is None:
        return None
    return require_string(value, path)


def require_contract_id(value: Any, path: str) -> str:
    text = require_string(value, path)
    if CONTRACT_ID_PATTERN.fullmatch(text) is None:
        raise ValidationError(
            path,
            "must use 1-128 letters, digits, or :._/@- and start with a letter or digit",
        )
    return text


def require_id(value: Any, path: str, kind: str) -> str:
    text = require_string(value, path)
    if ID_PATTERNS[kind].fullmatch(text) is None:
        prefix = {"surface": "S", "guard": "G", "evidence": "E"}[kind]
        raise ValidationError(path, f"must use the form {prefix}-###")
    return text


def require_candidate_ref(value: Any, path: str) -> str:
    text = require_string(value, path)
    if CANDIDATE_REF_PATTERN.fullmatch(text) is None:
        raise ValidationError(
            path,
            "must be immutable sha256:<64 lowercase hex> or git:<40 lowercase hex>",
        )
    return text


def require_optional_candidate_ref(value: Any, path: str) -> str | None:
    if value is None:
        return None
    return require_candidate_ref(value, path)


def require_string_list(
    value: Any,
    path: str,
    *,
    minimum: int = 0,
    id_kind: str | None = None,
) -> list[str]:
    items = require_list(value, path)
    if len(items) < minimum:
        raise ValidationError(path, f"must contain at least {minimum} item(s)")
    result: list[str] = []
    seen: set[str] = set()
    for index, item in enumerate(items):
        item_path = f"{path}[{index}]"
        text = (
            require_id(item, item_path, id_kind)
            if id_kind is not None
            else require_string(item, item_path)
        )
        if text in seen:
            raise ValidationError(item_path, f"duplicate value {text!r}")
        seen.add(text)
        result.append(text)
    return result


def require_scope_pattern(value: Any, path: str) -> str:
    pattern = require_string(value, path)
    if "\\" in pattern:
        raise ValidationError(path, "must use POSIX '/' separators, not backslashes")
    if pattern.startswith("/"):
        raise ValidationError(path, "must be relative to candidate_scope.root")
    parts = pattern.split("/")
    if any(part in {"", ".", ".."} for part in parts):
        raise ValidationError(
            path, "must not contain empty, '.', or '..' path segments"
        )
    return pattern


def normalize_scope_patterns(
    values: list[str], path: str, *, minimum: int = 0
) -> list[str]:
    if len(values) < minimum:
        raise ValidationError(path, f"must contain at least {minimum} item(s)")
    if len(values) > MAX_LIST_ITEMS:
        raise ValidationError(path, f"must contain at most {MAX_LIST_ITEMS} items")
    normalized: list[str] = []
    seen: set[str] = set()
    for index, value in enumerate(values):
        pattern = require_scope_pattern(value, f"{path}[{index}]")
        if pattern in seen:
            raise ValidationError(f"{path}[{index}]", f"duplicate value {pattern!r}")
        seen.add(pattern)
        normalized.append(pattern)
    return sorted(normalized, key=lambda item: item.encode("utf-8"))


def validate_candidate_scope(value: Any) -> dict[str, Any]:
    scope = require_object(value, "$.candidate_scope")
    require_exact_fields(scope, {"root", "included", "excluded"}, "$.candidate_scope")
    included = normalize_scope_patterns(
        require_list(scope["included"], "$.candidate_scope.included"),
        "$.candidate_scope.included",
        minimum=1,
    )
    excluded = normalize_scope_patterns(
        require_list(scope["excluded"], "$.candidate_scope.excluded"),
        "$.candidate_scope.excluded",
    )
    overlap = sorted(set(included) & set(excluded))
    if overlap:
        raise ValidationError(
            "$.candidate_scope",
            f"the same locator cannot be both included and excluded: {', '.join(overlap)}",
        )
    return {
        "root": require_string(scope["root"], "$.candidate_scope.root"),
        "included": included,
        "excluded": excluded,
    }


def validate_evidence(
    value: Any,
) -> tuple[list[dict[str, Any]], dict[str, dict[str, Any]]]:
    items = require_list(value, "$.evidence")
    result: list[dict[str, Any]] = []
    by_id: dict[str, dict[str, Any]] = {}
    fields = {"id", "kind", "result", "candidate_ref", "summary", "locator"}
    for index, raw_item in enumerate(items):
        path = f"$.evidence[{index}]"
        item = require_object(raw_item, path)
        require_exact_fields(item, fields, path)
        evidence_id = require_id(item["id"], f"{path}.id", "evidence")
        if evidence_id in by_id:
            raise ValidationError(f"{path}.id", f"duplicate evidence id {evidence_id!r}")
        kind = require_string(item["kind"], f"{path}.kind")
        if kind not in EVIDENCE_KINDS:
            raise ValidationError(
                f"{path}.kind", f"must be one of {sorted(EVIDENCE_KINDS)}"
            )
        evidence_result = require_string(item["result"], f"{path}.result")
        if evidence_result not in EVIDENCE_RESULTS:
            raise ValidationError(
                f"{path}.result", f"must be one of {sorted(EVIDENCE_RESULTS)}"
            )
        normalized = {
            "id": evidence_id,
            "kind": kind,
            "result": evidence_result,
            "candidate_ref": require_candidate_ref(
                item["candidate_ref"], f"{path}.candidate_ref"
            ),
            "summary": require_string(item["summary"], f"{path}.summary"),
            "locator": require_string(item["locator"], f"{path}.locator"),
        }
        result.append(normalized)
        by_id[evidence_id] = normalized
    return result, by_id


def validate_guards(
    value: Any,
    evidence_by_id: dict[str, dict[str, Any]],
    candidate_ref: str | None,
) -> tuple[list[dict[str, Any]], dict[str, dict[str, Any]]]:
    items = require_list(value, "$.guards")
    result: list[dict[str, Any]] = []
    by_id: dict[str, dict[str, Any]] = {}
    fields = {
        "id",
        "source",
        "invariant",
        "enforcement_point",
        "failure_check",
        "status",
        "evidence_ids",
        "blocked_reason",
    }
    for index, raw_item in enumerate(items):
        path = f"$.guards[{index}]"
        item = require_object(raw_item, path)
        require_exact_fields(item, fields, path)
        guard_id = require_id(item["id"], f"{path}.id", "guard")
        if guard_id in by_id:
            raise ValidationError(f"{path}.id", f"duplicate guard id {guard_id!r}")
        status = require_string(item["status"], f"{path}.status")
        if status not in GUARD_STATUSES:
            raise ValidationError(
                f"{path}.status", f"must be one of {sorted(GUARD_STATUSES)}"
            )
        evidence_ids = require_string_list(
            item["evidence_ids"], f"{path}.evidence_ids", id_kind="evidence"
        )
        for evidence_id in evidence_ids:
            if evidence_id not in evidence_by_id:
                raise ValidationError(
                    f"{path}.evidence_ids", f"unknown evidence id {evidence_id!r}"
                )
        blocked_reason = require_nullable_string(
            item["blocked_reason"], f"{path}.blocked_reason"
        )
        if status == "blocked" and blocked_reason is None:
            raise ValidationError(
                f"{path}.blocked_reason", "status 'blocked' requires a concrete reason"
            )
        if status != "blocked" and blocked_reason is not None:
            raise ValidationError(
                f"{path}.blocked_reason", "is allowed only when status is 'blocked'"
            )
        if status == "locally-evidenced":
            current_evidence = [
                evidence_by_id[evidence_id]
                for evidence_id in evidence_ids
                if evidence_by_id[evidence_id]["candidate_ref"] == candidate_ref
            ]
            if any(item["result"] != "pass" for item in current_evidence):
                raise ValidationError(
                    f"{path}.evidence_ids",
                    "status 'locally-evidenced' cannot cite current-candidate fail, "
                    "mixed, or inconclusive evidence",
                )
            proving_kinds = {"command", "test", "runtime", "log", "metric"}
            if not any(
                item["result"] == "pass" and item["kind"] in proving_kinds
                for item in current_evidence
            ):
                raise ValidationError(
                    f"{path}.evidence_ids",
                    "status 'locally-evidenced' requires referenced current-candidate "
                    "passing command, test, runtime, log, or metric evidence; code or "
                    "document evidence alone is insufficient",
                )
        normalized = {
            "id": guard_id,
            "source": require_string(item["source"], f"{path}.source"),
            "invariant": require_string(item["invariant"], f"{path}.invariant"),
            "enforcement_point": require_string(
                item["enforcement_point"], f"{path}.enforcement_point"
            ),
            "failure_check": require_string(
                item["failure_check"], f"{path}.failure_check"
            ),
            "status": status,
            "evidence_ids": evidence_ids,
            "blocked_reason": blocked_reason,
        }
        result.append(normalized)
        by_id[guard_id] = normalized
    return result, by_id


def validate_effect_surfaces(
    value: Any,
    guard_by_id: dict[str, dict[str, Any]],
) -> list[dict[str, Any]]:
    items = require_list(value, "$.effect_surfaces")
    if not items:
        raise ValidationError("$.effect_surfaces", "must contain at least one surface")
    result: list[dict[str, Any]] = []
    seen: set[str] = set()
    fields = {"id", "description", "guard_ids", "not_applicable_reason"}
    for index, raw_item in enumerate(items):
        path = f"$.effect_surfaces[{index}]"
        item = require_object(raw_item, path)
        require_exact_fields(item, fields, path)
        surface_id = require_id(item["id"], f"{path}.id", "surface")
        if surface_id in seen:
            raise ValidationError(f"{path}.id", f"duplicate surface id {surface_id!r}")
        seen.add(surface_id)
        guard_ids = require_string_list(
            item["guard_ids"], f"{path}.guard_ids", id_kind="guard"
        )
        for guard_id in guard_ids:
            if guard_id not in guard_by_id:
                raise ValidationError(
                    f"{path}.guard_ids", f"unknown guard id {guard_id!r}"
                )
        not_applicable_reason = require_nullable_string(
            item["not_applicable_reason"], f"{path}.not_applicable_reason"
        )
        if guard_ids and not_applicable_reason is not None:
            raise ValidationError(
                path,
                "must choose guard mapping or not_applicable_reason, not both",
            )
        result.append(
            {
                "id": surface_id,
                "description": require_string(
                    item["description"], f"{path}.description"
                ),
                "guard_ids": guard_ids,
                "not_applicable_reason": not_applicable_reason,
            }
        )
    return result


def validate(payload: Any) -> dict[str, Any]:
    root = require_object(payload, "$")
    fields = {
        "schema_version",
        "contract_id",
        "intent",
        "critical_journeys",
        "assumptions",
        "non_goals",
        "effect_surfaces",
        "guards",
        "candidate_ref",
        "candidate_scope",
        "evidence",
    }
    require_exact_fields(root, fields, "$")
    if type(root["schema_version"]) is not int or root["schema_version"] != SCHEMA_VERSION:
        raise ValidationError("$.schema_version", f"must be integer {SCHEMA_VERSION}")

    candidate_ref = require_optional_candidate_ref(
        root["candidate_ref"], "$.candidate_ref"
    )
    evidence, evidence_by_id = validate_evidence(root["evidence"])
    guards, guard_by_id = validate_guards(
        root["guards"], evidence_by_id, candidate_ref
    )
    effect_surfaces = validate_effect_surfaces(root["effect_surfaces"], guard_by_id)
    referenced_guard_ids = {
        guard_id for surface in effect_surfaces for guard_id in surface["guard_ids"]
    }
    orphan_guard_ids = sorted(set(guard_by_id) - referenced_guard_ids)
    if orphan_guard_ids:
        raise ValidationError(
            "$.guards",
            "every guard must protect at least one effect surface; orphan guard(s): "
            + ", ".join(orphan_guard_ids),
        )

    return {
        "schema_version": SCHEMA_VERSION,
        "contract_id": require_contract_id(root["contract_id"], "$.contract_id"),
        "intent": require_string(root["intent"], "$.intent"),
        "critical_journeys": require_string_list(
            root["critical_journeys"], "$.critical_journeys", minimum=1
        ),
        "assumptions": require_string_list(root["assumptions"], "$.assumptions"),
        "non_goals": require_string_list(root["non_goals"], "$.non_goals"),
        "effect_surfaces": effect_surfaces,
        "guards": guards,
        "candidate_ref": candidate_ref,
        "candidate_scope": validate_candidate_scope(root["candidate_scope"]),
        "evidence": evidence,
    }


def summary(data: dict[str, Any]) -> dict[str, Any]:
    """Return only build-state facts; never emit a release-readiness verdict."""

    return {
        "candidate_frozen": data["candidate_ref"] is not None,
        "candidate_ref": data["candidate_ref"],
        "open_guards": sorted(
            item["id"]
            for item in data["guards"]
            if item["status"] in {"derived", "blocked"}
        ),
        "stale_evidence": sorted(
            item["id"]
            for item in data["evidence"]
            if item["candidate_ref"] != data["candidate_ref"]
        ),
        "unmapped_surfaces": sorted(
            item["id"]
            for item in data["effect_surfaces"]
            if not item["guard_ids"] and item["not_applicable_reason"] is None
        ),
        "unproven_guards": sorted(
            item["id"]
            for item in data["guards"]
            if item["status"] == "implemented"
        ),
        "valid": True,
    }


def load_contract(path: Path) -> dict[str, Any]:
    try:
        size = path.stat().st_size
    except OSError as exc:
        raise ValidationError("$", f"cannot read {path}: {exc}") from exc
    if size > MAX_INPUT_BYTES:
        raise ValidationError("$", f"input exceeds {MAX_INPUT_BYTES} bytes")
    try:
        payload = json.loads(
            path.read_text(encoding="utf-8"),
            object_pairs_hook=reject_duplicate_keys,
            parse_constant=reject_constant,
        )
    except ValidationError:
        raise
    except (OSError, UnicodeDecodeError, json.JSONDecodeError, ValueError, RecursionError) as exc:
        raise ValidationError("$", f"invalid UTF-8 JSON: {exc}") from exc
    return validate(payload)


def glob_matches(relative_path: str, pattern: str) -> bool:
    """Match POSIX path segments; '**' spans zero or more complete segments."""

    path_parts = tuple(relative_path.split("/"))
    pattern_parts = tuple(pattern.split("/"))
    memo: dict[tuple[int, int], bool] = {}

    def visit(path_index: int, pattern_index: int) -> bool:
        key = (path_index, pattern_index)
        if key in memo:
            return memo[key]
        if pattern_index == len(pattern_parts):
            result = path_index == len(path_parts)
        elif pattern_parts[pattern_index] == "**":
            result = visit(path_index, pattern_index + 1) or (
                path_index < len(path_parts)
                and visit(path_index + 1, pattern_index)
            )
        else:
            result = (
                path_index < len(path_parts)
                and fnmatch.fnmatchcase(
                    path_parts[path_index], pattern_parts[pattern_index]
                )
                and visit(path_index + 1, pattern_index + 1)
            )
        memo[key] = result
        return result

    return visit(0, 0)


def validate_filesystem_locator(relative_path: str) -> None:
    if any(
        unicodedata.category(character) in {"Cc", "Cs"}
        or character in BIDI_CONTROL_CHARACTERS
        for character in relative_path
    ):
        raise ValidationError(
            "$.candidate_scope.root",
            "candidate paths must not contain control, surrogate, or "
            "bidirectional-control characters",
        )


def hash_regular_file(path: Path, root: Path) -> str:
    if path.is_symlink():
        raise ValidationError(
            "$.candidate_scope.root", f"refusing symlink in candidate scope: {path}"
        )
    try:
        resolved = path.resolve(strict=True)
        resolved.relative_to(root)
    except (OSError, ValueError) as exc:
        raise ValidationError(
            "$.candidate_scope.root",
            f"candidate file escapes or cannot be resolved within root: {path}",
        ) from exc

    flags = os.O_RDONLY | getattr(os, "O_CLOEXEC", 0) | getattr(os, "O_NOFOLLOW", 0)
    try:
        descriptor = os.open(path, flags)
    except OSError as exc:
        raise ValidationError(
            "$.candidate_scope.root", f"cannot safely open candidate file {path}: {exc}"
        ) from exc
    try:
        metadata = os.fstat(descriptor)
        if not stat.S_ISREG(metadata.st_mode):
            raise ValidationError(
                "$.candidate_scope.root", f"candidate entry is not a regular file: {path}"
            )
        digest = hashlib.sha256()
        with os.fdopen(descriptor, "rb", closefd=True) as handle:
            descriptor = -1
            while chunk := handle.read(1024 * 1024):
                digest.update(chunk)
        return digest.hexdigest()
    finally:
        if descriptor >= 0:
            os.close(descriptor)


def digest_candidate(
    root_value: Path,
    include_values: list[str],
    exclude_values: list[str],
) -> dict[str, Any]:
    """Hash selected regular files without returning their paths or contents."""

    try:
        if root_value.is_symlink():
            raise ValidationError(
                "$.candidate_scope.root", "candidate root must not be a symlink"
            )
        root = root_value.resolve(strict=True)
    except ValidationError:
        raise
    except OSError as exc:
        raise ValidationError(
            "$.candidate_scope.root", f"cannot resolve candidate root: {exc}"
        ) from exc
    if not root.is_dir():
        raise ValidationError("$.candidate_scope.root", "candidate root must be a directory")

    included = normalize_scope_patterns(
        include_values, "$.candidate_scope.included", minimum=1
    )
    excluded = normalize_scope_patterns(
        exclude_values, "$.candidate_scope.excluded"
    )
    overlap = sorted(set(included) & set(excluded))
    if overlap:
        raise ValidationError(
            "$.candidate_scope",
            f"the same locator cannot be both included and excluded: {', '.join(overlap)}",
        )

    def matches_any(relative_path: str, patterns: list[str]) -> bool:
        return any(glob_matches(relative_path, pattern) for pattern in patterns)

    selected: list[tuple[str, Path]] = []

    def walk(directory: Path, relative_parent: str = "") -> None:
        try:
            with os.scandir(directory) as iterator:
                entries = list(iterator)
                for entry in entries:
                    validate_filesystem_locator(entry.name)
                entries.sort(key=lambda item: item.name.encode("utf-8"))
        except OSError as exc:
            raise ValidationError(
                "$.candidate_scope.root", f"cannot enumerate candidate directory: {exc}"
            ) from exc
        for entry in entries:
            relative_path = (
                f"{relative_parent}/{entry.name}" if relative_parent else entry.name
            )
            validate_filesystem_locator(relative_path)
            if matches_any(relative_path, excluded):
                continue
            entry_path = Path(entry.path)
            if entry.is_symlink():
                raise ValidationError(
                    "$.candidate_scope.root",
                    f"refusing symlink in candidate scope: {relative_path}",
                )
            try:
                is_directory = entry.is_dir(follow_symlinks=False)
                is_file = entry.is_file(follow_symlinks=False)
            except OSError as exc:
                raise ValidationError(
                    "$.candidate_scope.root",
                    f"cannot inspect candidate entry {relative_path}: {exc}",
                ) from exc
            if is_directory:
                walk(entry_path, relative_path)
            elif is_file:
                if matches_any(relative_path, included):
                    selected.append((relative_path, entry_path))
            elif matches_any(relative_path, included):
                raise ValidationError(
                    "$.candidate_scope.root",
                    f"included candidate entry is not a regular file: {relative_path}",
                )

    walk(root)
    if not selected:
        raise ValidationError(
            "$.candidate_scope.included", "include patterns matched no regular files"
        )

    manifest_digest = hashlib.sha256()
    for relative_path, path in sorted(
        selected, key=lambda item: item[0].encode("utf-8")
    ):
        file_digest = hash_regular_file(path, root)
        manifest_digest.update(file_digest.encode("ascii"))
        manifest_digest.update(b"  ")
        manifest_digest.update(relative_path.encode("utf-8"))
        manifest_digest.update(b"\n")

    return {
        "candidate_ref": "sha256:" + manifest_digest.hexdigest(),
        "candidate_scope": {
            "root": ".",
            "included": included,
            "excluded": excluded,
        },
    }


def build_parser() -> argparse.ArgumentParser:
    parser = JsonArgumentParser(description=__doc__)
    subparsers = parser.add_subparsers(dest="command", required=True)
    validate_parser = subparsers.add_parser(
        "validate", help="validate a Build Contract and print its deterministic summary"
    )
    validate_parser.add_argument("contract", type=Path)
    validate_parser.add_argument(
        "--pretty", action="store_true", help="pretty-print the JSON summary"
    )
    digest_parser = subparsers.add_parser(
        "digest", help="hash included regular files under one explicit root"
    )
    digest_parser.add_argument("root", type=Path)
    digest_parser.add_argument(
        "--include",
        action="append",
        required=True,
        metavar="GLOB",
        help="relative POSIX glob to include; repeat for multiple globs",
    )
    digest_parser.add_argument(
        "--exclude",
        action="append",
        default=[],
        metavar="GLOB",
        help="relative POSIX glob to exclude; repeat for multiple globs",
    )
    digest_parser.add_argument(
        "--pretty", action="store_true", help="pretty-print the JSON result"
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        if args.command == "validate":
            result = summary(load_contract(args.contract))
        else:
            result = digest_candidate(args.root, args.include, args.exclude)
    except ValidationError as exc:
        emit_error("validation_error", exc.path, exc.message)
        return 1
    print(
        json.dumps(
            result,
            ensure_ascii=False,
            indent=2 if args.pretty else None,
            separators=None if args.pretty else (",", ":"),
            sort_keys=True,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
