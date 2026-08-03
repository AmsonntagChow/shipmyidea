from __future__ import annotations

import hashlib
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SCRIPT_DIR = ROOT / "skills" / "shipmyidea" / "scripts"
SCRIPT = SCRIPT_DIR / "build_contract.py"
sys.path.insert(0, str(SCRIPT_DIR))

import build_contract  # noqa: E402


CURRENT_GIT_REF = "git:" + "a" * 40
CURRENT_SHA_REF = "sha256:" + "b" * 64
OLD_REF = "git:" + "c" * 40


def valid_contract() -> dict:
    return {
        "schema_version": 1,
        "contract_id": "shipmyidea/example-001",
        "intent": "Let a visitor save one short idea and see it after refresh.",
        "critical_journeys": [
            "A first-time visitor saves an idea.",
            "The saved idea survives a hard refresh.",
        ],
        "assumptions": ["The first version serves one local user."],
        "non_goals": ["Public launch", "Multi-user collaboration"],
        "effect_surfaces": [
            {
                "id": "S-001",
                "description": "The save action writes durable local state.",
                "guard_ids": ["G-001"],
                "not_applicable_reason": None,
            },
            {
                "id": "S-002",
                "description": "Refresh restores the latest saved value.",
                "guard_ids": ["G-002"],
                "not_applicable_reason": None,
            },
            {
                "id": "S-003",
                "description": "Input length is bounded before persistence.",
                "guard_ids": ["G-003", "G-004"],
                "not_applicable_reason": None,
            },
            {
                "id": "S-004",
                "description": "No external messages are sent in this local slice.",
                "guard_ids": [],
                "not_applicable_reason": "The candidate has no messaging integration.",
            },
        ],
        "guards": [
            {
                "id": "G-001",
                "source": "The save-and-refresh critical journey.",
                "invariant": "A successful save remains visible after refresh.",
                "enforcement_point": "The storage write and restore functions.",
                "failure_check": "Save an idea, refresh, and compare the restored value.",
                "status": "locally-evidenced",
                "evidence_ids": ["E-001"],
                "blocked_reason": None,
            },
            {
                "id": "G-002",
                "source": "The refresh critical journey.",
                "invariant": "Restore reads the latest successfully saved value.",
                "enforcement_point": "The application startup restore path.",
                "failure_check": "Reload with stored state and inspect the rendered value.",
                "status": "implemented",
                "evidence_ids": [],
                "blocked_reason": None,
            },
            {
                "id": "G-003",
                "source": "The bounded-input assumption.",
                "invariant": "UI and persistence enforce one input limit.",
                "enforcement_point": "The shared input validation function.",
                "failure_check": "Submit a value one character above the limit.",
                "status": "derived",
                "evidence_ids": ["E-002"],
                "blocked_reason": None,
            },
            {
                "id": "G-004",
                "source": "The browser oversized-input path.",
                "invariant": "Oversized input never reaches persistence.",
                "enforcement_point": "The browser submit handler.",
                "failure_check": "Submit oversized input and inspect durable state.",
                "status": "blocked",
                "evidence_ids": [],
                "blocked_reason": "The browser runtime is unavailable in this session.",
            },
        ],
        "candidate_ref": CURRENT_GIT_REF,
        "candidate_scope": {
            "root": ".",
            "included": ["src/**", "tests/**"],
            "excluded": [".git/**", "dist/**"],
        },
        "evidence": [
            {
                "id": "E-001",
                "kind": "test",
                "result": "pass",
                "candidate_ref": CURRENT_GIT_REF,
                "summary": "The save-and-reload test passed.",
                "locator": "python -m unittest tests.test_save_reload",
            },
            {
                "id": "E-002",
                "kind": "code",
                "result": "pass",
                "candidate_ref": OLD_REF,
                "summary": "An earlier candidate declared a UI input limit.",
                "locator": "src/form.py:18",
            },
        ],
    }


