from concurrent.futures import ThreadPoolExecutor
from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Barrier
import unittest
from unittest.mock import patch
from uuid import uuid4

from tools import hac_card as card


class CardTests(unittest.TestCase):
    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.path = Path(directory.name) / "card.md"
        self.call("init")

    def call(self, cmd, project="DEMO", error=None, **options):
        args = [cmd, str(self.path), "--project", project]
        if cmd in ("add", "role"):
            options.setdefault("expect", self.version)
            options.setdefault("initiative", "Atlas")
            options.setdefault("source", "brief#1")
        for key, value in options.items():
            args.extend(["--" + key, value])
        out, err = StringIO(), StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            if error:
                with self.assertRaises(SystemExit) as exc:
                    card.main(args)
                self.assertEqual(exc.exception.code, 2)
                self.assertEqual(out.getvalue(), "")
                self.assertIn(error, err.getvalue())
                return err.getvalue()
            card.main(args)
        first, rest = out.getvalue().split("\n", 1)
        self.version = first.removeprefix("Version ")
        self.assertEqual(self.version, card.version(self.path.read_bytes()))
        return rest

    def test_example_preserves_reason_exception_and_corrected_evidence(self):
        root = Path(__file__).resolve().parents[1]
        example = root / "examples/project-card.example.md"
        if not example.exists():
            example = root / "docs/0.4/project-card.example.md"
        rows = card.parse("DEMO", example.read_bytes())
        self.assertEqual(rows["R1"]["initiative"], "@project")
        self.assertEqual(rows["R5"]["previous"], rows["R2"]["thread"])
        self.assertNotEqual(rows["R5"]["initiative"], rows["R3"]["initiative"])
        self.assertIn("Guests are exempt", rows["D1"]["text"])
        self.assertEqual(rows["C1"]["corrects"], "V1")
        self.assertIn("D1", rows["C1"]["remains"])
        self.assertEqual(rows["G1"]["kind"], "gap")

    def test_identity_readback_and_retry(self):
        marker = uuid4().hex
        text = f"Read {marker} | A & B <tag> [label](ref) &#124; Żółć"
        decision = dict(id="D1", text=text, kind="decision")
        self.assertIn("Verified", self.call("add", **decision))
        original = self.path.read_bytes()
        self.assertIn("Unchanged", self.call("add", **decision))
        self.call("add", id="D1", text="change", kind="decision", error="ID conflict")
        self.call("init", error="error:")
        self.assertEqual(self.path.read_bytes(), original)
        self.assertEqual(card.parse("DEMO", original)["D1"]["text"], text)
        self.assertEqual(self.call("read").count(marker), 1)
        for cmd in ("read", "add"):
            options = decision if cmd == "add" else {}
            self.assertNotIn(marker, self.call(cmd, project="OTHER", error="Wrong project", **options))
        with patch.object(Path, "read_bytes", side_effect=PermissionError("Access denied")):
            self.assertNotIn(marker, self.call("read", error="Access denied"))
        self.path.unlink()
        self.call("read", error="error:")
        self.assertFalse(self.path.exists())

    def test_stale_update_reconciled_without_losing_either_result(self):
        base = self.version
        self.call("add", id="A", kind="report", text="Problem reported.")
        second = dict(id="B", kind="gap", text="Source missing.")
        self.call("add", error="Version conflict", expect=base, **second)
        self.assertIn("Problem reported.", self.call("read"))
        self.call("add", **second)
        self.assertEqual(list(card.parse("DEMO", self.path.read_bytes())), ["A", "B"])

    def test_readback_failure_is_unconfirmed_until_reopened(self):
        before = self.path.read_bytes()
        change = dict(id="P1", kind="proposal", text="Review export.")
        with patch.object(Path, "read_bytes", side_effect=[before, PermissionError()]):
            self.call("add", error="Write unconfirmed", **change)
        self.assertIn("Review export.", self.call("read"))
        self.assertIn("Unchanged", self.call("add", **change))
        self.assertEqual(self.call("read").count("Review export."), 1)

    def test_parallel_writers_and_abandoned_lock(self):
        start = Barrier(2, timeout=5)

        def append(key):
            entry = dict(zip(card.RECORD, (key, "Atlas", "gap", "unknown", "unknown", key, key, "-", "-")))
            start.wait()
            try:
                card.update(self.path, "DEMO", entry, self.version)
                return key
            except ValueError as exc:
                self.assertRegex(str(exc), "locked|Version conflict")
                return None

        with ThreadPoolExecutor(max_workers=2) as pool:
            saved = list(filter(None, pool.map(append, ["A", "B"])))
        self.assertEqual(len(saved), 1)
        self.assertEqual(list(card.parse("DEMO", self.path.read_bytes())), saved)
        lock = self.path.with_suffix(".md.lock")
        lock.touch()
        self.call("add", id="C", kind="gap", text="Another gap.", error="locked")
        self.assertTrue(lock.exists())

    def test_transfer_requires_confirmed_predecessor_in_right_scope(self):
        main = dict(role="main", basis="owner")
        self.call("role", id="R1", thread="t1", **main)
        self.call("role", id="R2", thread="t2", initiative="Beacon", **main)
        self.call("role", id="R3", role="archivist", thread="t1", basis="owner", initiative="@project")
        before = self.path.read_bytes()
        self.call("role", id="R4", role="archivist", thread="t3", basis="owner", error="@project")
        self.call("role", id="R4", thread="t3", initiative="@project", error="@project", **main)
        self.call("role", id="R4", thread="t3", role="main", basis="inferred", error="inference")
        self.call("role", id="R4", thread="t3", error="handover", **main)
        self.call("role", id="R4", thread="t3", previous="t2", error="handover", **main)
        self.assertEqual(before, self.path.read_bytes())
        self.call("role", id="R4", thread="t3", previous="t1", **main)
        self.call("role", id="R5", thread="t4", previous="t1", error="handover", **main)
        self.assertEqual(card.parse("DEMO", self.path.read_bytes())["R4"]["previous"], "t1")

    def test_correction_keeps_unaffected_decision_and_original_evidence(self):
        self.call("add", id="D", kind="decision", text="Export filters.")
        self.call("add", id="V", kind="verification", text="Build 2 passed.", date="2026-03-01")
        correction = dict(id="C", kind="correction", text="Wrong build.", corrects="V")
        self.call("add", error="--remains", **correction)
        self.call("add", initiative="Beacon", remains="D", error="--corrects", **correction)
        self.call("add", remains="D", **correction)
        rows = card.parse("DEMO", self.path.read_bytes())
        self.assertEqual(rows["C"]["corrects"], "V")
        self.assertEqual(rows["D"]["text"], "Export filters.")
        self.assertEqual(rows["V"]["date"], "2026-03-01")
        self.assertEqual(rows["V"]["checked"], "unknown")

    def test_no_loss_on_failed_or_unrecognized_write(self):
        before = self.path.read_bytes()
        change = dict(id="D", kind="proposal", text="Try export.")
        self.call("add", checked="yesterday", error="YYYY", **change)
        self.call("add", id="G", kind="gap", text="bad\nrow", error="single-line")
        with patch.object(card.os, "replace", side_effect=OSError("interrupted")):
            self.call("add", error="interrupted", **change)
        self.assertEqual(self.path.read_bytes(), before)
        self.assertEqual(list(self.path.parent.iterdir()), [self.path])
        edited = before + b"Handwritten note\n"
        self.path.write_bytes(edited)
        self.call("add", expect=card.version(edited), error="table format", **change)
        self.assertEqual(self.path.read_bytes(), edited)


if __name__ == "__main__":
    unittest.main()
