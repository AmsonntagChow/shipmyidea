#!/usr/bin/env python3
"""Validate ShipMyIdea's Skill, plugin manifests, mirrors, and eval definitions."""

from __future__ import annotations

import json
import importlib.util
import re
import subprocess
import sys
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
SKILL_DIR = ROOT / "skills" / "shipmyidea"
SKILL_FILE = SKILL_DIR / "SKILL.md"
PACKAGED_SKILL_DIR = ROOT / "plugins" / "shipmyidea" / "skills" / "shipmyidea"
NAME_PATTERN = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
SEMVER_PATTERN = re.compile(r"^(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)$")
LINKED_PATH_PATTERN = re.compile(r"`((?:references|scripts)/[A-Za-z0-9_.-]+)`")

REQUIRED_FILES = [
    "README.md",
    "README.zh-CN.md",
    "LICENSE",
    "SECURITY.md",
    "CONTRIBUTING.md",
    "PRIVACY.md",
    "TERMS.md",
    ".claude-plugin/plugin.json",
    ".claude-plugin/marketplace.json",
    ".agents/plugins/marketplace.json",
    "plugins/shipmyidea/.codex-plugin/plugin.json",
    "skills/shipmyidea/SKILL.md",
    "skills/shipmyidea/agents/openai.yaml",
    "skills/shipmyidea/references/build-contract.md",
    "skills/shipmyidea/references/guard-selection.md",
    "skills/shipmyidea/references/guards-frontend.md",
    "skills/shipmyidea/references/guards-backend-data.md",
    "skills/shipmyidea/references/guards-agent-tools.md",
    "skills/shipmyidea/scripts/build_contract.py",
    "evals/trigger_cases.json",
    "evals/execution_cases.json",
    "evals/FORWARD_TESTS.md",
    "evals/contracts/locally-evidenced.json",
    "submission/PLUGIN_DIRECTORY.md",
    "submission/plugin-test-cases.json",
    "scripts/sync_codex_plugin.py",
    "scripts/validate_repo.py",
    "tests/test_build_contract.py",
    ".github/CODEOWNERS",
    ".github/PULL_REQUEST_TEMPLATE.md",
    ".github/ISSUE_TEMPLATE/skill-bug.yml",
    ".github/workflows/ci.yml",
]


def load_json(relative: str, errors: list[str]) -> Any:
    path = ROOT / relative
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        errors.append(f"{relative}: invalid JSON: {exc}")
        return None


def parse_frontmatter(text: str, errors: list[str]) -> tuple[dict[str, str], str]:
    lines = text.splitlines()
    if not lines or lines[0] != "---":
        errors.append("SKILL.md must start with YAML frontmatter")
        return {}, text
    try:
        end = lines.index("---", 1)
    except ValueError:
        errors.append("SKILL.md frontmatter has no closing delimiter")
        return {}, text
    fields: dict[str, str] = {}
    for line_number, line in enumerate(lines[1:end], start=2):
        if ":" not in line:
            errors.append(f"SKILL.md:{line_number}: invalid frontmatter line")
            continue
        key, raw_value = line.split(":", 1)
        key = key.strip()
        raw_value = raw_value.strip()
        if not key or key in fields:
            errors.append(f"SKILL.md:{line_number}: empty or duplicate frontmatter key")
            continue
        if raw_value.startswith('"'):
            try:
                value = json.loads(raw_value)
            except json.JSONDecodeError as exc:
                errors.append(f"SKILL.md:{line_number}: invalid quoted value: {exc}")
                continue
        else:
            value = raw_value
        if not isinstance(value, str):
            errors.append(f"SKILL.md:{line_number}: frontmatter value must be a string")
            continue
        fields[key] = value
    return fields, "\n".join(lines[end + 1 :])


def directory_files(root: Path) -> list[Path]:
    if not root.is_dir():
        return []
    return sorted(
        path.relative_to(root)
        for path in root.rglob("*")
        if path.is_file()
        and "__pycache__" not in path.relative_to(root).parts
        and path.suffix not in {".pyc", ".pyo"}
    )


