"""Use a disposable copy of the CLI with synthetic policy and guide files."""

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
