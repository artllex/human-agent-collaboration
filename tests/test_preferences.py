"""Use synthetic owners and private databases. Never touch a real profile."""
import importlib.util
import json
from contextlib import closing
from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from datetime import datetime, timezone

spec = importlib.util.spec_from_file_location(
    "preferences", Path(__file__).resolve().parents[1] / "tools/preferences.py")
prefs = importlib.util.module_from_spec(spec)
spec.loader.exec_module(prefs)


class PersonalizationTests(unittest.TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.db = Path(folder.name) / "alice.sqlite3"

    def cli(self, *args, owner="alice", db=None):
        return prefs.run(prefs.arguments(["--db", str(db or self.db), "--owner", owner, *args]))

    def init(self, evidence=True):
        return self.cli("init", "--scope", "global", "--scope", "alpha", "--scope", "beta",
                        "--confirmed", *(["--allow-evidence"] if evidence else []))

    def add(self, scope, key, kind, body, source, *extra):
        return self.cli("add", scope, key, kind, body, "--source", source,
                        "--confirmed", *extra)["id"]

    def show(self, scope, *extra):
        return [r["body"] for r in self.cli("show", scope, *extra)["entries"]]

    def test_owner_consent_and_no_unrequested_profile(self):
        with self.assertRaises(ValueError):
            self.cli("show", "global")
        with self.assertRaises(ValueError):
            self.cli("init", "--scope", "global")
        self.assertFalse(self.db.exists())
        self.init(evidence=False)
        self.add("global", "style", "preference", "Alice only", "a1")
        for action in (("show", "global"), ("review", "--all"), ("forget", "1", "--confirmed"),
                       ("add", "global", "other", "preference", "new", "--source", "a2", "--confirmed")):
            with self.assertRaisesRegex(ValueError, "owner"):
                self.cli(*action, owner="bob")
        with self.assertRaises(FileExistsError):
            self.cli("init", "--scope", "global", "--confirmed", owner="bob")
        second = self.db.with_name("bob.sqlite3")
        self.cli("init", "--scope", "global", "--confirmed", owner="bob", db=second)
        self.assertEqual(self.cli("show", "global", owner="bob", db=second)["entries"], [])
        self.assertEqual(self.show("global"), ["Alice only"])

    def test_authorized_scope_and_no_implicit_promotion(self):
        self.init(evidence=False)
        with self.assertRaisesRegex(ValueError, "authorized"):
            self.cli("show", "other")
        with self.assertRaisesRegex(ValueError, "authorized"):
            self.add("other", "mode", "preference", "other", "x")
        with self.assertRaisesRegex(ValueError, "Learning"):
            self.add("alpha", "mode", "hypothesis", "maybe", "x")
        with self.assertRaisesRegex(ValueError, "confirmed"):
            self.cli("add", "alpha", "mode", "preference", "yes", "--source", "x")
        self.cli("allow", "other", "--confirmed")
        self.add("other", "mode", "preference", "other", "x")
        self.assertEqual(self.show("alpha"), [])
        self.assertEqual(self.show("other"), ["other"])
        self.assertEqual(len(self.cli("review", "other")["entries"]), 1)

    def test_project_override_expiration_and_review(self):
        self.init()
        with patch.object(prefs, "utcnow", return_value=datetime(2027, 1, 1, tzinfo=timezone.utc)):
            g = self.add("global", "style", "preference", "short", "g")
            p = self.add("alpha", "style", "preference", "detailed", "p", "--until", "2027-01-03")
            self.add("alpha", "style", "hypothesis", "maybe charts", "h")
            self.assertEqual(self.show("alpha"), ["detailed"])
            self.assertEqual(self.show("beta"), ["short"])
            self.assertEqual(self.show("alpha", "--key", "style"), ["detailed"])
        with patch.object(prefs, "utcnow", return_value=datetime(2027, 1, 3, tzinfo=timezone.utc)):
            self.assertEqual(self.show("alpha"), ["short"])
            data = {r["id"]: r for r in self.cli("review", "alpha")["entries"]}
            self.assertEqual(data[g]["status"], "current")
            self.assertEqual(data[p]["status"], "expired")
            self.assertTrue(any(r["kind"] == "hypothesis" for r in data.values()))
        with self.assertRaisesRegex(ValueError, "Review one scope"):
            self.cli("review")

    def test_expired_evidence_transitively_invalidates_rules(self):
        self.init()
        with patch.object(prefs, "utcnow", return_value=datetime(2027, 1, 1, tzinfo=timezone.utc)):
            obs = self.add("alpha", "a", "observation", "temporary", "a", "--until", "2027-01-02")
            h = self.add("alpha", "b", "hypothesis", "maybe", "b", "--based-on", str(obs))
            self.add("alpha", "c", "preference", "agreed conditionally", "c", "--based-on", str(h))
            self.assertEqual(self.show("alpha"), ["agreed conditionally"])
        with patch.object(prefs, "utcnow", return_value=datetime(2027, 1, 2, tzinfo=timezone.utc)):
            self.assertEqual(self.show("alpha"), [])
            self.assertEqual([r["status"] for r in self.cli("review", "alpha")["entries"]],
                             ["expired", "invalidated", "invalidated"])

    def test_replacement_does_not_transfer_dependencies_to_new_version(self):
        self.init()
        base = self.add("global", "a", "preference", "original", "a1")
        child = self.add("alpha", "b", "hypothesis", "inferred", "b", "--based-on", str(base))
        self.add("alpha", "c", "preference", "child", "c", "--based-on", str(child))
        with self.assertRaises(ValueError):
            self.cli("replace", str(base), "new", "--source", "a2")
        new = self.cli("replace", str(base), "new", "--source", "a2", "--confirmed")["id"]
        self.assertEqual(self.show("alpha"), ["new"])
        with self.assertRaises(ValueError):
            self.cli("withdraw", str(base), "stale", "--source", "a3", "--confirmed")
        self.cli("withdraw", str(new), "changed my mind", "--source", "a3", "--confirmed")
        self.assertEqual(self.show("alpha"), [])
        rows = self.cli("review", "--all")["entries"]
        self.assertEqual([r["status"] for r in rows], ["superseded", "invalidated", "invalidated", "withdrawn"])

    def test_basis_scope_and_invalidated_dependency(self):
        self.init()
        a = self.add("alpha", "a", "observation", "only alpha", "a")
        for scope in ("global", "beta"):
            with self.assertRaises(ValueError):
                self.add(scope, "a", "hypothesis", "not permitted", "b", "--based-on", str(a))
        self.cli("withdraw", str(a), "retired", "--source", "a2", "--confirmed")
        with self.assertRaises(ValueError):
            self.add("alpha", "b", "hypothesis", "stale", "a3", "--based-on", str(a))

    def test_pause_blocks_retrieval_and_learning_but_review_and_forget_work(self):
        self.init()
        i = self.add("alpha", "a", "preference", "value", "a")
        self.cli("pause", "--confirmed")
        with self.assertRaisesRegex(ValueError, "paused"):
            self.cli("show", "alpha")
        with self.assertRaisesRegex(ValueError, "paused"):
            self.add("alpha", "b", "hypothesis", "no", "b")
        self.assertTrue(self.cli("review", "alpha")["paused"])
        self.cli("forget", str(i), "--confirmed")
        self.cli("resume", "--confirmed")
        self.assertEqual(self.show("alpha"), [])

    def test_scope_revocation_keeps_review_but_blocks_use(self):
        self.init()
        i = self.add("global", "a", "preference", "global secret", "a")
        self.add("alpha", "b", "preference", "dependent", "b", "--based-on", str(i))
        self.cli("revoke", "global", "--confirmed")
        self.assertEqual(self.show("alpha"), [])
        self.assertEqual([r["status"] for r in self.cli("review", "alpha")["entries"]],
                         ["scope_disabled", "invalidated"])
        with self.assertRaises(ValueError):
            self.cli("show", "global")
        self.cli("allow", "global", "--confirmed")
        self.assertEqual(set(self.show("alpha")), {"global secret", "dependent"})

    def test_forget_deletes_history_derivatives_and_shared_source_and_blocks_reimport(self):
        self.init()
        marker = "UNIQUE-FORGET-TEST-9Z7F"
        root = self.add("global", "a", "preference", marker, "s1")
        sibling = self.add("beta", "same-note", "observation", marker, "s1")
        child = self.add("alpha", "b", "hypothesis", marker, "s2", "--based-on", str(root))
        leaf = self.add("alpha", "c", "preference", marker, "s3", "--based-on", str(child))
        revised = self.cli("replace", str(root), marker + " edited", "--source", "s4", "--confirmed")["id"]
        unrelated = self.add("beta", "other", "decision", "keep", "s9")
        preview = self.cli("forget", str(revised))
        self.assertEqual(preview["affected_ids"], sorted([root, sibling, child, leaf, revised]))
        self.assertIn(marker, json.dumps(self.cli("review", "--all")))
        self.assertEqual(self.cli("forget", str(revised), "--confirmed")["status"], "forgotten_in_profile")
        self.assertEqual([r["id"] for r in self.cli("review", "--all")["entries"]], [unrelated])
        self.assertNotIn(marker.encode(), self.db.read_bytes())
        for ext in ("-wal", "-journal"):
            self.assertFalse(Path(str(self.db)+ext).exists())
        for s in ("s1", "s2", "s3", "s4"):
            with self.assertRaisesRegex(ValueError, "forgotten"):
                self.add("beta", "other-key", "hypothesis", "reimport", s)
        later = self.add("beta", "new", "preference", "new", "s10")
        self.assertGreater(later, unrelated)

    def test_legacy_is_not_opened_as_profile(self):
        with closing(sqlite3.connect(self.db)) as db, db:
            db.execute("CREATE TABLE events(body TEXT)")
            db.execute("INSERT INTO events VALUES ('legacy-only')")
        before = self.db.read_bytes()
        with self.assertRaisesRegex(ValueError, "format"):
            self.cli("review", "--all")
        with self.assertRaises(FileExistsError):
            self.init()
        self.assertEqual(self.db.read_bytes(), before)

    def test_refuse_mutation_in_wal_profile(self):
        self.init()
        i = self.add("alpha", "a", "preference", "keep until safe", "a")
        with closing(sqlite3.connect(self.db)) as db:
            self.assertEqual(db.execute("PRAGMA journal_mode=WAL").fetchone()[0], "wal")
        with self.assertRaisesRegex(ValueError, "DELETE journal"):
            self.cli("forget", str(i), "--confirmed")
        self.assertEqual(self.show("alpha"), ["keep until safe"])
        with closing(sqlite3.connect(self.db)) as db:
            db.execute("PRAGMA journal_mode=DELETE")
        self.assertEqual(self.cli("forget", str(i), "--confirmed")["status"], "forgotten_in_profile")


if __name__ == "__main__":
    unittest.main()
