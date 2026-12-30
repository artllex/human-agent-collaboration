"""Exercise the public ledger with synthetic entries in temporary databases."""

from contextlib import closing, redirect_stderr
import importlib.util
from io import StringIO
from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory
import unittest


SCRIPT = Path(__file__).resolve().parents[1] / "tools" / "memory.py"
spec = importlib.util.spec_from_file_location("memory", SCRIPT)
memory = importlib.util.module_from_spec(spec)
spec.loader.exec_module(memory)


class MemoryTests(unittest.TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.db = Path(folder.name) / "test #1" / "données.sqlite3"

    def cli(self, *args):
        return memory.run(memory.arguments(["--db", str(self.db), *args]))

    def test_default_location_and_empty_reads(self):
        options = memory.arguments(["show", "demo"])
        self.assertEqual(options.db, Path.home() / ".human-agent" / "memory.sqlite3")
        self.assertEqual(self.cli("show", "demo"), "No entries.")
        self.assertEqual(self.cli("history", "demo", "style"), "No entries.")
        self.assertFalse(self.db.parent.exists())

    def test_project_override_precedes_search_and_withdrawal_restores_global(self):
        self.cli("add", "global", "style", "preference", "brief", "--source", "m1", "--confirmed")
        self.cli("add", "A", "style", "decision", "detailed", "--source", "m2", "--confirmed")
        self.assertIn("detailed", self.cli("show", "a", "--key", "STYLE"))
        self.assertNotIn("brief", self.cli("show", "A"))
        self.assertEqual(self.cli("show", "A", "--match", "brief"), "No entries.")
        self.assertIn("brief", self.cli("show", "B"))
        self.assertNotIn("detailed", self.cli("show", "B"))
        self.assertIn("brief", self.cli("show", "global"))
        self.cli("withdraw", "2", "trial ended", "--source", "m3", "--confirmed")
        self.assertIn("brief", self.cli("show", "A"))
        self.assertIn("withdraws #2", self.cli("history", "A", "style"))
        self.assertNotIn("trial ended", self.cli("history", "B", "style"))

    def test_no_implicit_promotion_or_duplicate_source(self):
        entry = ("add", "demo", "length", "hypothesis", "maybe six", "--source", "note#1")
        self.cli(*entry)
        self.assertIn("No changes", self.cli(*entry))
        self.assertEqual(self.cli("show", "demo", "--evidence").count("note#1"), 1)
        self.assertEqual(self.cli("show", "demo"), "No entries.")
        with self.assertRaises(ValueError):
            self.cli("add", "demo", "length", "decision", "six", "--source", "note#1", "--confirmed")
        self.cli("replace", "1", "maybe five", "--source", "note#2", "--confirmed")
        self.assertIn("hypothesis", self.cli("show", "demo", "--evidence"))
        self.assertEqual(self.cli("show", "demo"), "No entries.")
        self.cli("add", "demo", "length", "decision", "four", "--source", "note#3", "--confirmed")
        self.assertIn("four", self.cli("show", "demo"))
        self.assertNotIn("maybe", self.cli("show", "demo"))

    def test_explicit_confirmation_required_for_each_rule_change(self):
        for kind in ("decision", "preference"):
            with self.subTest(kind=kind), self.assertRaises(ValueError):
                self.cli("add", "A", "mode", kind, "offline", "--source", "m1")
        self.assertFalse(self.db.exists())
        self.cli("add", "A", "mode", "decision", "offline", "--source", "m1", "--confirmed")
        for action in ("replace", "withdraw"):
            with self.subTest(action=action), self.assertRaises(ValueError):
                self.cli(action, "1", "changed", "--source", "m2")
        self.assertIn("offline", self.cli("show", "A"))
        self.assertNotIn("changed", self.cli("history", "A", "mode"))

    def test_retries_are_idempotent_and_stale_changes_fail(self):
        self.cli("add", "A", "sync", "decision", "offline", "--source", "p1", "--confirmed")
        change = ("replace", "1", "online", "--source", "p2", "--confirmed")
        self.cli(*change)
        with self.assertRaises(ValueError):
            self.cli("withdraw", "1", "obsolete", "--source", "p3", "--confirmed")
        with self.assertRaises(ValueError):
            self.cli("add", "A", "sync", "preference", "other", "--source", "p4", "--confirmed")
        self.assertNotIn("offline", self.cli("show", "A"))
        self.assertIn("online", self.cli("show", "A"))
        withdrawal = ("withdraw", "2", "retired", "--source", "p5", "--confirmed")
        self.cli(*withdrawal)
        self.assertIn("No changes", self.cli(*change))
        self.assertIn("No changes", self.cli(*withdrawal))
        with self.assertRaises(ValueError):
            self.cli("replace", "3", "restored", "--source", "p6", "--confirmed")
        self.assertEqual(self.cli("show", "A"), "No entries.")
        history = self.cli("history", "A", "sync").splitlines()
        self.assertEqual(len(history), 3)
        self.assertIn("offline", history[0])
        self.assertIn("replaces #1", history[1])
        self.assertIn("withdraws #2", history[2])

    def test_observation_leaves_rule_visible_and_ranks_below_it(self):
        self.cli("add", "global", "format", "preference", "plain text", "--source", "f1", "--confirmed")
        self.cli("add", "A", "format", "observation", "chart", "--source", "f2")
        self.assertIn("plain text", self.cli("show", "A"))
        self.assertNotIn("chart", self.cli("show", "A"))
        self.assertIn("chart", self.cli("show", "A", "--evidence"))
        page = self.cli("show", "A", "--evidence", "--limit", "1")
        self.assertIn("plain text", page)
        self.assertNotIn("chart", page)
        self.assertIn("More entries", page)

    def test_default_limit_and_unicode_search(self):
        for index in range(9):
            self.cli("add", "A", f"key-{index}", "decision", f"café {index}",
                     "--source", f"source-{index}", "--confirmed")
        page = self.cli("show", "A")
        self.assertEqual(page.count("café"), 8)
        self.assertIn("More entries", page)
        self.assertNotIn("café 0", page)
        self.assertIn("café 0", self.cli("show", "A", "--match", "CAFÉ 0", "--limit", "1"))
        self.assertIn("café 0", self.cli("show", "A", "--match", "KEY-0"))
        self.assertNotIn("More entries", self.cli("show", "A", "--limit", "100"))

    def test_bad_limits_and_abbreviated_confirmation_are_rejected(self):
        for options in (
            ("show", "A", "--limit", "0"),
            ("show", "A", "--limit", "101"),
            ("add", "A", "mode", "decision", "offline", "--source", "n1", "--conf"),
        ):
            with self.subTest(options=options), redirect_stderr(StringIO()), self.assertRaises(SystemExit) as error:
                self.cli(*options)
            self.assertEqual(error.exception.code, 2)
        self.assertFalse(self.db.exists())

    def test_invalid_text_leaves_no_database(self):
        for text in ("   ", "two\nlines", "x" * 501):
            with self.subTest(text=text), self.assertRaises(ValueError):
                self.cli("add", "A", "style", "observation", text, "--source", "a1")
        self.assertFalse(self.db.exists())

    def test_v01_database_can_be_read_and_extended(self):
        self.db.parent.mkdir()
        with closing(sqlite3.connect(self.db)) as db, db:
            db.execute("""
                CREATE TABLE events (
                    id INTEGER PRIMARY KEY,
                    time TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now')),
                    scope TEXT NOT NULL, topic TEXT NOT NULL, kind TEXT NOT NULL,
                    body TEXT NOT NULL, source TEXT NOT NULL,
                    prev INTEGER UNIQUE REFERENCES events(id), withdrawn INTEGER NOT NULL,
                    UNIQUE (scope, topic, source)
                )
            """)
            db.execute("""
                INSERT INTO events (scope, topic, kind, body, source, withdrawn)
                VALUES ('demo', 'units', 'preference', 'meters', 'original', 0)
            """)
        self.assertIn("meters", self.cli("show", "demo"))
        self.cli("replace", "1", "feet", "--source", "revision", "--confirmed")
        self.assertIn("feet", self.cli("show", "demo"))
        with closing(sqlite3.connect(self.db)) as db:
            rows = db.execute("SELECT id, body, prev FROM events ORDER BY id").fetchall()
            self.assertEqual(rows, [(1, "meters", None), (2, "feet", 1)])


if __name__ == "__main__":
    unittest.main()
