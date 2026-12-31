"""Use a disposable copy of the CLI with synthetic policy and guide files."""

import hashlib
from pathlib import Path
import runpy
import shutil
import subprocess
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch


SCRIPT = Path(__file__).resolve().parents[1] / "tools" / "setup_project.py"


class ProjectSetupTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        root = Path(temp.name)
        self.project = root / "sample project"
        self.project.mkdir()
        self.script = root / "tools" / SCRIPT.name
        self.script.parent.mkdir()
        shutil.copyfile(SCRIPT, self.script)
        self.source = root / "chatgpt"
        self.source.mkdir()
        (self.source / "core.en.txt").write_bytes(b"Test policy.\r\nSecond line.\r\n")
        (self.source / "guide.md").write_bytes(b"# Test guide\n")
        self.module = runpy.run_path(str(self.script))
        self.instructions = self.project / "AGENTS.md"
        self.guide = self.project / ".human-agent/guide.md"

    def invoke(self, action, target="codex", dry_run=False):
        return self.module["setup"](action, self.project, target, dry_run)

    def test_cli_requires_explicit_target_and_existing_project(self):
        def cli(*args):
            return subprocess.run([sys.executable, "-B", str(self.script), *args],
                                  capture_output=True, text=True, cwd=self.project)

        self.assertEqual(cli("install", str(self.project)).returncode, 2)
        self.assertEqual(cli("install", "missing", "--target", "codex").returncode, 1)
        result = cli("install", str(self.project), "--target", "codex", "--dry-run")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("would install", result.stdout)
        self.assertEqual(list(self.project.iterdir()), [])
        self.assertEqual(cli("upgrade", str(self.project), "--target", "codex").returncode, 2)
        self.assertEqual(cli("rollback", str(self.project)).returncode, 2)
        self.assertEqual(cli("upgrade", str(self.project), "--from-release", "old").returncode, 2)
        self.assertEqual(cli("rollback", str(self.project), "--from-release", "old",
                             "--target", "codex").returncode, 2)
        result = cli("upgrade", str(self.project), "--dry-run")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("not installed", result.stdout)
        self.assertEqual(list(self.project.iterdir()), [])

    def test_targets_share_guide_and_remove_independently(self):
        paths = {"codex": "AGENTS.md", "claude": "CLAUDE.md",
                 "copilot": ".github/copilot-instructions.md"}
        for target, name in paths.items():
            path = self.project / name
            self.assertEqual(self.invoke("status", target), "not installed")
            self.invoke("install", target)
            self.invoke("install", target)
            self.assertEqual(self.invoke("status", target), "already installed")
            self.assertEqual(path.read_bytes().count(b"Test policy."), 1)
            self.assertIn(b".human-agent/guide.md", path.read_bytes())
        for target, name in paths.items():
            path = self.project / name
            before = path.read_bytes()
            self.invoke("remove", target, dry_run=True)
            self.assertEqual(path.read_bytes(), before)
            self.invoke("remove", target)
            self.assertFalse(path.exists())
            self.assertEqual(self.invoke("remove", target), "not installed")
            self.assertEqual(self.guide.read_bytes(), b"# Test guide\n")

    def test_preserve_existing_bytes_and_later_edits_outside_block(self):
        for before in (b"", b"No newline", b"\xef\xbb\xbf# Old\r\n", b"\xff\n"):
            with self.subTest(before=before):
                self.instructions.write_bytes(before)
                self.invoke("install")
                self.invoke("remove")
                self.assertEqual(self.instructions.read_bytes(), before)
                self.invoke("install")
                with self.instructions.open("ab") as file:
                    file.write(b"Later instructions.\n")
                self.invoke("remove")
                self.assertEqual(self.instructions.read_bytes(), before + b"Later instructions.\n")

    def test_modified_partial_and_duplicate_blocks_are_never_rewritten(self):
        self.invoke("install")
        data = self.instructions.read_bytes()
        for changed in (data.replace(b"Test policy.", b"My edits."), data[:-8],
                        data * 2, data.replace(b" new ", b" keep ")):
            self.instructions.write_bytes(changed)
            for action in ("install", "status", "remove"):
                with self.assertRaises(ValueError):
                    self.invoke(action)
                self.assertEqual(self.instructions.read_bytes(), changed)

    def test_unrelated_or_edited_guide_is_never_replaced_or_deleted(self):
        self.guide.parent.mkdir()
        self.guide.write_bytes(b"Local guide")
        with self.assertRaises(ValueError):
            self.invoke("install")
        self.assertFalse(self.instructions.exists())
        self.assertEqual(self.guide.read_bytes(), b"Local guide")
        self.guide.unlink()
        self.invoke("install")
        self.guide.unlink()
        with self.assertRaises(ValueError):
            self.invoke("status")
        self.invoke("install")
        self.assertEqual(self.guide.read_bytes(), b"# Test guide\n")
        self.guide.write_bytes(b"Local edits")
        with self.assertRaises(ValueError):
            self.invoke("status")
        self.invoke("remove")
        self.assertEqual(self.guide.read_bytes(), b"Local edits")

    def test_removal_does_not_depend_on_current_release(self):
        self.invoke("install")
        (self.source / "core.en.txt").write_bytes(b"New release")
        with self.assertRaises(ValueError):
            self.invoke("install")
        self.invoke("remove")
        self.assertFalse(self.instructions.exists())

    def previous_release(self):
        # Match the synthetic v0.2 fixture by the same normalized digests used by the CLI.
        old_policy, old_guide = self.module["release_files"]()
        return patch.dict(self.module["upgrade"].__globals__, {
            "LEGACY_POLICY_SHA256": hashlib.sha256(old_policy).hexdigest(),
            "LEGACY_GUIDE_SHA256": hashlib.sha256(old_guide.replace(b"\r\n", b"\n")).hexdigest(),
        })

    def new_release(self):
        (self.source / "core.en.txt").write_bytes(b"New policy.\nNew second line.\n")
        (self.source / "guide.md").write_bytes(b"# New guide\n")

    def upgrade(self, dry_run=False):
        return self.module["upgrade"](self.project, dry_run)

    def test_round_trip_v03_with_user_edits_and_unrelated_private_files(self):
        self.check_round_trip("V03", "0.3.0")

    def test_round_trip_v04_with_user_edits_and_unrelated_private_files(self):
        self.check_round_trip("V04", "0.4.0")

    def check_round_trip(self, prefix, version):
        previous = self.project.parent / "old release"
        shutil.copytree(self.source, previous / "chatgpt")
        old_policy, old_guide = self.module["release_files"]()
        change = self.module["upgrade"]
        paths = {target: self.project / name for target, name in self.module["TARGETS"].items()}
        note = self.project / "preferences.sqlite3"
        note.write_bytes(b"untouched test data")
        self.instructions.write_bytes(b"Local rules\r\n")
        for target in paths:
            self.invoke("install", target)
        with paths["claude"].open("ab") as file:
            file.write(b"Outside the block.\n")

        def contents():
            return {p: p.read_bytes() for p in [*paths.values(), self.guide, note]}

        before = contents()
        self.new_release()
        with patch.dict(change.__globals__, {
            f"{prefix}_POLICY_SHA256": hashlib.sha256(old_policy).hexdigest(),
            f"{prefix}_GUIDE_SHA256": hashlib.sha256(old_guide).hexdigest(),
        }):
            self.assertIn("upgraded 3", self.upgrade())
            upgraded = contents()
            self.assertIn(f"would restore {version}", change(self.project, True, previous))
            self.assertEqual(contents(), upgraded)
            for path in (previous / "chatgpt/core.en.txt", previous / "chatgpt/guide.md",
                         self.instructions, self.guide):
                with self.subTest(path=path):
                    saved = path.read_bytes()
                    path.write_bytes(saved.replace(b"New policy.", b"Local policy.")
                                     if path == self.instructions else b"Unexpected version")
                    unchanged = contents()
                    with self.assertRaises(ValueError):
                        change(self.project, False, previous)
                    self.assertEqual(contents(), unchanged)
                    path.write_bytes(saved)
            self.assertIn(f"restored {version}", change(self.project, False, previous))
            self.assertEqual(contents(), before)
            self.assertEqual(change(self.project, False, previous), "already current")
            self.assertIn("upgraded 3", self.upgrade())
            self.assertEqual(contents(), upgraded)

    def test_rollback_rejects_mixed_known_versions_before_writing(self):
        previous = self.project.parent / "mixed release"
        shutil.copytree(self.source, previous / "chatgpt")
        policy, guide = self.module["release_files"]()
        self.new_release()
        self.invoke("install")
        before = self.instructions.read_bytes(), self.guide.read_bytes()
        change = self.module["upgrade"]
        with patch.dict(change.__globals__, {
            "V03_POLICY_SHA256": hashlib.sha256(policy).hexdigest(),
            "V04_GUIDE_SHA256": hashlib.sha256(guide).hexdigest(),
        }):
            with self.assertRaisesRegex(ValueError, "matching"):
                change(self.project, False, previous)
        self.assertEqual((self.instructions.read_bytes(), self.guide.read_bytes()), before)

    def test_project_wide_upgrade_preserves_client_edits_and_retries(self):
        paths = {target: self.project / name for target, name in self.module["TARGETS"].items()}
        prefixes = {"codex": b"# Old\r\n", "claude": b"Prefix without newline", "copilot": b""}
        suffix = b"Later local instructions\n"
        with self.previous_release():
            for target, path in paths.items():
                if target != "copilot":
                    path.write_bytes(prefixes[target])
                self.invoke("install", target)
                with path.open("ab") as file:
                    file.write(suffix)
            before = {path: path.read_bytes() for path in [*paths.values(), self.guide]}
            # Also accept an unchanged guide whose newlines have been converted to CRLF.
            self.guide.write_bytes(before[self.guide].replace(b"\n", b"\r\n"))
            before[self.guide] = self.guide.read_bytes()
            self.new_release()
            self.assertIn("would upgrade 3 target(s)", self.upgrade(True))
            self.assertEqual(before, {path: path.read_bytes() for path in before})
            self.assertIn("upgraded 3 target(s)", self.upgrade())
            self.assertEqual(self.upgrade(), "already current")
            for target, path in paths.items():
                self.assertEqual(self.invoke("status", target), "already installed")
                self.assertTrue(path.read_bytes().startswith(prefixes[target]))
                self.assertTrue(path.read_bytes().endswith(suffix))
                self.assertEqual(path.read_bytes().count(b"New policy."), 1)
                self.invoke("remove", target)
                self.assertEqual(path.read_bytes(), prefixes[target] + suffix)
            self.assertEqual(self.guide.read_bytes(), b"# New guide\n")

    def test_upgrade_validates_every_block_and_guide_before_any_change(self):
        last = self.project / self.module["TARGETS"]["copilot"]
        with self.previous_release():
            self.invoke("install", "codex")
            self.invoke("install", "copilot")
            before = {self.instructions: self.instructions.read_bytes(),
                      last: last.read_bytes(), self.guide: self.guide.read_bytes()}
            self.new_release()
            # A different valid digest is still not an approved previous release.
            foreign = self.module["block"]("copilot", True, b"Other release", b"\n")
            for path, content in ((last, before[last].replace(b"Test policy.", b"My edits.")),
                                  (last, foreign), (self.guide, b"Local edits")):
                path.write_bytes(content)
                expected = {**before, path: content}
                with self.assertRaises(ValueError):
                    self.upgrade()
                self.assertEqual(expected, {p: p.read_bytes() for p in before})
                path.write_bytes(before[path])

    def test_upgrade_recovers_when_previous_run_stopped_between_targets(self):
        second = self.project / self.module["TARGETS"]["claude"]
        with self.previous_release():
            self.invoke("install")
            self.invoke("install", "claude")
            self.new_release()
            policy, guide = self.module["release_files"]()
            current = self.module["block"]("codex", True, policy, b"\n")
            self.instructions.write_bytes(current)
            self.assertIn("upgraded 1 target(s)", self.upgrade())
            self.assertEqual(self.instructions.read_bytes(), current)
            self.assertIn(b"New policy.", second.read_bytes())
            self.assertEqual(self.guide.read_bytes(), guide)

    def test_upgrade_rolls_back_completed_writes_if_later_save_fails(self):
        second = self.project / self.module["TARGETS"]["claude"]
        with self.previous_release():
            self.invoke("install")
            self.invoke("install", "claude")
            before = {p: p.read_bytes() for p in (self.instructions, second, self.guide)}
            self.new_release()
            actual_save = self.module["save"]

            def failing_save(path, original, after):
                if path == second:
                    raise OSError("simulated write failure")
                actual_save(path, original, after)

            with patch.dict(self.module["upgrade"].__globals__, {"save": failing_save}):
                with self.assertRaises(OSError):
                    self.upgrade()
            self.assertEqual(before, {p: p.read_bytes() for p in before})
            self.assertIn("upgraded 2 target(s)", self.upgrade())

    def test_upgrade_can_replace_orphaned_guide_but_refuses_missing_guide(self):
        with self.previous_release():
            self.invoke("install")
            former_guide = self.guide.read_bytes()
            self.guide.unlink()
            old_policy = self.instructions.read_bytes()
            self.new_release()
            with self.assertRaises(ValueError):
                self.upgrade()
            self.assertEqual(self.instructions.read_bytes(), old_policy)
            self.assertFalse(self.guide.exists())
            self.guide.write_bytes(former_guide)
            self.invoke("remove")
            self.assertIn("upgraded 0 target(s)", self.upgrade())
            self.assertEqual(self.guide.read_bytes(), b"# New guide\n")
            self.invoke("install")
            self.assertEqual(self.invoke("status"), "already installed")

    def test_refuse_hard_links(self):
        # Some Windows environments prohibit creating a real hard link.
        info = SimpleNamespace(st_mode=self.script.stat().st_mode, st_nlink=2)
        with patch.object(Path, "lstat", return_value=info):
            with self.assertRaises(ValueError):
                self.module["checked"](self.instructions)

    def test_refuse_binary_instructions(self):
        before = b"A\0B\0"
        self.instructions.write_bytes(before)
        with self.assertRaises(ValueError):
            self.invoke("install")
        self.assertEqual(self.instructions.read_bytes(), before)
        self.assertFalse(self.guide.exists())

    def test_refuse_symlinked_files_and_directories(self):
        other = self.project.parent / "other"
        other.mkdir()
        try:
            self.instructions.symlink_to(other / "missing.md")
        except (OSError, NotImplementedError) as error:
            self.skipTest(f"Creating symlinks unavailable: {error}")
        with self.assertRaises(ValueError):
            self.invoke("install")
        self.instructions.unlink()
        for name, target in ((".github", "copilot"), (".human-agent", "codex")):
            (self.project / name).symlink_to(other, target_is_directory=True)
            with self.assertRaises(ValueError):
                self.invoke("install", target)
        self.assertEqual(list(other.iterdir()), [])


if __name__ == "__main__":
    unittest.main()
