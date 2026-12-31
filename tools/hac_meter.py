"""Convert one explicitly selected Codex Meter turn to HAC JSONL. No persistence."""
import argparse
import json
from pathlib import Path
import re
import subprocess
import sys
from uuid import UUID


def guid(value):
    canonical = str(UUID(value))
    if canonical != value or not UUID(value).int:
        raise ValueError("A canonical nonzero UUID is required.")
    return value


def convert(lines, session, turn, label):
    key = guid(session) + ":" + guid(turn)
    if not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9_-]{0,47}", label):
        raise ValueError("Use a short local alias.")
    selected = None
    for line in lines:
        if not line.strip():
            continue
        row = json.loads(line)
        if not isinstance(row, dict):
            raise ValueError("Not a Meter row.")
        if row.get("Key") != key:
            continue
        if row.get("SessionId") != session or selected is not None:
            raise ValueError("Ambiguous turn.")
        selected = row
    if selected is None:
        raise ValueError("No matching turn.")
    flags = [selected[k] for k in ("Complete", "Failed", "Cancelled", "Partial")]
    if not all(type(v) is bool for v in flags) or sum(flags[1:]) > 1:
        raise ValueError("Invalid status.")
    done, failed, cancelled, partial = flags
    status = ("failed" if failed else "interrupted" if cancelled else
              "completed" if done and not partial else "unknown")
    values = [selected[k] for k in ("InputTokens", "OutputTokens", "Tokens")]
    if any(type(n) is not int or n < 0 for n in values):
        raise ValueError("Invalid counter.")
    inp, out, total = values
    if inp + out != total or not total:
        raise ValueError("Missing or inconsistent usage.")
    # Meter measures the selected prompt, not all children or the complete UI wait.
    return {"id": label, "kind": "answer", "source": "codex-meter", "scope": "turn",
            "status": status, "complete": False,
            "usage": {"input_tokens": inp, "output_tokens": out}}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--session", required=True, type=guid)
    parser.add_argument("--turn", required=True, type=guid)
    parser.add_argument("--id", required=True, help="Local non-sensitive alias for this answer")
    parser.add_argument("--meter-source", type=Path)
    parser.add_argument("--session-file", type=Path)
    args = parser.parse_args()
    if bool(args.meter_source) != bool(args.session_file):
        parser.error("Supply both --meter-source and --session-file or neither.")
    lines = sys.stdin
    if args.meter_source:
        script = Path(__file__).with_name("Export-HacMeter.ps1")
        proc = subprocess.run(
            ["pwsh", "-NoLogo", "-NoProfile", "-NonInteractive", "-File", str(script.resolve()),
             "-MeterSource", str(args.meter_source.resolve(strict=True)),
             "-SessionFile", str(args.session_file.absolute()),
             "-Session", args.session, "-Turn", args.turn],
            stdin=subprocess.DEVNULL, capture_output=True, timeout=60, check=True,
        )
        lines = proc.stdout.decode("utf-8-sig").splitlines()
    print(json.dumps(convert(lines, args.session, args.turn, args.id)))


if __name__ == "__main__":
    try:
        main()
    except (ValueError, KeyError, TypeError, OSError, subprocess.SubprocessError):
        sys.exit("No reliable measurement. Check Meter source version, unique IDs and counters.")