class BuildContractValidationTests(unittest.TestCase):
    def assert_invalid(self, payload: dict, path: str) -> build_contract.ValidationError:
        with self.assertRaises(build_contract.ValidationError) as context:
            build_contract.validate(payload)
        self.assertEqual(context.exception.path, path)
        return context.exception

    def test_valid_contract_has_deterministic_non_judgmental_summary(self):
        data = build_contract.validate(valid_contract())
        self.assertEqual(
            build_contract.summary(data),
            {
                "candidate_frozen": True,
                "candidate_ref": CURRENT_GIT_REF,
                "open_guards": ["G-003", "G-004"],
                "stale_evidence": ["E-002"],
                "unmapped_surfaces": [],
                "unproven_guards": ["G-002"],
                "valid": True,
            },
        )

    def test_summary_order_does_not_depend_on_input_order(self):
        first = valid_contract()
        second = valid_contract()
        second["guards"] = list(reversed(second["guards"]))
        second["effect_surfaces"] = list(reversed(second["effect_surfaces"]))
        second["evidence"] = list(reversed(second["evidence"]))
        self.assertEqual(
            build_contract.summary(build_contract.validate(first)),
            build_contract.summary(build_contract.validate(second)),
        )

    def test_sha256_candidate_identity_is_supported(self):
        payload = valid_contract()
        payload["candidate_ref"] = CURRENT_SHA_REF
        payload["evidence"][0]["candidate_ref"] = CURRENT_SHA_REF
        data = build_contract.validate(payload)
        self.assertEqual(data["candidate_ref"], CURRENT_SHA_REF)
        self.assertEqual(build_contract.summary(data)["stale_evidence"], ["E-002"])

    def test_schema_version_is_exact_integer_one(self):
        for value in ("1", True, 2, None):
            with self.subTest(value=value):
                payload = valid_contract()
                payload["schema_version"] = value
                self.assert_invalid(payload, "$.schema_version")

    def test_top_level_schema_rejects_missing_and_extra_judgment_fields(self):
        missing = valid_contract()
        del missing["intent"]
        self.assert_invalid(missing, "$")

        for field, value in (
            ("verdict", "READY"),
            ("decision", "READY"),
            ("independently_verified", True),
        ):
            with self.subTest(field=field):
                extra = valid_contract()
                extra[field] = value
                self.assert_invalid(extra, "$")

    def test_candidate_ref_must_be_an_immutable_prefixed_digest(self):
        for value in (
            "main",
            "latest",
            "a" * 40,
            "git:" + "A" * 40,
            "sha256:" + "a" * 63,
        ):
            with self.subTest(value=value):
                payload = valid_contract()
                payload["candidate_ref"] = value
                self.assert_invalid(payload, "$.candidate_ref")

    def test_greenfield_contract_can_be_valid_before_a_candidate_exists(self):
        payload = valid_contract()
        payload["candidate_ref"] = None
        payload["evidence"] = []
        for guard in payload["guards"]:
            guard["evidence_ids"] = []
            if guard["status"] == "locally-evidenced":
                guard["status"] = "derived"

        result = build_contract.summary(build_contract.validate(payload))

        self.assertIsNone(result["candidate_ref"])
        self.assertFalse(result["candidate_frozen"])
        self.assertEqual(result["stale_evidence"], [])

    def test_unfrozen_candidate_cannot_have_locally_evidenced_guard(self):
        payload = valid_contract()
        payload["candidate_ref"] = None
        self.assert_invalid(payload, "$.guards[0].evidence_ids")

    def test_candidate_scope_is_small_but_exact(self):
        empty_included = valid_contract()
        empty_included["candidate_scope"]["included"] = []
        self.assert_invalid(empty_included, "$.candidate_scope.included")

        duplicate = valid_contract()
        duplicate["candidate_scope"]["included"] = ["src/**", "src/**"]
        self.assert_invalid(duplicate, "$.candidate_scope.included[1]")

        overlap = valid_contract()
        overlap["candidate_scope"]["excluded"].append("src/**")
        self.assert_invalid(overlap, "$.candidate_scope")

        extra = valid_contract()
        extra["candidate_scope"]["symlink_policy"] = "reject-all"
        self.assert_invalid(extra, "$.candidate_scope")

    def test_unmapped_effect_surface_is_valid_but_visible_in_summary(self):
        unmapped = valid_contract()
        unmapped["effect_surfaces"][0]["guard_ids"] = []
        unmapped["effect_surfaces"][1]["guard_ids"].append("G-001")
        result = build_contract.summary(build_contract.validate(unmapped))
        self.assertEqual(result["unmapped_surfaces"], ["S-001"])
        self.assertTrue(result["valid"])

    def test_effect_surface_cannot_be_mapped_and_not_applicable_at_once(self):
        contradictory = valid_contract()
        contradictory["effect_surfaces"][0]["not_applicable_reason"] = "Not used."
        self.assert_invalid(contradictory, "$.effect_surfaces[0]")

    def test_contract_needs_at_least_one_effect_surface(self):
        no_surfaces = valid_contract()
        no_surfaces["effect_surfaces"] = []
        self.assert_invalid(no_surfaces, "$.effect_surfaces")

    def test_orphan_guard_is_rejected_as_a_generic_checklist_item(self):
        payload = valid_contract()
        payload["effect_surfaces"][2]["guard_ids"] = ["G-003"]
        error = self.assert_invalid(payload, "$.guards")
        self.assertIn("G-004", error.message)

    def test_effect_surface_rejects_unknown_and_duplicate_guard_references(self):
        unknown = valid_contract()
        unknown["effect_surfaces"][0]["guard_ids"] = ["G-999"]
        self.assert_invalid(unknown, "$.effect_surfaces[0].guard_ids")

        duplicate = valid_contract()
        duplicate["effect_surfaces"][0]["guard_ids"] = ["G-001", "G-001"]
        self.assert_invalid(duplicate, "$.effect_surfaces[0].guard_ids[1]")

    def test_guard_status_vocabulary_excludes_release_and_independence_claims(self):
        for status in ("READY", "ready", "independently-verified", "verified-fixed"):
            with self.subTest(status=status):
                payload = valid_contract()
                payload["guards"][0]["status"] = status
                self.assert_invalid(payload, "$.guards[0].status")

    def test_locally_evidenced_requires_current_candidate_passing_evidence(self):
        stale_only = valid_contract()
        stale_only["guards"][0]["evidence_ids"] = ["E-002"]
        self.assert_invalid(stale_only, "$.guards[0].evidence_ids")

        current_fail = valid_contract()
        current_fail["evidence"][0]["result"] = "fail"
        self.assert_invalid(current_fail, "$.guards[0].evidence_ids")

        no_evidence = valid_contract()
        no_evidence["guards"][0]["evidence_ids"] = []
        self.assert_invalid(no_evidence, "$.guards[0].evidence_ids")

        unknown = valid_contract()
        unknown["guards"][0]["evidence_ids"] = ["E-999"]
        self.assert_invalid(unknown, "$.guards[0].evidence_ids")

    def test_locally_evidenced_requires_machine_or_runtime_evidence(self):
        for kind in ("code", "document"):
            with self.subTest(kind=kind):
                payload = valid_contract()
                payload["evidence"][0]["kind"] = kind
                self.assert_invalid(payload, "$.guards[0].evidence_ids")

        for kind in ("command", "test", "runtime", "log", "metric"):
            with self.subTest(kind=kind):
                payload = valid_contract()
                payload["evidence"][0]["kind"] = kind
                build_contract.validate(payload)

    def test_locally_evidenced_cannot_hide_current_nonpassing_evidence(self):
        for result in ("fail", "mixed", "inconclusive"):
            with self.subTest(result=result):
                payload = valid_contract()
                payload["evidence"].append(
                    {
                        "id": "E-003",
                        "kind": "test",
                        "result": result,
                        "candidate_ref": CURRENT_GIT_REF,
                        "summary": "A second current check did not pass.",
                        "locator": "python -m unittest tests.test_second_path",
                    }
                )
                payload["guards"][0]["evidence_ids"].append("E-003")
                self.assert_invalid(payload, "$.guards[0].evidence_ids")

        stale_failure = valid_contract()
        stale_failure["evidence"][1]["result"] = "fail"
        stale_failure["guards"][0]["evidence_ids"].append("E-002")
        build_contract.validate(stale_failure)

    def test_guard_uses_effect_derived_contract_fields_not_a_generic_description(self):
        payload = valid_contract()
        guard = payload["guards"][0]
        guard["description"] = guard.pop("source")
        self.assert_invalid(payload, "$.guards[0]")

    def test_blocked_reason_is_required_only_for_blocked_guards(self):
        missing = valid_contract()
        missing["guards"][3]["blocked_reason"] = None
        self.assert_invalid(missing, "$.guards[3].blocked_reason")

        misplaced = valid_contract()
        misplaced["guards"][1]["blocked_reason"] = "No runtime."
        self.assert_invalid(misplaced, "$.guards[1].blocked_reason")

    def test_duplicate_guard_surface_and_evidence_ids_are_rejected(self):
        duplicate_guard = valid_contract()
        duplicate_guard["guards"][1]["id"] = "G-001"
        self.assert_invalid(duplicate_guard, "$.guards[1].id")

        duplicate_surface = valid_contract()
        duplicate_surface["effect_surfaces"][1]["id"] = "S-001"
        self.assert_invalid(duplicate_surface, "$.effect_surfaces[1].id")

        duplicate_evidence = valid_contract()
        duplicate_evidence["evidence"][1]["id"] = "E-001"
        self.assert_invalid(duplicate_evidence, "$.evidence[1].id")

    def test_evidence_has_strict_shape_and_immutable_binding(self):
        mutable = valid_contract()
        mutable["evidence"][0]["candidate_ref"] = "main"
        self.assert_invalid(mutable, "$.evidence[0].candidate_ref")

        unknown_kind = valid_contract()
        unknown_kind["evidence"][0]["kind"] = "attestation"
        self.assert_invalid(unknown_kind, "$.evidence[0].kind")

        extra = valid_contract()
        extra["evidence"][0]["independently_verified"] = True
        self.assert_invalid(extra, "$.evidence[0]")

    def test_required_lists_are_unique_and_critical_journey_is_nonempty(self):
        empty = valid_contract()
        empty["critical_journeys"] = []
        self.assert_invalid(empty, "$.critical_journeys")

        duplicate = valid_contract()
        duplicate["non_goals"] = ["Public launch", "Public launch"]
        self.assert_invalid(duplicate, "$.non_goals[1]")

    def test_hidden_control_characters_are_rejected(self):
        payload = valid_contract()
        payload["intent"] = "Save an idea\u202e"
        self.assert_invalid(payload, "$.intent")


