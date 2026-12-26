"""Hermetic tests for the local Education contract gate."""

from __future__ import annotations

import contextlib
import importlib.util
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock


SCRIPTS = Path(__file__).resolve().parents[1]
ROOT = SCRIPTS.parents[1]


def load_gate():
    spec = importlib.util.spec_from_file_location(
        "check_education_under_test", SCRIPTS / "check_education.py"
    )
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


class EducationContractTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory(prefix="category-education-test-")
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        (self.root / "specs" / "education").mkdir(parents=True)
        shutil.copyfile(
            ROOT / "specs" / "education" / "schema.json",
            self.root / "specs" / "education" / "schema.json",
        )
        shutil.copyfile(
            ROOT / "specs" / "education" / "category-theory.json",
            self.root / "specs" / "education" / "category-theory.json",
        )
        shutil.copyfile(
            ROOT / "education-contract.json",
            self.root / "education-contract.json",
        )
        # Keep the real fixture index and its readers isolated from caller Git state.
        environment = {
            key: value for key, value in os.environ.items() if not key.startswith("GIT_")
        }
        environment.update({
            "GIT_CONFIG_NOSYSTEM": "1",
            "GIT_CONFIG_GLOBAL": os.devnull,
        })
        patch = mock.patch.dict(os.environ, environment, clear=True)
        patch.start()
        self.addCleanup(patch.stop)
        self.git("init", "--quiet", "--template=")
        self.git(
            "add", "--", "education-contract.json", "specs/education/schema.json",
            "specs/education/category-theory.json",
        )
        self.gate = load_gate()

    def git(self, *args, root=None):
        subprocess.run(
            ["git", "-C", str(self.root if root is None else root), *args],
            check=True, capture_output=True,
        )

    def pointer(self):
        return json.loads((self.root / "education-contract.json").read_text(encoding="utf-8"))

    def write_pointer(self, value):
        (self.root / "education-contract.json").write_text(
            json.dumps(value), encoding="utf-8"
        )

    def write_bundle(self, value):
        (self.root / "specs" / "education" / "category-theory.json").write_text(
            json.dumps(value), encoding="utf-8"
        )

    def bundle(self):
        return json.loads(
            (self.root / "specs" / "education" / "category-theory.json").read_text(
                encoding="utf-8"
            )
        )

    def test_checked_in_bundle_passes(self):
        self.assertEqual(self.gate.check_repository(self.root), [])

    def test_present_untracked_pointer_is_rejected(self):
        path = "education-contract.json"
        self.git("rm", "--cached", "--", path)
        self.assertEqual(self.gate.check_repository(self.root), [f"{path}: untracked pointer"])

    def test_present_untracked_schema_is_rejected(self):
        path = "specs/education/schema.json"
        self.git("rm", "--cached", "--", path)
        self.assertEqual(self.gate.check_repository(self.root), [f"{path}: untracked schema"])

    def test_fixed_inputs_require_tracked_relative_symlink_targets(self):
        pointer = Path("education-contract.json")
        schema = Path("specs/education/schema.json")
        targets = []
        for path in (pointer, schema):
            target = path.with_name(f"{path.stem}-target.json")
            (self.root / path).rename(self.root / target)
            (self.root / path).symlink_to(target.name)
            targets.append(str(target))
        self.git("add", "--", str(pointer), str(schema))
        self.assertEqual(
            self.gate.check_repository(self.root),
            [f"{pointer}: untracked pointer", f"{schema}: untracked schema"],
        )
        self.git("add", "--", *targets)
        self.assertEqual(self.gate.check_repository(self.root), [])

    def test_fixed_inputs_reject_symlinks_to_files_with_trailing_dot_component(self):
        pointer = Path("education-contract.json")
        schema = Path("specs/education/schema.json")
        tracked = []
        for path in (pointer, schema):
            target = path.with_name(f"{path.stem}-target.json")
            (self.root / path).rename(self.root / target)
            (self.root / path).symlink_to(f"{target.name}/.")
            tracked.extend((str(path), str(target)))
        self.git("add", "--", *tracked)
        self.assertEqual(
            self.gate.check_repository(self.root),
            [f"{pointer}: missing pointer", f"{schema}: missing schema"],
        )

    def test_stale_pointer_digest_is_rejected(self):
        pointer = json.loads(
            (self.root / "education-contract.json").read_text(encoding="utf-8")
        )
        pointer["schema_sha256"] = "0" * 64
        self.write_pointer(pointer)
        errors = self.gate.check_repository(self.root)
        self.assertTrue(any("schema_sha256" in error for error in errors), errors)

    def test_schema_violation_in_bundle_is_rejected(self):
        bundle = self.bundle()
        bundle["units"][0]["unexpected"] = True
        self.write_bundle(bundle)
        errors = self.gate.check_repository(self.root)
        self.assertTrue(any("EC009" in error for error in errors), errors)

    def test_identifier_with_trailing_newline_is_rejected(self):
        bundle = self.bundle()
        bundle["units"][0]["unit_id"] += "\n"
        self.write_bundle(bundle)
        errors = self.gate.check_repository(self.root)
        self.assertTrue(any("EC004 $.units[0].unit_id:" in error for error in errors), errors)

    def test_dangling_prerequisite_is_rejected(self):
        bundle = self.bundle()
        bundle["units"][1]["prerequisites"] = ["category-theory-introduction"]
        self.write_bundle(bundle)
        errors = self.gate.check_repository(self.root)
        self.assertTrue(any("EC108" in error for error in errors), errors)

    def test_hard_prerequisite_cycle_is_rejected(self):
        bundle = self.bundle()
        first = bundle["units"][0]["unit_id"]
        second = bundle["units"][1]["unit_id"]
        bundle["units"][0]["prerequisites"] = [second]
        bundle["units"][1]["prerequisites"] = [first]
        bundle["prerequisite_edges"] = [
            {
                "from_unit": second,
                "to_unit": first,
                "kind": "hard",
                "rationale": "cycle regression fixture",
            },
            {
                "from_unit": first,
                "to_unit": second,
                "kind": "hard",
                "rationale": "cycle regression fixture",
            },
        ]
        self.write_bundle(bundle)
        errors = self.gate.check_repository(self.root)
        self.assertTrue(any("EC107" in error for error in errors), errors)

    def test_hard_prerequisite_cycle_reports_only_cycle_members(self):
        bundle = self.bundle()
        first = bundle["units"][0]["unit_id"]
        second = bundle["units"][1]["unit_id"]
        downstream = bundle["units"][2]["unit_id"]
        bundle["units"][0]["prerequisites"] = [second]
        bundle["units"][1]["prerequisites"] = [first]
        bundle["units"][2]["prerequisites"] = [second]
        bundle["prerequisite_edges"] = [
            {
                "from_unit": second,
                "to_unit": first,
                "kind": "hard",
                "rationale": "cycle regression fixture",
            },
            {
                "from_unit": first,
                "to_unit": second,
                "kind": "hard",
                "rationale": "cycle regression fixture",
            },
            {
                "from_unit": second,
                "to_unit": downstream,
                "kind": "hard",
                "rationale": "downstream regression fixture",
            },
        ]
        self.write_bundle(bundle)
        errors = self.gate.check_repository(self.root)
        cycle_errors = [error for error in errors if "EC107" in error]
        self.assertEqual(len(cycle_errors), 2, cycle_errors)
        self.assertTrue(any(first in error for error in cycle_errors), cycle_errors)
        self.assertTrue(any(second in error for error in cycle_errors), cycle_errors)
        self.assertFalse(any(downstream in error for error in cycle_errors), cycle_errors)

    def test_present_untracked_bundle_is_rejected(self):
        pointer = self.pointer()
        tracked = self.root / pointer["bundles"][0]
        untracked = "specs/education/untracked.json"
        shutil.copyfile(tracked, self.root / untracked)
        alias = "specs/education/untracked-alias.json"
        (self.root / alias).symlink_to(tracked.name)
        pointer["bundles"].extend([untracked, alias])
        self.write_pointer(pointer)
        self.assertEqual(
            self.gate.check_repository(self.root),
            [f"{untracked}: untracked bundle", f"{alias}: bundle depends on an untracked symlink"],
        )

    def test_bundle_path_with_dot_dot_resolves_to_tracked_file(self):
        pointer = self.pointer()
        target = Path(pointer["bundles"][0])
        pointer["bundles"] = [str(target.parent / ".." / target.parent.name / target.name)]
        self.write_pointer(pointer)
        self.assertEqual(self.gate.check_repository(self.root), [])

    def test_bundle_detours_require_tracked_directories(self):
        pointer = self.pointer()
        local = Path("local-only")
        (self.root / local).mkdir()
        detour = local / ".." / pointer["bundles"][0]
        alias = "bundle-alias.json"
        (self.root / alias).symlink_to(detour)
        self.git("add", "--", alias)
        pointer["bundles"] = [str(detour), alias]
        self.write_pointer(pointer)
        self.assertEqual(
            self.gate.check_repository(self.root),
            [f"{path}: bundle depends on an untracked directory" for path in pointer["bundles"]],
        )

        tracked_child = local / "tracked.txt"
        (self.root / tracked_child).write_text("Tracked directory entry\n", encoding="utf-8")
        self.git("add", "--", str(tracked_child))
        self.assertEqual(self.gate.check_repository(self.root), [])

    def test_tracked_bundle_symlink_with_absolute_target_is_rejected(self):
        pointer = self.pointer()
        alias = "bundle-alias.json"
        (self.root / alias).symlink_to(self.root / pointer["bundles"][0])
        self.git("add", "--", alias)
        pointer["bundles"] = [alias]
        self.write_pointer(pointer)
        self.assertEqual(
            self.gate.check_repository(self.root),
            [f"{alias}: bundle depends on an absolute symlink target"],
        )

    def test_bundle_paths_through_directory_symlink_require_tracked_hop(self):
        pointer = self.pointer()
        target = Path(pointer["bundles"][0])
        alias = target.parent.with_name("education-alias")
        (self.root / alias).symlink_to(target.parent.name, target_is_directory=True)
        pointer["bundles"] = [
            str(alias / target.name),
            str(alias / ".." / target.parent.name / target.name),
        ]
        self.write_pointer(pointer)
        self.assertEqual(
            self.gate.check_repository(self.root),
            [f"{path}: bundle depends on an untracked symlink" for path in pointer["bundles"]],
        )
        self.git("add", "--", str(alias))
        self.assertEqual(self.gate.check_repository(self.root), [])

    def test_every_bundle_symlink_hop_must_be_tracked(self):
        pointer = self.pointer()
        target = Path(pointer["bundles"][0])
        alias = "specs/education/alias.json"
        hop = "specs/education/hop.json"
        (self.root / alias).symlink_to(Path(hop).name)
        (self.root / hop).symlink_to(target.name)
        self.git("add", "--", alias)
        pointer["bundles"] = [alias]
        self.write_pointer(pointer)
        self.assertEqual(
            self.gate.check_repository(self.root),
            [f"{alias}: bundle depends on an untracked symlink"],
        )
        self.git("add", "--", hop)
        self.assertEqual(self.gate.check_repository(self.root), [])

    def test_unresolvable_bundle_paths_do_not_hide_later_errors(self):
        pointer = self.pointer()
        malformed = "bad\0bundle.json"
        loop = "loop.json"
        (self.root / loop).symlink_to(loop)
        pointer["bundles"] = [malformed, loop, "missing.json"]
        self.write_pointer(pointer)

        malformed_error, loop_error, missing_error = self.gate.check_repository(self.root)
        self.assertTrue(
            malformed_error.startswith(f"{malformed!r}: cannot resolve bundle path:"),
            malformed_error,
        )
        self.assertTrue(loop_error.startswith(f"{loop!r}: cannot resolve bundle path:"), loop_error)
        self.assertEqual(missing_error, "missing.json: missing bundle")

    def test_foreign_git_environment_cannot_admit_untracked_bundle(self):
        pointer = self.pointer()
        path = "specs/education/foreign.json"
        source = self.root / pointer["bundles"][0]
        foreign = self.root / "foreign"
        (foreign / path).parent.mkdir(parents=True)
        shutil.copyfile(source, foreign / path)
        shutil.copyfile(source, self.root / path)
        pointer["bundles"] = [path]
        self.write_pointer(pointer)
        contract = ("education-contract.json", "specs/education/schema.json")
        for relative in contract:
            shutil.copyfile(self.root / relative, foreign / relative)
        self.git("init", "--quiet", "--template=", root=foreign)
        self.git("add", "--", *contract, path, root=foreign)

        result = subprocess.run(
            [sys.executable, "-B", "-c",
             "import runpy, sys; from pathlib import Path; "
             "check = runpy.run_path(sys.argv[1])['check_repository']; "
             "sys.stderr.write('\\n'.join(check(Path(sys.argv[2]))))",
             str(SCRIPTS / "check_education.py"), str(self.root)],
            check=True, capture_output=True, text=True,
            env={
                **os.environ,
                "GIT_DIR": str(foreign / ".git"),
                "GIT_WORK_TREE": str(foreign),
                "GIT_COMMON_DIR": str(foreign / ".git"),
                "GIT_INDEX_FILE": str(foreign / ".git" / "index"),
            },
        )
        self.assertEqual(result.stderr, f"{path}: untracked bundle")

    def test_gitlink_does_not_track_bundle_contents(self):
        pointer = self.pointer()
        gitlink = "specs/education/submodule.json"
        self.git("update-index", "--add", "--cacheinfo", f"160000,{'1' * 40},{gitlink}")
        shutil.copyfile(self.root / pointer["bundles"][0], self.root / gitlink)
        pointer["bundles"] = [gitlink]
        self.write_pointer(pointer)
        self.assertEqual(self.gate.check_repository(self.root), [f"{gitlink}: untracked bundle"])

    def test_gitlink_parent_allows_detour_but_not_submodule_bundle(self):
        pointer = self.pointer()
        target = pointer["bundles"][0]
        gitlink = Path("vendor") / "module"
        self.git("update-index", "--add", "--cacheinfo", f"160000,{'1' * 40},{gitlink}")
        (self.root / gitlink).mkdir(parents=True)
        nested_bundle = gitlink / "bundle.json"
        shutil.copyfile(self.root / target, self.root / nested_bundle)
        detour = gitlink.parent / ".." / target
        pointer["bundles"] = [str(detour), str(nested_bundle)]
        self.write_pointer(pointer)
        self.assertEqual(
            self.gate.check_repository(self.root),
            [f"{nested_bundle}: untracked bundle"],
        )

    def test_absolute_bundle_path_is_rejected_even_if_tracked(self):
        pointer = self.pointer()
        absolute = self.root / pointer["bundles"][0]
        pointer["bundles"] = [str(absolute)]
        self.write_pointer(pointer)
        self.assertEqual(
            self.gate.check_repository(self.root),
            [f"{absolute}: bundle path must be relative to the repository"],
        )

    def test_bundle_path_outside_repository_is_rejected(self):
        pointer = self.pointer()
        pointer["bundles"] = ["../outside.json"]
        self.write_pointer(pointer)
        errors = self.gate.check_repository(self.root)
        self.assertTrue(any("escapes" in error for error in errors), errors)

    def test_main_reports_success_without_errors(self):
        stdout, stderr = io.StringIO(), io.StringIO()
        with mock.patch.object(self.gate, "ROOT", self.root), \
                contextlib.redirect_stdout(stdout), \
                contextlib.redirect_stderr(stderr):
            code = self.gate.main([])
        self.assertEqual(code, 0, stderr.getvalue())
        self.assertIn("education contract: OK", stdout.getvalue())


if __name__ == "__main__":
    unittest.main()
