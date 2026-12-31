"""Use only fabricated counters. No session files or account access."""
import json
import unittest

from tools.hac_meter import convert

S = "aaaaaaaa-1111-4000-8000-000000000001"
T = "bbbbbbbb-1111-4000-8000-000000000001"


def meter(**extra):
    row = dict(Key=S + ":" + T, SessionId=S, Complete=True, Failed=False,
               Partial=False, Cancelled=False, InputTokens=15, OutputTokens=6,
               Tokens=21, Text="private", RawParameters="private", Conversation="private")
    return json.dumps({**row, **extra})


class MeterTests(unittest.TestCase):
    def test_explicit_alias_only(self):
        row = convert([meter()], S, T, "r1")
        self.assertEqual(row["usage"], {"input_tokens": 15, "output_tokens": 6})
        self.assertFalse(row["complete"])
        self.assertNotIn("ms", row)
        for hidden in [S, T, "private", "cache", "actions"]:
            self.assertNotIn(hidden, json.dumps(row))

    def test_failure_is_not_completion(self):
        for flag, status in [("Failed", "failed"), ("Cancelled", "interrupted"),
                             ("Partial", "unknown")]:
            result = convert([meter(**{flag: True})], S, T, "r")
            self.assertEqual(result["status"], status)

    def test_unknown_and_mixed_turns(self):
        for lines in [[], [meter(Key=S + ":2026-01-01T10:00:00Z")], [meter(), meter()],
                      [meter(SessionId=T)], [meter(Tokens=22)], [meter(InputTokens=False)],
                      [meter(Cancelled=True, Failed=True)], [meter(Complete="False")]]:
            with self.assertRaises(ValueError):
                convert(lines, S, T, "r1")
        with self.assertRaises(ValueError):
            convert([meter()], S, "2026-01-01T10:00:00Z", "r1")