class CandidateDigestTests(unittest.TestCase):
    def make_tree(self, root: Path, *, reverse: bool = False) -> None:
        files = [
            ("src/a.txt", b"alpha\n"),
            ("src/nested/b.bin", b"\x00\x01beta"),
            ("tests/test_a.txt", b"test alpha\n"),
            ("ignored/secret.txt", b"DO-NOT-LEAK-THIS-CONTENT"),
            (".git/config", b"mutable metadata"),
        ]
        if reverse:
            files.reverse()
        for relative, content in files:
            path = root / relative
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(content)

    def expected_ref(self, root: Path, relative_paths: list[str]) -> str:
        manifest = hashlib.sha256()
        for relative in sorted(relative_paths, key=lambda item: item.encode("utf-8")):
            file_digest = hashlib.sha256((root / relative).read_bytes()).hexdigest()
            manifest.update(f"{file_digest}  {relative}\n".encode("utf-8"))
        return "sha256:" + manifest.hexdigest()

    def test_digest_hashes_a_sorted_regular_file_manifest(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory) / "candidate"
            root.mkdir()
            self.make_tree(root)
            result = build_contract.digest_candidate(
                root,
                ["tests/**", "src/**"],
                [".git/**", "ignored/**"],
            )
            expected = self.expected_ref(
                root, ["src/a.txt", "src/nested/b.bin", "tests/test_a.txt"]
            )
            self.assertEqual(result["candidate_ref"], expected)
            self.assertEqual(
                result["candidate_scope"],
                {
                    "root": ".",
                    "included": ["src/**", "tests/**"],
                    "excluded": [".git/**", "ignored/**"],
                },
            )

    def test_digest_is_independent_of_creation_and_glob_order(self):
        with tempfile.TemporaryDirectory() as directory:
            first_root = Path(directory) / "first"
            second_root = Path(directory) / "second"
            first_root.mkdir()
            second_root.mkdir()
            self.make_tree(first_root)
            self.make_tree(second_root, reverse=True)
            first = build_contract.digest_candidate(
                first_root,
                ["src/**", "tests/**"],
                ["ignored/**", ".git/**"],
            )
            second = build_contract.digest_candidate(
                second_root,
                ["tests/**", "src/**"],
                [".git/**", "ignored/**"],
            )
            self.assertEqual(first["candidate_ref"], second["candidate_ref"])
            self.assertEqual(
                first["candidate_scope"]["included"],
                second["candidate_scope"]["included"],
            )
            self.assertEqual(
                first["candidate_scope"]["excluded"],
                second["candidate_scope"]["excluded"],
            )

    def test_selected_content_changes_digest_but_excluded_content_does_not(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory) / "candidate"
            root.mkdir()
            self.make_tree(root)
            arguments = (root, ["src/**"], ["ignored/**", ".git/**"])
            original = build_contract.digest_candidate(*arguments)["candidate_ref"]
            (root / "ignored/secret.txt").write_text("changed secret", encoding="utf-8")
            excluded_change = build_contract.digest_candidate(*arguments)["candidate_ref"]
            self.assertEqual(original, excluded_change)
            (root / "src/a.txt").write_text("changed selected file", encoding="utf-8")
            selected_change = build_contract.digest_candidate(*arguments)["candidate_ref"]
            self.assertNotEqual(original, selected_change)

    def test_globs_cannot_escape_or_ambiguously_redeclare_scope(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "a.txt").write_text("a", encoding="utf-8")
            invalid_patterns = ("../**", "/tmp/**", "src//**", "src\\**", "./**")
            for pattern in invalid_patterns:
                with self.subTest(pattern=pattern):
                    with self.assertRaises(build_contract.ValidationError):
                        build_contract.digest_candidate(root, [pattern], [])
            with self.assertRaises(build_contract.ValidationError) as context:
                build_contract.digest_candidate(root, ["**"], ["**"])
            self.assertEqual(context.exception.path, "$.candidate_scope")

    def test_digest_rejects_empty_selection(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "a.txt").write_text("a", encoding="utf-8")
            with self.assertRaises(build_contract.ValidationError) as context:
                build_contract.digest_candidate(root, ["src/**"], [])
            self.assertEqual(context.exception.path, "$.candidate_scope.included")

    def test_digest_rejects_symlinks_in_nonexcluded_scope(self):
        with tempfile.TemporaryDirectory() as directory:
            base = Path(directory)
            root = base / "candidate"
            outside = base / "outside.txt"
            root.mkdir()
            (root / "src").mkdir()
            (root / "src/real.txt").write_text("real", encoding="utf-8")
            outside.write_text("outside", encoding="utf-8")
            os.symlink(outside, root / "src/escape.txt")
            with self.assertRaises(build_contract.ValidationError) as context:
                build_contract.digest_candidate(root, ["src/**"], [])
            self.assertEqual(context.exception.path, "$.candidate_scope.root")
            self.assertIn("symlink", context.exception.message)

    def test_explicitly_excluded_symlink_is_not_followed(self):
        with tempfile.TemporaryDirectory() as directory:
            base = Path(directory)
            root = base / "candidate"
            outside = base / "outside.txt"
            root.mkdir()
            (root / "src").mkdir()
            (root / "src/real.txt").write_text("real", encoding="utf-8")
            outside.write_text("outside", encoding="utf-8")
            os.symlink(outside, root / "src/escape.txt")
            result = build_contract.digest_candidate(
                root, ["src/**"], ["src/escape.txt"]
            )
            self.assertEqual(
                result["candidate_ref"], self.expected_ref(root, ["src/real.txt"])
            )

    def test_digest_rejects_a_symlink_root(self):
        with tempfile.TemporaryDirectory() as directory:
            base = Path(directory)
            actual = base / "actual"
            link = base / "link"
            actual.mkdir()
            (actual / "a.txt").write_text("a", encoding="utf-8")
            os.symlink(actual, link)
            with self.assertRaises(build_contract.ValidationError) as context:
                build_contract.digest_candidate(link, ["**"], [])
            self.assertEqual(context.exception.path, "$.candidate_scope.root")
            self.assertIn("symlink", context.exception.message)


