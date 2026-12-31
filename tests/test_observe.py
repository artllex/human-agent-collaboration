"""Synthetic, in-memory examples. Never read a real transcript or create a log."""
from io import StringIO
import json
import sys
import unittest
from unittest.mock import patch

from tools.hac_observe import (METHODS, codex_turn, compare, main, measurement,
                               micro, preview, select_answer, total, usage)


def stream(*items):
    return StringIO("".join(json.dumps(item) + "\n" for item in items))


def cli(args, *items):
    output = StringIO()
    with patch.object(sys, "stdin", stream(*items)), patch.object(sys, "stdout", output), \
            patch.object(sys, "argv", ["hac_observe.py", *args]):
        main()
    return output.getvalue()


class ObservationTests(unittest.TestCase):
    def setUp(self):
        self.raw = {"input_tokens": 100, "cached_input_tokens": 80,
                    "output_tokens": 15, "reasoning_output_tokens": 5}
        self.a = dict(id="1", pair=1, arm="A", ms=900, clock="wall", setup="x",
                      ok=True, complete=True, usage=self.raw, actions=["read", "read"],
                      experiment="sample", order=1, active=[], source="provider")
        self.b = dict(self.a, id="2", arm="B", ms=850, usage=dict(self.raw, input_tokens=130),
                      active=["preview"], order=2)
        self.plan = dict(kind="plan", experiment="sample", setup="x", task="lookup", model="m",
                         settings="default", cache="cold", criterion="verified",
                         feature="preview", baseline=[])
        self.reverse = [dict(self.b, id="3", pair=2, order=1),
                        dict(self.a, id="4", pair=2, order=2)]

    def test_hidden_and_one_off(self):
        self.assertEqual(preview(self.a), "")
        self.assertEqual(preview(self.a, True), "HAC · odczyt karty ×2")
        self.assertIn("115 tokenów", micro(self.a))
        self.assertEqual(preview(self.a), "")
        self.assertEqual(preview(dict(self.b, session="other")), "")
        self.assertEqual(cli(["preview"], {"id": 0}), "")

    def test_operation_outcomes_are_not_method_success(self):
        write = dict(method="knowledge-capture", operation="write", status="rejected",
                     evidence="observed")
        row = dict(self.a, actions=[write])
        self.assertIn("zapis — odrzucono", preview(row, True))
        self.assertIn("knowledge capture / write — rejected", micro(row, "en"))
        self.assertIn("niepowodzenie", micro(dict(self.a, ok=False, actions=["write"])))
        self.assertIn("odrzucono", preview(dict(self.a, status="rejected", actions=["write"]), True))
        for evidence in ("observed", "reconstructed", "unknown", "none"):
            row["actions"] = [dict(write, status="success", evidence=evidence)]
            self.assertNotIn("confirmed effect", micro(row, "en"))
            if evidence == "reconstructed":
                self.assertIn("rekonstrukcja", preview(row, True))
            if evidence == "none":
                self.assertEqual(preview(row, True), "")
        row["actions"] = [dict(write, status="success", evidence="confirmed"), write]
        self.assertIn("confirmed effect", micro(row, "en"))
        self.assertIn("rejected", micro(row, "en"))

    def test_method_runs_are_not_tool_counts(self):
        steps = [dict(method="audit", operation="read", evidence="observed") for _ in range(3)]
        calls = [dict(method="agent-consultation", run=n, operation="consult") for n in (1, 2)]
        row = dict(self.a, actions=steps + calls + [dict(method="verification", count=None)])
        self.assertEqual(preview(row, True), "HAC · audyt · konsultacja ×2 · weryfikacja")
        for method in METHODS:
            self.assertNotIn("unknown method", micro(dict(self.a, actions=[method]), "en"))
        self.assertNotIn("audyt", preview(self.a, True))
        self.assertEqual(micro(row).count("115 tokenów"), 1)

    def test_output_is_allowlisted_and_access_is_current(self):
        hidden = "SENSITIVE\nDETAIL"
        action = dict(method=hidden, operation=hidden, evidence=hidden, status=hidden)
        row = dict(self.a, source=hidden, actions=[action], title=hidden, status=hidden)
        for text in (preview(row, True), micro(row)):
            self.assertNotIn("SENSITIVE", text)
            self.assertIn("nieznana metoda", text)
            self.assertEqual(len(text.splitlines()), 1)
        for value in (False, None, "false", 1):
            blocked = dict(self.a, authorized=value)
            self.assertEqual(micro(blocked), micro(None))
            self.assertEqual(preview(blocked, True), "")
            self.assertEqual(cli(["micro"], self.b, blocked), micro(None) + "\n")
        denied = dict(self.a, actions=[dict(method="audit", authorized=False)])
        self.assertNotIn("audyt", micro(denied))
        with self.assertRaises(ValueError):
            compare([self.plan, self.a, blocked])

    def test_last_substantive_and_explicit_references(self):
        control, report = dict(kind="control"), dict(kind="report")
        self.assertIs(select_answer([self.a, self.b, control, report]), self.b)
        self.assertIs(select_answer([self.a, self.b], "1"), self.a)
        self.assertIsNone(select_answer([self.a], "absent"))
        self.assertEqual(cli(["micro", "absent", "--lang", "en"], self.a), "HAC · no data\n")
        self.assertEqual(cli(["micro", "--user", "u"], dict(self.a, user_id="u")), micro(self.a) + "\n")
        with self.assertRaises(ValueError):
            select_answer([{"title": "1"}])

    def test_edits_and_forks_need_a_unique_reference(self):
        first = dict(self.a, user_id="u", session="s", version=1)
        edited = dict(first, version=2)
        fork = dict(first, session="f")
        for records in ([first, edited], [first, fork]):
            for selector in ({}, {"message": "1"}, {"user": "u"}):
                with self.assertRaises(ValueError):
                    select_answer(records, **selector)
        self.assertIs(select_answer([first, edited, fork], "1", version="2", session="s"), edited)
        with self.assertRaises(ValueError):
            select_answer([first, edited], user="u", message="1")
        self.assertIsNone(select_answer([first, dict(self.b, session="s", version=2)], version=1))
        with self.assertRaises(ValueError):
            select_answer([dict(self.a, turn="t"), dict(self.b, turn="t")], "1")

    def test_missing_is_not_zero_and_partial_is_not_full(self):
        self.assertIn("niezmierzone", micro(dict(self.a, usage=None)))
        self.assertIn("czas niezmierzony", micro(dict(self.a, ms=None)))
        zero = dict(self.a, ms=0, usage=dict(input_tokens=0, output_tokens=0))
        self.assertIn("0 ms", micro(zero))
        self.assertIn("0 tokenów", micro(zero))
        for change in (dict(complete=False), dict(status="interrupted"), dict(session="s"),
                       dict(id=None), dict(source="unknown"), dict(scope="attempt")):
            partial = dict(self.a, **change)
            self.assertIn("tylko zarejestrowany zakres", micro(partial))
            self.assertNotIn("full answer", micro(partial, "en"))
        interrupted = dict(self.a, status="interrupted", user_ms=40)
        text = micro(interrupted, "en")
        for item in ("interrupted", "waiting for user 40 ms", "115 tokens", "(partial)"):
            self.assertIn(item, text)
        self.assertEqual(compare([self.plan, interrupted, self.b])["eligible"], 0)

    def test_external_turn_id_is_required_for_full_coverage(self):
        meter = dict(self.a, source="codex-meter", scope="turn", session="s", status="completed")
        self.assertFalse(measurement(meter).complete)
        self.assertTrue(measurement(dict(meter, turn="t")).complete)
        self.assertFalse(measurement(dict(self.a, turn="t")).complete)
        second = dict(meter, id="2", turn="other", usage=self.b["usage"], complete=False)
        self.assertIn("145 tokens", cli(["micro", "2", "--lang", "en"], dict(meter, turn="t"), second))
        self.assertIn("recorded scope only", micro(second, "en"))

    def test_attempts_deduplication_coverage_and_no_parallel_time_sum(self):
        attempt = dict(id="x", usage=self.raw, agent="first", ms=600)
        retry = dict(attempt, id="y")
        sibling = dict(attempt, agent="second")
        row = dict(self.a, usage=None, disjoint=True, attempts=[attempt, attempt, retry, sibling])
        self.assertEqual(total(row), 345)
        self.assertIn("pełna odpowiedź", micro(row))
        self.assertIn("900 ms", micro(row))
        self.assertEqual(total(dict(row, usage=self.raw)), 115)
        self.assertIsNone(total(dict(row, disjoint=False)))
        partial = dict(row, attempts=[attempt, dict(retry, usage=None)])
        self.assertEqual(total(partial), 115)
        self.assertFalse(measurement(partial).complete)
        self.assertIsNone(total(dict(row, attempts=[attempt, dict(retry, authorized=False)])))
        for bad in [dict(attempt, source="hook"), dict(attempt, turn="other"),
                    dict(attempt, usage=self.b["usage"]), dict(attempt, id=None)]:
            with self.assertRaises(ValueError):
                measurement(dict(row, attempts=[attempt, bad]))

    def test_statistics_and_order_dependence(self):
        result = compare([self.plan, self.b, self.a])
        self.assertEqual((result["median_ms"], result["median_tokens"]), (-50, 30))
        self.assertEqual(result["state_ms"], "single_order")
        result = compare([self.a, self.b, *self.reverse], plan=self.plan)
        self.assertEqual(result["state_ms"], "consistent")
        self.assertEqual(result["orders_tokens"], {"AB": 1, "BA": 1})
        self.assertEqual(result["range_tokens"], [30, 30])
        self.assertEqual(result["quality"]["A"]["correct_rate"], 1)
        self.reverse[0]["ms"] = 1000
        result = compare([self.plan, self.a, self.b, *self.reverse])
        self.assertEqual(result["range_ms"], [-50, 100])
        self.assertEqual(result["median_ms"], 25)
        self.assertEqual(result["state_ms"], "mixed_signs")

    def test_no_ui_or_incomplete_metrics_in_deltas(self):
        for clock in ("ui", None):
            result = compare([self.plan, dict(self.a, clock=clock), dict(self.b, clock=clock)])
            self.assertIsNone(result["median_ms"])
            self.assertEqual(result["median_tokens"], 30)
        for change in (dict(complete=False), dict(usage=None), dict(source="manual")):
            result = compare([self.plan, self.a, dict(self.b, **change)])
            self.assertIsNone(result["median_tokens"])
            self.assertEqual(result["median_ms"], -50)
        self.assertIsNone(compare([self.plan, self.a, dict(self.b, time_complete=False)])["median_ms"])

    def test_plan_and_active_variants_control_eligibility(self):
        with self.assertRaises(ValueError):
            compare([self.a, self.b])
        for change in (dict(setup="y"), dict(cache="warm"), dict(ok=False), dict(order=1),
                       dict(active=None), dict(active=["preview", "audit"]), dict(model="other")):
            result = compare([self.plan, self.a, dict(self.b, **change)])
            self.assertEqual(result["eligible"], 0)
            self.assertEqual(sum(result["omitted"].values()), 1)
        # Downstream work is included without adding more independent switches.
        b = dict(self.b, actions=["read", "test", "review"])
        self.assertEqual(compare([self.plan, self.a, b])["eligible"], 1)
        self.assertEqual(compare([self.plan, self.a])["eligible"], 0)
        for bad in (self.b, dict(self.b, id="1"), dict(self.b, arm="A")):
            with self.assertRaises(ValueError):
                compare([self.plan, self.a, self.b, bad])
        with self.assertRaises(ValueError):
            compare([self.plan, dict(self.a, session="s", turn="t"), dict(self.b, session="s", turn="t")])

    def test_legacy_rows_only_with_explicit_interpretation(self):
        plan = dict(self.plan, baseline=["read"], feature="find", active_from_actions=True)
        a = dict(self.a, active=None, actions=["read"], clock="tool", usage=None)
        b = dict(self.b, active=None, actions=["read", "find"], clock="tool", usage=None)
        result = json.loads(cli(["compare"], plan, a, b))
        self.assertEqual(result["median_ms"], -50)
        self.assertIsNone(result["median_tokens"])
        self.assertEqual(compare([plan, a, dict(b, actions=["read", "find", "audit"])])["eligible"], 0)

    def test_corrections_and_success_rates_are_separate(self):
        task = dict(ok=True, complete=True, usage=self.b["usage"], interventions=1, clock="wall", ms=1400)
        a = dict(self.a, ok=False, task_total=task)
        b = dict(self.b, task_total=dict(task, ms=850, interventions=0))
        result = compare([self.plan, a, b])
        self.assertEqual(result["eligible"], 0)
        self.assertEqual(result["quality"]["A"]["correct_rate"], 0)
        self.assertEqual(result["task_total"]["median_ms"], -550)
        self.assertEqual(result["task_total"]["median_tokens"], 0)
        self.assertEqual(result["task_total"]["median_interventions"], -1)
        self.assertEqual(compare([self.plan, dict(a, clock="ui"), dict(b, clock="ui")])
                         ["task_total"]["median_ms"], -550)
        with self.assertRaises(ValueError):
            compare([self.plan, a, dict(b, task_total=dict(task, ms=1))])

    def test_codex_import_is_filtered_and_single_turn_only(self):
        events = [{"type": "turn.started", "turn_id": "t"},
                  {"type": "item.completed", "text": "PRIVATE"},
                  {"type": "turn.completed", "usage": dict(self.raw, other="PRIVATE")}]
        self.assertEqual(json.loads(cli(["usage"], *events)), self.raw)
        self.assertEqual(codex_turn(["\ufeff" + stream(*events[:1]).read(), *stream(*events[1:])]), self.raw)
        for bad in (events[:-1], events * 2, events + [{"type": "turn.failed"}],
                    events[1:], events[:1] + [dict(events[2], turn_id="other")],
                    events + [{"type": "turn.interrupted"}], [dict(type=42)],
                    events[:1] + [dict(events[2], status="failed")]):
            with self.assertRaises(ValueError):
                codex_turn(stream(*bad))
        with self.assertRaises(ValueError):
            codex_turn(['{"type":"turn.started","type":"turn.completed"}'])
        for bad in (dict(cached_input_tokens=101), dict(reasoning_output_tokens=16),
                    dict(input_tokens=True), dict(output_tokens=-1), dict(output_tokens=0.5)):
            with self.assertRaises(ValueError):
                usage(dict(self.raw, **bad))


if __name__ == "__main__":
    unittest.main()
