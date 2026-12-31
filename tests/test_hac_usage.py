"""Synthetic local rollouts only. No account, external tools or real session history."""
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

from tools.hac_usage import audit

METER = Path(__file__).resolve().parents[1] / "tools/hac_meter.py"
S, P, T, U = [f"00000000-1111-4000-8000-00000000000{i}" for i in range(1, 5)]


def meta(thread=S, **extra):
    return {"type": "session_meta", "payload": {"id": thread, "session_id": thread, **extra}}


def event(kind, second=0, **extra):
    return {"type": "event_msg", "timestamp": f"2026-01-01T10:00:{second:02d}Z",
            "payload": {"type": kind, **extra}}


def counters(n):
    return dict(input_tokens=10*n, cached_input_tokens=7*n, output_tokens=5*n,
                reasoning_output_tokens=3*n, total_tokens=15*n)


def sample(n, step=1):
    return event("token_count", info={"total_token_usage": counters(n),
                                      "last_token_usage": counters(step)})


def turn(key=T, n=1, start=0):
    return [event("task_started", start, turn_id=key), sample(n),
            event("task_complete", start+4, turn_id=key, duration_ms=3900,
                  last_agent_message="SENSITIVE")]


class AuditTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)

    def write(self, records, session=S, name="example"):
        path = self.root / f"rollout-{name}-{session}.jsonl"
        data = "".join(json.dumps(row) + "\n" for row in records)
        path.write_text(data, encoding="utf-8-sig")
        return path

    def check_issue(self, records, code, target=None):
        self.write(records)
        result = audit(self.root, [S], target)
        self.assertFalse(result["complete"])
        self.assertIsNone(result["total"])
        self.assertEqual(result["sessions"], [{"issue": code}])

    def run_cli(self, *args):
        return subprocess.run([sys.executable, "-B", str(METER), "audit", "--sessions",
                               str(self.root), "--session", S, *args], capture_output=True, text=True)

    def test_cli_selected_turn_deltas_and_no_raw_fields(self):
        records = [meta(), *turn(), *turn(U, 2, 8)]
        records[-1:-1] = [sample(2), event("token_count", info=None), sample(3)]
        self.write(records)
        proc = self.run_cli("--turn", U)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        for secret in [S, T, U, "SENSITIVE", self.root.name]:
            self.assertNotIn(secret, proc.stdout + proc.stderr)
        total = json.loads(proc.stdout)["total"]
        self.assertEqual(total["usage"], counters(2))
        self.assertEqual(total["turns"], 1)
        total = audit(self.root, [S])["total"]
        self.assertEqual(total["usage"], counters(3))
        self.assertEqual(total["covered_ms"], 8000)

    def test_inheritance_uses_verified_boundary_and_own_id(self):
        records = [meta(session_id=P, forked_from_id=P, subagent_history_start_ordinal=5),
                   meta(P), *turn(), *turn(U)]
        for i, row in enumerate(records):
            row["ordinal"] = i
        self.write(records)
        self.assertEqual(audit(self.root, [S])["total"]["usage"], counters(1))
        self.check_issue(records, "no_matching_turn", T)
        del records[0]["payload"]["subagent_history_start_ordinal"]
        self.check_issue(records, "unknown_history")
        self.check_issue([meta(P, session_id=S), *turn()], "wrong_thread")
        self.check_issue([meta(), *turn(), meta(P), *turn(U, 2)], "unknown_history")

    def test_parallel_turns_have_separate_clocks(self):
        self.write([meta(), *turn()])
        self.write([meta(P), *turn(U, start=2)], P)
        total = audit(self.root, [P, S])["total"]
        self.assertEqual(total, {"turns": 2, "usage": counters(2), "turn_ms": 7800,
                                 "covered_ms": 6000, "user_wait_ms": None})

    def test_ambiguous_or_missing_files_and_repeated_threads(self):
        self.write([meta(), *turn()])
        proc = self.run_cli("--session", P)
        self.assertEqual(proc.returncode, 1)
        self.assertEqual(json.loads(proc.stdout)["sessions"][1], {"issue": "missing_file"})
        self.assertEqual(self.run_cli("--session", S).returncode, 2)
        self.assertEqual(self.run_cli("--session", P, "--turn", U).returncode, 2)
        self.write([meta(), *turn()], name="duplicate")
        self.check_issue([meta(), *turn()], "ambiguous_file")

    def test_duplicate_turn_within_or_across_threads(self):
        self.check_issue([meta(), *turn(), *turn()], "ambiguous_turn")
        self.write([meta(), *turn()])
        self.write([meta(P), *turn()], P)
        result = audit(self.root, [S, P])
        self.assertIsNone(result["total"])
        self.assertEqual(result["sessions"][1], {"issue": "duplicate_turn"})

    def test_gaps_and_unfinished_turn(self):
        self.check_issue([meta(), *turn(n=2)], "counter_gap")
        self.check_issue([meta(), *turn(), *turn(U, 3)], "counter_gap")
        self.check_issue([meta(), *turn(n=1), *turn(U, 1)], "missing_usage")
        self.check_issue([meta(), *turn()[:-1]], "unfinished_turn")
        self.check_issue([meta(), sample(1)], "unassigned_usage")
        self.check_issue([dict(meta(), ordinal=0), dict(turn()[0], ordinal=2)], "ordinal_gap")
        records = [meta(), *turn(), *turn(U, 2)[:-1]]
        self.write(records)
        self.assertTrue(audit(self.root, [S], T)["complete"])
        self.check_issue(records, "unfinished_turn")
        self.check_issue([*records, event("turn_aborted", turn_id=U)], "unfinished_turn")

    def test_invalid_or_inconsistent_components(self):
        for field, value, code in [("cached_input_tokens", 11, "invalid_log"),
                                   ("reasoning_output_tokens", 6, "invalid_log"),
                                   ("output_tokens", True, "invalid_log"),
                                   ("total_tokens", 16, "invalid_total"),
                                   ("cached_input_tokens", 6, "counter_gap")]:
            with self.subTest(field=field):
                records = [meta(), *turn()]
                records[2]["payload"]["info"]["last_token_usage"][field] = value
                self.check_issue(records, code)

    def test_conflicting_context_and_uncertain_reasoning(self):
        begin, usage, end = turn()
        context = {"type": "turn_context", "payload": {"turn_id": U}}
        self.check_issue([meta(), begin, context, usage, end], "ambiguous_turn")
        self.check_issue([meta(), begin, usage, event("error"), end], "unfinished_turn")
        end["payload"]["status"] = "failed"
        self.check_issue([meta(), begin, usage, end], "unfinished_turn")
        usage["payload"]["info"]["last_usage_includes_reasoning"] = False
        self.check_issue([meta(), begin, usage, turn()[-1]], "uncertain_reasoning")

    def test_unknown_components_and_clocks_are_not_zero(self):
        records = [meta(), *turn()]
        del records[1]["timestamp"], records[-1]["payload"]["duration_ms"]
        for values in records[2]["payload"]["info"].values():
            del values["cached_input_tokens"], values["reasoning_output_tokens"]
        self.write(records)
        total = audit(self.root, [S])["total"]
        self.assertEqual(total["usage"], dict(input_tokens=10, output_tokens=5, total_tokens=15))
        self.assertIsNone(total["turn_ms"])
        self.assertIsNone(total["covered_ms"])

    def test_broken_json_never_echoes_the_record(self):
        path = self.write([meta(), *turn()])
        with path.open("a", encoding="utf-8") as stream:
            stream.write('{"payload": "SENSITIVE"')
        proc = self.run_cli()
        self.assertEqual(proc.returncode, 1)
        self.assertNotIn("SENSITIVE", proc.stdout + proc.stderr)
        self.assertEqual(json.loads(proc.stdout)["sessions"], [{"issue": "invalid_log"}])