class BuildContractCliTests(unittest.TestCase):
    def run_cli(self, *arguments: str) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            [sys.executable, str(SCRIPT), *arguments],
            capture_output=True,
            check=False,
            text=True,
        )

    def test_validate_command_prints_machine_readable_summary(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "build-contract.json"
            path.write_text(json.dumps(valid_contract()), encoding="utf-8")
            result = self.run_cli("validate", str(path))
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stderr, "")
        output = json.loads(result.stdout)
        self.assertTrue(output["valid"])
        self.assertTrue(output["candidate_frozen"])
        self.assertEqual(output["candidate_ref"], CURRENT_GIT_REF)
        self.assertEqual(output["unmapped_surfaces"], [])
        self.assertNotIn("decision", output)
        self.assertNotIn("verdict", output)

    def test_pretty_output_is_still_deterministic_json(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "build-contract.json"
            path.write_text(json.dumps(valid_contract()), encoding="utf-8")
            first = self.run_cli("validate", str(path), "--pretty")
            second = self.run_cli("validate", str(path), "--pretty")
        self.assertEqual(first.returncode, 0, first.stderr)
        self.assertEqual(first.stdout, second.stdout)
        self.assertIn('\n  "candidate_ref"', first.stdout)

    def test_invalid_contract_exits_one_and_reports_stable_path_on_stderr(self):
        payload = valid_contract()
        payload["guards"][0]["status"] = "READY"
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "invalid.json"
            path.write_text(json.dumps(payload), encoding="utf-8")
            result = self.run_cli("validate", str(path))
        self.assertEqual(result.returncode, 1)
        self.assertEqual(result.stdout, "")
        error = json.loads(result.stderr)
        self.assertFalse(error["valid"])
        self.assertEqual(error["error"]["code"], "validation_error")
        self.assertEqual(error["error"]["path"], "$.guards[0].status")

    def test_duplicate_json_keys_are_rejected_before_schema_validation(self):
        raw = '{"schema_version":1,"schema_version":1}'
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "duplicate.json"
            path.write_text(raw, encoding="utf-8")
            result = self.run_cli("validate", str(path))
        self.assertEqual(result.returncode, 1)
        error = json.loads(result.stderr)
        self.assertEqual(error["error"]["path"], "$")
        self.assertIn("duplicate object key", error["error"]["message"])

    def test_argument_error_exits_two_with_json_error(self):
        result = self.run_cli("validate")
        self.assertEqual(result.returncode, 2)
        self.assertEqual(result.stdout, "")
        error = json.loads(result.stderr)
        self.assertEqual(error["error"]["code"], "argument_error")

    def test_digest_command_outputs_only_candidate_identity_and_scope(self):
        secret = "PRIVATE-FILE-CONTENT-MUST-NOT-APPEAR"
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory) / "candidate"
            (root / "src").mkdir(parents=True)
            (root / "src/app.txt").write_text(secret, encoding="utf-8")
            result = self.run_cli(
                "digest",
                str(root),
                "--include",
                "src/**",
                "--exclude",
                ".git/**",
            )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stderr, "")
        output = json.loads(result.stdout)
        self.assertEqual(set(output), {"candidate_ref", "candidate_scope"})
        self.assertEqual(output["candidate_scope"]["root"], ".")
        self.assertRegex(output["candidate_ref"], r"^sha256:[0-9a-f]{64}$")
        self.assertNotIn(str(root), result.stdout)
        self.assertNotIn(secret, result.stdout)
        self.assertNotIn(secret, result.stderr)

    def test_digest_command_rejects_parent_traversal(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "a.txt").write_text("a", encoding="utf-8")
            result = self.run_cli(
                "digest", str(root), "--include", "../outside/**"
            )
        self.assertEqual(result.returncode, 1)
        self.assertEqual(result.stdout, "")
        error = json.loads(result.stderr)
        self.assertEqual(error["error"]["path"], "$.candidate_scope.included[0]")

    def test_digest_requires_an_include_glob(self):
        with tempfile.TemporaryDirectory() as directory:
            result = self.run_cli("digest", directory)
        self.assertEqual(result.returncode, 2)
        error = json.loads(result.stderr)
        self.assertEqual(error["error"]["code"], "argument_error")


if __name__ == "__main__":
    unittest.main()
