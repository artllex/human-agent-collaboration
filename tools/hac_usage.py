"""Read-only rollout audit for hac_meter.py. Keep only counters, times and turn keys."""
from datetime import datetime
import os
from pathlib import Path
from typing import NamedTuple

if __package__:
    from .hac_observe import count, rows, usage
else:
    from hac_observe import count, rows, usage


class Issue(ValueError):
    """Only fixed issue codes may leave the reader."""


def require(condition, code):
    if not condition:
        raise Issue(code)


def local_rows(stream, session):
    events = rows(stream)
    head = next(events, {})
    meta = head.get("payload")
    # session_id can be the parent. Only id identifies the selected rollout.
    require(head.get("type") == "session_meta" and isinstance(meta, dict)
            and meta.get("id") == session, "wrong_thread")
    boundary = meta.get("subagent_history_start_ordinal", 0)
    require(type(boundary) is int and boundary >= 0, "unknown_history")
    if not boundary:
        require(not meta.get("forked_from_id") and not meta.get("history_base"),
                "unknown_history")
    numbered = "ordinal" in head
    require((numbered and count(head["ordinal"]) == 0) or (not numbered and not boundary),
            "ordinal_gap")
    for i, row in enumerate(events, 1):
        require(("ordinal" in row) == numbered and (not numbered or count(row["ordinal"]) == i),
                "ordinal_gap")
        if i < boundary:
            continue
        require(isinstance(row.get("type"), str), "invalid_log")
        require(row["type"] != "session_meta", "unknown_history")
        yield row


def snapshot(info):
    def checked(raw):
        u = usage(raw)
        require(count(raw["total_tokens"]) == u["input_tokens"] + u["output_tokens"],
                "invalid_total")
        return u

    last = checked(info["last_token_usage"])
    require(info.get("last_usage_includes_reasoning", True) is True
            or last.get("reasoning_output_tokens") == 0, "uncertain_reasoning")
    return checked(info["total_token_usage"]), last


def instant(row):
    try:
        value = datetime.fromisoformat(row["timestamp"].replace("Z", "+00:00"))
        if value.utcoffset() is not None:
            return round(value.timestamp() * 1000)
    except (AttributeError, KeyError, ValueError, TypeError, OSError, OverflowError):
        pass
    return None


class Turn(NamedTuple):
    key: str
    counters: dict
    start: int | None
    end: int | None
    duration: int | None


def summed(readings):
    return {k: sum(u[k] for u in readings) for k in readings[0] if all(k in u for u in readings)}


def read_turns(stream, session, target=None):
    """Check each cumulative advance against the last call, even across turns."""
    seen, turns = set(), []
    active = previous = None
    for row in local_rows(stream, session):
        if row["type"] == "turn_context" and active is not None:
            require(row["payload"].get("turn_id", active) == active, "ambiguous_turn")
        if row.get("type") != "event_msg":
            continue
        p = row["payload"]
        kind, key = p["type"], p.get("turn_id")
        if kind == "task_started":
            require(active is None and isinstance(key, str) and key and key not in seen,
                    "ambiguous_turn")
            seen.add(key)
            active, start, calls = key, instant(row), []
        elif kind == "token_count" and p.get("info") is not None:
            current = snapshot(p["info"])
            if current == previous:
                continue
            require(active is not None and key in (None, active), "unassigned_usage")
            total, last = current
            before = previous[0] if previous else dict.fromkeys(total, 0)
            require(total.keys() == last.keys() == before.keys()
                    and all(before[k] + last[k] == total[k] for k in total), "counter_gap")
            previous = current
            if last["input_tokens"] + last["output_tokens"]:
                calls.append(last)
        elif kind == "error" and target in (None, active):
            raise Issue("unfinished_turn")
        elif kind in ("task_complete", "turn_aborted", "task_failed"):
            require(active is not None and key == active, "ambiguous_turn")
            if target is None or target == active:
                require(kind == "task_complete" and p.get("status", "completed") == "completed",
                        "unfinished_turn")
                require(calls, "missing_usage")
                duration = p.get("duration_ms")
                if type(duration) is not int or duration < 0:
                    duration = None
                turns.append(Turn(active, summed(calls), start, instant(row), duration))
            active = None
    require(active is None or target not in (None, active), "unfinished_turn")
    require(turns, "no_matching_turn")
    return turns


def covered_ms(turns):
    """Union of logged event intervals. Exclude both overlaps and gaps."""
    if any(t.start is None or t.end is None or t.end < t.start for t in turns):
        return None
    covered, end = 0, min(t.start for t in turns)
    for t in sorted(turns, key=lambda t: t.start):
        covered += max(0, t.end - max(end, t.start))
        end = max(end, t.end)
    return covered


def summarize(turns):
    counters = summed([t.counters for t in turns])
    counters["total_tokens"] = counters["input_tokens"] + counters["output_tokens"]
    duration = sum(t.duration for t in turns) if all(t.duration is not None for t in turns) else None
    return {"turns": len(turns), "usage": counters, "turn_ms": duration,
            "covered_ms": covered_ms(turns), "user_wait_ms": None}


def fail_scan(error):
    raise error


def audit(directory, sessions, target=None):
    """Inspect only matching rollout files. Never publish a partial aggregate."""
    paths = {session: [] for session in sessions}
    require(paths and len(paths) == len(sessions) and (not target or len(paths) == 1),
            "ambiguous_selection")
    try:
        root = Path(directory).resolve(strict=True)
        for folder, dirs, names in os.walk(root, onerror=fail_scan):
            if hasattr(Path, "is_junction"):
                dirs[:] = [d for d in dirs if not Path(folder, d).is_junction()]
            for name in names:
                if name.startswith("rollout-") and name.endswith(".jsonl"):
                    key = Path(name).stem[-36:]
                    if key in paths and name.endswith(f"-{key}.jsonl"):
                        paths[key].append(Path(folder, name))
    except OSError:
        return {"complete": False, "issue": "scan_failed", "total": None, "sessions": []}

    reports, selected, seen = [], [], set()
    for session, matches in paths.items():
        try:
            require(matches, "missing_file")
            require(len(matches) == 1, "ambiguous_file")
            path = matches[0]
            require(not path.is_symlink() and path.is_file()
                    and path.resolve(strict=True).is_relative_to(root), "invalid_file")
            with path.open(encoding="utf-8-sig") as stream:
                turns = read_turns(stream, session, target)
            require(not any(t.key in seen for t in turns), "duplicate_turn")
            seen.update(t.key for t in turns)
            selected.extend(turns)
            reports.append(summarize(turns))
        except Issue as e:
            reports.append({"issue": str(e)})
        except (ValueError, KeyError, TypeError, AttributeError, RecursionError, OverflowError, OSError):
            reports.append({"issue": "invalid_log"})
    complete = all("issue" not in r for r in reports)
    return {"complete": complete, "sessions": reports, "total": summarize(selected) if complete else None}