def validate_required_files(errors: list[str]) -> None:
    for relative in REQUIRED_FILES:
        if not (ROOT / relative).is_file():
            errors.append(f"missing required file {relative}")


def validate_skill(errors: list[str]) -> None:
    if not SKILL_FILE.is_file():
        return
    text = SKILL_FILE.read_text(encoding="utf-8")
    fields, body = parse_frontmatter(text, errors)
    if set(fields) != {"name", "description"}:
        errors.append(
            "SKILL.md frontmatter must contain exactly name and description; "
            f"received {sorted(fields)}"
        )
    if fields.get("name") != "shipmyidea" or not NAME_PATTERN.fullmatch(
        fields.get("name", "")
    ):
        errors.append("Skill name must be exactly 'shipmyidea' in lowercase hyphen-case")
    description = fields.get("description", "")
    if not 1 <= len(description) <= 1024:
        errors.append("Skill description must contain 1-1024 characters")
    if "[TODO" in text:
        errors.append("SKILL.md contains a TODO placeholder")
    if len(body.splitlines()) > 500:
        errors.append("SKILL.md body exceeds 500 lines")

    linked = set(LINKED_PATH_PATTERN.findall(text))
    for relative in sorted(linked):
        if not (SKILL_DIR / relative).is_file():
            errors.append(f"SKILL.md references missing path {relative}")
    for directory, suffix in (("references", "*.md"), ("scripts", "*")):
        for path in sorted((SKILL_DIR / directory).glob(suffix)):
            if path.is_file() and path.suffix not in {".pyc", ".pyo"}:
                relative = f"{directory}/{path.name}"
                if relative not in linked:
                    errors.append(f"unreachable Skill resource {relative}")

    metadata_path = SKILL_DIR / "agents" / "openai.yaml"
    if metadata_path.is_file():
        metadata = metadata_path.read_text(encoding="utf-8")
        if "$shipmyidea" not in metadata:
            errors.append("agents/openai.yaml default prompt must mention $shipmyidea")
        if "Turn ideas into locally proven software" not in metadata:
            errors.append("agents/openai.yaml description is out of sync")


def validate_manifests(errors: list[str]) -> None:
    claude = load_json(".claude-plugin/plugin.json", errors)
    claude_market = load_json(".claude-plugin/marketplace.json", errors)
    codex = load_json("plugins/shipmyidea/.codex-plugin/plugin.json", errors)
    codex_market = load_json(".agents/plugins/marketplace.json", errors)
    if not all(isinstance(item, dict) for item in (claude, claude_market, codex, codex_market)):
        return

    for label, manifest in (("Claude", claude), ("Codex", codex)):
        if manifest.get("name") != "shipmyidea":
            errors.append(f"{label} manifest name must be 'shipmyidea'")
        version = manifest.get("version")
        if not isinstance(version, str) or not SEMVER_PATTERN.fullmatch(version):
            errors.append(f"{label} manifest version must be strict semver")
        if manifest.get("repository") != "https://github.com/AmsonntagChow/shipmyidea":
            errors.append(f"{label} manifest repository URL is incorrect")
        if manifest.get("license") != "MIT":
            errors.append(f"{label} manifest license must be MIT")
        if not isinstance(manifest.get("description"), str) or not manifest["description"].strip():
            errors.append(f"{label} manifest description must be non-empty")

    if claude.get("version") != codex.get("version"):
        errors.append("Claude and Codex manifest versions must match")
    if claude.get("displayName") != "ShipMyIdea":
        errors.append("Claude displayName must be ShipMyIdea")
    if claude_market.get("name") != "amsonntagchow-shipmyidea":
        errors.append("Claude marketplace name must be amsonntagchow-shipmyidea")
    claude_entries = claude_market.get("plugins")
    if not isinstance(claude_entries, list) or len(claude_entries) != 1:
        errors.append("Claude marketplace must contain exactly one plugin")
    else:
        entry = claude_entries[0]
        if not isinstance(entry, dict) or entry.get("name") != "shipmyidea":
            errors.append("Claude marketplace plugin name must be shipmyidea")
        elif entry.get("version") != claude.get("version"):
            errors.append("Claude marketplace and plugin versions must match")

    if codex_market.get("name") != "shipmyidea":
        errors.append("Codex marketplace name must be shipmyidea")
    codex_entries = codex_market.get("plugins")
    if not isinstance(codex_entries, list) or len(codex_entries) != 1:
        errors.append("Codex marketplace must contain exactly one plugin")
    else:
        entry = codex_entries[0]
        expected_source = {"source": "local", "path": "./plugins/shipmyidea"}
        if not isinstance(entry, dict) or entry.get("name") != "shipmyidea":
            errors.append("Codex marketplace plugin name must be shipmyidea")
        elif entry.get("source") != expected_source:
            errors.append("Codex marketplace source must point to ./plugins/shipmyidea")
        policy = entry.get("policy") if isinstance(entry, dict) else None
        if policy != {"installation": "AVAILABLE", "authentication": "ON_INSTALL"}:
            errors.append("Codex marketplace policy must use the public installation defaults")

    readme = (ROOT / "README.md").read_text(encoding="utf-8") if (ROOT / "README.md").is_file() else ""
    expected_install = f"codex plugin add shipmyidea@{codex_market.get('name', '')}"
    if expected_install not in readme:
        errors.append(f"README must contain exact Codex selector: {expected_install}")

    submission_path = ROOT / "submission" / "PLUGIN_DIRECTORY.md"
    if submission_path.is_file():
        submission = submission_path.read_text(encoding="utf-8")
        archive_versions = re.findall(
            r"dist/shipmyidea-plugin-([0-9]+\.[0-9]+\.[0-9]+)\.zip",
            submission,
        )
        if len(archive_versions) != 1:
            errors.append(
                "submission sheet must contain exactly one versioned ShipMyIdea archive"
            )
        elif archive_versions[0] != codex.get("version"):
            errors.append(
                "submission archive version must match the Codex plugin manifest"
            )


def validate_evals(errors: list[str]) -> None:
    triggers = load_json("evals/trigger_cases.json", errors)
    executions = load_json("evals/execution_cases.json", errors)
    if isinstance(triggers, dict):
        cases = triggers.get("cases")
        if not isinstance(cases, list) or not cases:
            errors.append("trigger evals must contain cases")
        else:
            ids: set[str] = set()
            positives = negatives = 0
            for index, case in enumerate(cases):
                if not isinstance(case, dict):
                    errors.append(f"trigger case {index} must be an object")
                    continue
                case_id = case.get("id")
                if not isinstance(case_id, str) or case_id in ids:
                    errors.append(f"trigger case {index} has missing or duplicate id")
                else:
                    ids.add(case_id)
                should_trigger = case.get("should_trigger")
                if type(should_trigger) is not bool:
                    errors.append(f"trigger case {case_id!r} needs boolean should_trigger")
                elif should_trigger:
                    positives += 1
                else:
                    negatives += 1
            if not positives or not negatives:
                errors.append("trigger evals need both positive and negative cases")
    if isinstance(executions, dict):
        cases = executions.get("cases")
        if not isinstance(cases, list) or len(cases) < 3:
            errors.append("execution evals must contain at least three cases")
        else:
            ids: set[str] = set()
            for index, case in enumerate(cases):
                if not isinstance(case, dict):
                    errors.append(f"execution case {index} must be an object")
                    continue
                case_id = case.get("id")
                if not isinstance(case_id, str) or case_id in ids:
                    errors.append(f"execution case {index} has missing or duplicate id")
                else:
                    ids.add(case_id)
                assertions = case.get("skill_specific_assertions")
                if (
                    not isinstance(assertions, list)
                    or not assertions
                    or not all(isinstance(item, str) and item.strip() for item in assertions)
                ):
                    errors.append(f"execution case {case_id!r} needs non-empty assertions")


def validate_mirror(errors: list[str]) -> None:
    if directory_files(SKILL_DIR) != directory_files(PACKAGED_SKILL_DIR):
        errors.append("Codex plugin Skill file list differs from canonical Skill")
        return
    for relative in directory_files(SKILL_DIR):
        if (SKILL_DIR / relative).read_bytes() != (PACKAGED_SKILL_DIR / relative).read_bytes():
            errors.append(f"Codex plugin differs from canonical Skill: {relative}")


def validate_contract_fixture(errors: list[str]) -> None:
    script = SKILL_DIR / "scripts" / "build_contract.py"
    fixture = ROOT / "evals" / "contracts" / "locally-evidenced.json"
    if not script.is_file() or not fixture.is_file():
        return
    result = subprocess.run(
        [sys.executable, "-B", str(script), "validate", str(fixture)],
        cwd=ROOT,
        capture_output=True,
        check=False,
        text=True,
    )
    if result.returncode:
        errors.append(
            "locally evidenced Build Contract fixture failed: "
            + (result.stderr.strip() or result.stdout.strip())
        )
        return
    try:
        output = json.loads(result.stdout)
    except json.JSONDecodeError as exc:
        errors.append(f"Build Contract fixture emitted invalid JSON: {exc}")
        return
    for field in ("unmapped_surfaces", "open_guards", "unproven_guards", "stale_evidence"):
        if output.get(field) != []:
            errors.append(f"locally evidenced fixture must have empty {field}")
    if output.get("valid") is not True:
        errors.append("locally evidenced fixture summary must be valid")


def validate_documented_contract(errors: list[str]) -> None:
    reference = SKILL_DIR / "references" / "build-contract.md"
    script = SKILL_DIR / "scripts" / "build_contract.py"
    if not reference.is_file() or not script.is_file():
        return
    text = reference.read_text(encoding="utf-8")
    match = re.search(r"```json\n(\{.*?\})\n```", text, flags=re.DOTALL)
    if match is None:
        errors.append("build-contract.md must contain a JSON contract example")
        return
    try:
        payload = json.loads(match.group(1))
    except json.JSONDecodeError as exc:
        errors.append(f"build-contract.md JSON example is invalid: {exc}")
        return
    spec = importlib.util.spec_from_file_location("shipmyidea_build_contract", script)
    if spec is None or spec.loader is None:
        errors.append("could not load build_contract.py for documentation validation")
        return
    module = importlib.util.module_from_spec(spec)
    try:
        spec.loader.exec_module(module)
        module.validate(payload)
    except Exception as exc:  # The validator provides its own precise schema error.
        errors.append(f"build-contract.md example disagrees with validator: {exc}")


def validate_no_placeholders_or_caches(errors: list[str]) -> None:
    packaged_root = ROOT / "plugins" / "shipmyidea"
    for path in packaged_root.rglob("*") if packaged_root.exists() else []:
        relative = path.relative_to(ROOT)
        if "__pycache__" in relative.parts or path.suffix in {".pyc", ".pyo"}:
            errors.append(f"generated cache must not ship: {relative}")
    for root in (SKILL_DIR, packaged_root):
        for path in root.rglob("*") if root.exists() else []:
            relative = path.relative_to(ROOT)
            if "__pycache__" in relative.parts or path.suffix in {".pyc", ".pyo"}:
                continue
            if path.is_file() and path.suffix in {".md", ".json", ".yaml", ".py"}:
                try:
                    text = path.read_text(encoding="utf-8")
                except UnicodeDecodeError:
                    continue
                if "[TODO:" in text:
                    errors.append(f"placeholder remains in {relative}")


def main() -> int:
    errors: list[str] = []
    validate_required_files(errors)
    validate_skill(errors)
    validate_manifests(errors)
    validate_evals(errors)
    validate_mirror(errors)
    validate_contract_fixture(errors)
    validate_documented_contract(errors)
    validate_no_placeholders_or_caches(errors)

    sync_script = ROOT / "scripts" / "sync_codex_plugin.py"
    if sync_script.is_file():
        result = subprocess.run(
            [sys.executable, str(sync_script), "--check"],
            cwd=ROOT,
            capture_output=True,
            check=False,
            text=True,
        )
        if result.returncode:
            errors.append(result.stderr.strip() or result.stdout.strip() or "Skill mirror check failed")

    if errors:
        for error in errors:
            print(f"ERROR: {error}", file=sys.stderr)
        return 1
    print("Repository validation passed")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
