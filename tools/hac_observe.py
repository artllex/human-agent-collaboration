"""HAC 0.4. Read one explicit JSONL stream on stdin. No discovery, logging or replay.

preview [ID] / micro [ID]  Ordered answers, identified by local aliases only.
    Optional session, turn, version, user_id. Set authorized=false when access
    is lost. The caller must check current access before providing any rows.
    actions: [{method, operation, status, evidence, count?, run?}]. A method's
    technical steps share one run. Legacy strings carry no proof of success.
    clock: wall (send to result), tool (elapsed), ui (displayed). Times in ms.
    complete=true asserts full token coverage by the chosen turn counter, or by
    disjoint=true attempts [{id, agent?, usage, source?}] including retries.
usage                       Exactly one completed Codex CLI turn, counters only.
compare                     Start with a kind=plan row. Declare experiment, setup,
    task, model, settings, cache, criterion, feature, baseline (active flags in A).
    setup covers inputs, data, access, memory and other fixed conditions.
    Each answer declares experiment, setup, pair, arm, order (1/2), active, ok.
    task_total optionally gives independent cumulative counters through corrections,
    with its own ok, interventions, clock, ms, usage and complete.
"""
import argparse
from collections import Counter
import json
from statistics import median
import sys
from typing import NamedTuple


METHODS = {
    "engineering": ("projektowanie i wykonanie", "engineering"),
    "refactoring": ("refaktoryzacja", "refactoring"),
    "audit": ("audyt", "audit"),
    "verification": ("weryfikacja", "verification"),
    "concept-development": ("rozwój koncepcji", "concept development"),
    "decision-support": ("wsparcie decyzji", "decision support"),
    "agent-consultation": ("konsultacja", "agent consultation"),
    "learning": ("nauka", "learning"),
    "context-recovery": ("odzyskanie kontekstu", "context recovery"),
    "knowledge-capture": ("utrwalanie ustaleń", "knowledge capture"),
    "collaboration-learning": ("uczenie się współpracy", "working preferences"),
    "conversation-coordination": ("koordynacja rozmów", "conversation coordination"),
    "observation": ("obserwacja", "observation"),
}
OPERATIONS = {
    "find": ("wyszukanie karty", "card search"),
    "read": ("odczyt karty", "card read"),
    "write": ("zapis", "write"),
    "verify": ("weryfikacja", "verification"),
    "recover": ("odtworzenie kontekstu", "context recovery"),
    "consult": ("konsultacja", "consultation"),
    "profile": ("zastosowanie preferencji", "applying preferences"),
    "test": ("test", "test"),
    "review": ("przegląd", "review"),
    "report": ("raport", "report"),
}
OUTCOMES = {
    "rejected": ("odrzucono", "rejected"),
    "failed": ("niepowodzenie", "failed"),
    "interrupted": ("przerwano", "interrupted"),
    "unknown": ("wynik nieznany", "outcome unknown"),
    "success": ("potwierdzony skutek", "confirmed effect"),
}
EVIDENCE = {
    "observed": ("zaobserwowana próba", "observed attempt"),
    "reconstructed": ("rekonstrukcja z rozmowy", "conversation reconstruction"),
    "confirmed": ("potwierdzenie", "confirmation"),
    "unknown": ("brak potwierdzenia", "unverified"),
}
CLOCKS = {
    "ui": ("przetwarzanie wg interfejsu", "UI processing"),
    "tool": ("czas narzędzi", "tool time"),
    "wall": ("czas od wysłania do wyniku", "send to result"),
}
SOURCES = {"codex-cli", "codex-meter", "hook", "provider", "manual"}
NO_DATA = ("HAC · brak danych", "HAC · no data")


def label(lang, pl, en):
    return {"pl": pl, "en": en}[lang]


def count(value):
    if type(value) is not int or value < 0:
        raise ValueError("Invalid count")
    return value


def alias(value):
    """Match opaque local references exactly, never by title, text or timestamp."""
    if type(value) not in (str, int) or not str(value).strip():
        raise ValueError("Missing or invalid identifier")
    return str(value)


def unique_object(items):
    obj = dict(items)
    if len(obj) != len(items):
        raise ValueError("Duplicate JSON key")
    return obj


def rows(stream):
    for index, line in enumerate(stream):
        if index == 0:
            line = line.removeprefix("\ufeff")
        if line.strip():
            obj = json.loads(line, object_pairs_hook=unique_object)
            if not isinstance(obj, dict):
                raise ValueError("Expected a JSON object")
            yield obj


def usage(data):
    if not isinstance(data, dict):
        raise ValueError("Missing token counters")
    result = {k: count(data.get(k)) for k in ("input_tokens", "output_tokens")}
    for part, parent in [("cached_input_tokens", "input_tokens"),
                         ("reasoning_output_tokens", "output_tokens")]:
        if data.get(part) is not None:
            result[part] = count(data[part])
            if result[part] > result[parent]:
                raise ValueError("Component exceeds total")
    return result


def codex_turn(stream):
    """Emit only counters. Reject failed, partial or multiple turns."""
    result = None
    started = False
    for event in rows(stream):
        kind = event.get("type")
        if not isinstance(kind, str):
            raise ValueError("Invalid event")
        if kind == "turn.started":
            if started or result is not None:
                raise ValueError("Expected a single turn")
            started = True
            turn_id = event.get("turn_id")
        elif kind == "turn.completed":
            if (not started or event.get("status", "completed") != "completed"
                    or (turn_id is not None and event.get("turn_id", turn_id) != turn_id)):
                raise ValueError("Ambiguous turn")
            result = usage(event.get("usage"))
            started = False
        elif kind == "error" or kind.startswith("turn.") or (
                kind == "thread.started" and (started or result is not None)):
            raise ValueError("Incomplete turn")
    if result is None:
        raise ValueError("Missing completed turn")
    return result


def select_answer(records, message=None, *, user=None, session=None, version=None):
    """An explicit reply or user reference takes priority over stream order."""
    if message is not None and user is not None:
        raise ValueError("Select exactly one reference")
    key, target = ("user_id", user) if user is not None else ("id", message)
    answers = []
    for r in records:
        if r.get("kind", "answer") != "answer":
            continue
        if session is not None and (r.get("session") is None or alias(r["session"]) != alias(session)):
            continue
        answers.append(r)
    if not answers:
        return None
    if target is not None:
        candidates = [r for r in answers if r.get(key) is not None and alias(r[key]) == alias(target)]
    else:
        if len({r.get("session") for r in answers}) > 1:
            raise ValueError("Select one session")
        last = answers[-1]
        # An edited reply or fork is not resolved by its position in the file.
        alias(last.get("id"))
        candidates = [r for r in answers if any(
            last.get(k) is not None and r.get(k) is not None and alias(r[k]) == alias(last[k])
            for k in ("id", "user_id", "turn"))]
    if version is not None:
        candidates = [r for r in candidates if r.get("version") is not None
                      and alias(r["version"]) == alias(version)]
    if not candidates:
        return None
    if len(candidates) != 1:
        raise ValueError("Select one answer version")
    selected = candidates[0]
    alias(selected.get("id"))
    if selected.get("turn") is not None:
        # Two aliases cannot safely claim the same unversioned measurement.
        same = [r for r in answers if r.get("turn") is not None
                and alias(r["turn"]) == alias(selected["turn"])
                and r.get("session") == selected.get("session")]
        if len(same) > 1 and (any(r.get("version") is None for r in same)
                              or len({alias(r["version"]) for r in same}) != len(same)):
            raise ValueError("Conflicting reply references")
    return selected


def accessible(row):
    return bool(row) and row.get("authorized", True) is True and row.get("kind", "answer") == "answer"


def describe(row, lang, detail):
    """Only allowlisted labels can reach the output. Do not infer a method from a tool."""
    groups = {}
    actions = row.get("actions", [])
    if not isinstance(actions, list):
        raise ValueError("Expected action list")
    for index, value in enumerate(actions):
        legacy = isinstance(value, str)
        if legacy:
            value = {"method" if value in METHODS else "operation": value}
            if len(actions) == 1 and row.get("status") in ("rejected", "failed", "interrupted"):
                value["status"] = row["status"]
        if not isinstance(value, dict):
            raise ValueError("Invalid action")
        method, op = value.get("method"), value.get("operation")
        evidence = value.get("evidence", "unknown")
        if value.get("authorized", True) is not True or evidence == "none" or (method is None and op is None):
            continue
        if evidence not in EVIDENCE:
            evidence = "unknown"
        status = value.get("status", "unknown")
        if status not in OUTCOMES or (status == "success" and (
                evidence != "confirmed" or (method is not None and method not in METHODS)
                or (op is not None and op not in OPERATIONS))):
            status = "unknown"
        if status not in ("failed", "rejected", "interrupted") and (
                value.get("ok") is False or (legacy and len(actions) == 1 and row.get("ok") is False)):
            status = "failed"
        name = label(lang, *METHODS.get(method, ("nieznana metoda", "unknown method")))
        operation = label(lang, *OPERATIONS.get(op, ("nieznana operacja", "unknown operation")))
        if method is None:
            name = operation
        elif op is not None and (detail or status in ("failed", "rejected", "interrupted")):
            name += " / " + operation
        if detail or status in ("failed", "rejected", "interrupted") or (
                op == "write" and status != "success"):
            name += " — " + label(lang, *OUTCOMES[status])
        if evidence == "reconstructed" or (detail and evidence != "confirmed"):
            name += " (" + label(lang, *EVIDENCE[evidence]) + ")"

        # Distinct technical operations do not imply repeated uses of a method.
        runs = groups.setdefault(name, {})
        run = alias(value["run"]) if "run" in value else (index if legacy or not method else None)
        n = value.get("count", 1)
        if n is not None and count(n) == 0:
            raise ValueError("Expected a positive repetition count")
        if run in runs and runs[run] != n:
            raise ValueError("Conflicting repetition counts")
        runs[run] = n
    for name, runs in groups.items():
        n = sum(runs.values()) if None not in runs.values() else None
        yield name + (f" ×{n}" if n and n > 1 else "")


def preview(row, enabled=False, lang="pl"):
    if not enabled or not accessible(row):
        return ""
    items = list(describe(row, lang, False))
    return "HAC · " + " · ".join(items) if items else ""


class Measurement(NamedTuple):
    counters: dict | None
    complete: bool
    source: str | None


def measurement(row, scope="turn"):
    """Choose one aggregate or deduplicate explicitly disjoint attempts, never both."""
    if row.get("authorized", True) is not True:
        return Measurement(None, False, None)
    source = row.get("source")
    linked = scope == "turn" and ("session" in row or "turn" in row
                                  or source in ("codex-cli", "codex-meter", "hook"))
    complete = (row.get("complete") is True and row.get("status", "completed") == "completed"
                and row.get("scope", "turn") == scope and row.get("id") is not None
                and (not linked or (row.get("session") is not None and row.get("turn") is not None)))
    if complete:
        alias(row["id"])
        if linked:
            alias(row["session"])
            alias(row["turn"])
    if source not in SOURCES:
        source = None
    if row.get("usage") is not None:
        return Measurement(usage(row["usage"]), complete and source is not None, source)
    attempts = row.get("attempts", [])
    if not isinstance(attempts, list):
        raise ValueError("Expected attempt list")
    seen = {}
    for attempt in attempts:
        if not isinstance(attempt, dict):
            raise ValueError("Invalid attempt")
        if attempt.get("authorized", True) is not True:
            return Measurement(None, False, None)
        if any(k in attempt and attempt[k] != row.get(k) for k in ("session", "turn", "version")):
            raise ValueError("Unrelated attempt")
        key = (alias(attempt["agent"]) if "agent" in attempt else None, alias(attempt.get("id")))
        counters = usage(attempt["usage"]) if attempt.get("usage") is not None else None
        reading = (counters, attempt.get("source", source))
        if key in seen and seen[key] != reading:
            raise ValueError("Conflicting counters")
        seen[key] = reading
        if counters is None or attempt.get("complete", True) is not True:
            complete = False
    if len(seen) > 1 and row.get("disjoint") is not True:
        return Measurement(None, False, None)
    readings = [u for u, _ in seen.values() if u is not None]
    if not readings:
        return Measurement(None, False, source)
    sources = {s for _, s in seen.values()}
    source = sources.pop() if len(sources) == 1 else None
    if source not in SOURCES:
        source = None
    totals = {k: sum(u[k] for u in readings) for k in readings[0] if all(k in u for u in readings)}
    return Measurement(totals, complete and source is not None and row.get("disjoint") is True, source)


def total(row):
    u = measurement(row).counters
    return None if u is None else u["input_tokens"] + u["output_tokens"]


def micro(row, lang="pl"):
    if not accessible(row):
        return label(lang, *NO_DATA)
    parts = ["HAC", *describe(row, lang, True)]
    if len(parts) == 1:
        parts.append(label(lang, "brak danych o metodach", "no evidence of methods"))
    status = row.get("status", "completed")
    if status != "completed":
        code = status if status in ("failed", "rejected", "interrupted") else "unknown"
        parts.append(label(lang, *OUTCOMES[code]))
    elif row.get("ok") is False:
        parts.append(label(lang, "niespełnione kryterium odpowiedzi", "answer criterion not met"))
    clock = row.get("clock")
    if row.get("ms") is not None and clock in CLOCKS:
        clock_label = label(lang, *CLOCKS[clock])
        if row.get("time_complete", True) is not True or status != "completed":
            if clock == "wall":
                clock_label = label(lang, "czas od wysłania", "time since send")
            clock_label += label(lang, " (niepełny)", " (partial)")
        parts.append(f'{clock_label} {count(row["ms"])} ms')
    else:
        parts.append(label(lang, "czas niezmierzony", "time unmeasured"))
    if row.get("user_ms") is not None:
        parts.append(label(lang, "oczekiwanie na użytkownika", "waiting for user")
                     + f' {count(row["user_ms"])} ms')
    u, complete, source = measurement(row)
    if u is None:
        parts.append(label(lang, "tokeny niezmierzone", "tokens unmeasured"))
    else:
        scope = (label(lang, "pełna odpowiedź", "full answer") if complete else
                 label(lang, "tylko zarejestrowany zakres", "recorded scope only"))
        n = u["input_tokens"] + u["output_tokens"]
        parts.append(f'{n} {label(lang, "tokenów", "tokens")} ({scope}, '
                     f'{label(lang, "wejście", "input")} {u["input_tokens"]}, '
                     f'cache {u.get("cached_input_tokens", "?")}, '
                     f'{label(lang, "wyjście", "output")} {u["output_tokens"]}, '
                     f'{label(lang, "rozumowanie", "reasoning")} {u.get("reasoning_output_tokens", "?")})')
    if source in SOURCES:
        parts.append(source)
    return " · ".join(parts)


CONDITIONS = ("experiment", "setup", "task", "model", "settings", "cache", "criterion")


def flags(items):
    if not isinstance(items, list) or not all(isinstance(s, str) and s.strip() for s in items):
        raise ValueError("Expected feature flags")
    if len(set(items)) != len(items):
        raise ValueError("Duplicate feature")
    return set(items)


def pair_issue(pair, plan, variants):
    if len(pair) != 2:
        return "missing_arm"
    order = [r.get("order") for r in pair.values()]
    if not all(type(n) is int for n in order) or set(order) != {1, 2}:
        return "order"
    for arm, r in pair.items():
        if not {"experiment", "setup"} <= r.keys() or any(
                k in r and r[k] != plan[k] for k in CONDITIONS):
            return "conditions"
        active = r.get("active")
        if active is None and plan.get("active_from_actions") is True:
            active = r.get("actions")
        if active is None or flags(active) != variants[arm]:
            return "variants"
    return None


def task_metrics(row):
    """Cumulative costs are supplied independently, never extrapolated from one answer."""
    data = row.get("task_total")
    if data is None:
        return {}
    if not isinstance(data, dict) or data.get("authorized", True) is not True:
        raise ValueError("Invalid task total")
    result = dict(data, id=row["id"], scope="task", order=row.get("order"))
    result.setdefault("source", row.get("source"))
    if row.get("clock") == data.get("clock") and None not in (row.get("ms"), data.get("ms")):
        if count(data["ms"]) < count(row["ms"]):
            raise ValueError("Task duration below response duration")
    first, cumulative = total(row), total(result)
    if first is not None and cumulative is not None and cumulative < first:
        raise ValueError("Task usage below response usage")
    return result


def summarize(pairs, plan, task=False):
    """Keep per-metric coverage, exclusions and descriptive statistics separate."""
    metrics = ["ms", "tokens"] + (["interventions"] if task else [])
    orders = {k: Counter() for k in metrics}
    quality = {arm: Counter(attempts=0, correct=0, unknown=0, out_of_plan=0) for arm in "AB"}
    omitted = Counter()
    result = {k: [] for k in metrics}
    result.update(pairs=len(pairs), eligible=0, omitted=omitted, quality=quality)
    if task:
        pairs = [({arm: task_metrics(r) for arm, r in pair.items()}, issue) for pair, issue in pairs]
    clocks = {r.get("clock") for pair, issue in pairs if not issue for r in pair.values()
              if r.get("ms") is not None}
    clock = plan.get("task_clock" if task else "clock") or (clocks.pop() if len(clocks) == 1 else None)
    result["clock"] = clock if clock in ("wall", "tool") else None

    for samples, issue in pairs:
        for arm, r in samples.items():
            counts = quality[arm]
            counts["attempts"] += 1
            if issue in ("conditions", "variants"):
                counts["out_of_plan"] += 1
                continue
            counts["correct"] += int(r.get("ok") is True and r.get("status", "completed") == "completed")
            counts["unknown"] += int(type(r.get("ok")) is not bool)
        if not issue and any(r.get("status", "completed") != "completed" for r in samples.values()):
            issue = "unfinished"
        if not issue and any(r.get("ok") is not True for r in samples.values()):
            issue = "unverified_or_incorrect"
        if issue:
            omitted[issue] += 1
            continue
        result["eligible"] += 1
        order = "AB" if samples["A"]["order"] == 1 else "BA"
        a, b = samples["A"], samples["B"]
        if result["clock"] and all(r.get("clock") == clock and r.get("ms") is not None
                                   and r.get("time_complete", True) is True for r in (a, b)):
            result["ms"].append(count(b["ms"]) - count(a["ms"]))
            orders["ms"][order] += 1
        scope = "task" if task else "turn"
        ua, ub = measurement(a, scope), measurement(b, scope)
        if ua.complete and ub.complete and ua.source == ub.source:
            result["tokens"].append(sum(ub.counters[k] - ua.counters[k]
                                        for k in ("input_tokens", "output_tokens")))
            orders["tokens"][order] += 1
        if task and all(r.get("interventions") is not None for r in (a, b)):
            result["interventions"].append(count(b["interventions"]) - count(a["interventions"]))
            orders["interventions"][order] += 1
    for counts in quality.values():
        n = counts["attempts"] - counts["unknown"] - counts["out_of_plan"]
        counts["correct_rate"] = counts["correct"] / n if n else None
    for k in metrics:
        vals = result[k]
        result["orders_" + k] = orders[k]
        result["n_" + k] = len(vals)
        result["median_" + k] = median(vals) if vals else None
        result["range_" + k] = [min(vals), max(vals)] if vals else None
        if not vals:
            state = "unmeasured"
        elif min(vals) < 0 < max(vals):
            state = "mixed_signs"
        elif len(orders[k]) < 2:
            state = "single_order"
        elif any(plan[field].strip().lower() == "unknown" for field in CONDITIONS):
            state = "unknown_conditions"
        else:
            state = "consistent"
        result["state_" + k] = state
    return result


def compare(records, plan=None):
    """Compare one declared change. Actions caused by a feature are part of its cost."""
    records = iter(records)
    if plan is None:
        plan = next(records, {})
        if plan.get("kind") != "plan":
            raise ValueError("Comparison plan required")
    if not all(isinstance(plan.get(k), str) and plan[k].strip() for k in CONDITIONS + ("feature",)):
        raise ValueError("Incomplete comparison plan")
    base = flags(plan.get("baseline"))
    if plan["feature"] in base:
        raise ValueError("Feature already active")
    variants = {"A": base, "B": base | {plan["feature"]}}
    pairs, seen, turns = {}, set(), set()
    for r in records:
        if not accessible(r) or r.get("arm") not in ("A", "B"):
            raise ValueError("Invalid answer")
        key = alias(r.get("id"))
        if key in seen:
            raise ValueError("Duplicate answer")
        seen.add(key)
        if "session" in r or "turn" in r:
            ref = (alias(r.get("session")), alias(r.get("turn")))
            if ref in turns:
                raise ValueError("Duplicate turn")
            turns.add(ref)
        pair = pairs.setdefault(alias(r.get("pair")), {})
        if r["arm"] in pair:
            raise ValueError("Duplicate arm")
        pair[r["arm"]] = r
    grouped = [(pair, pair_issue(pair, plan, variants)) for pair in pairs.values()]
    result = summarize(grouped, plan)
    if any("task_total" in r for pair in pairs.values() for r in pair.values()):
        result["task_total"] = summarize(grouped, plan, task=True)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("command", choices=["usage", "preview", "micro", "compare"])
    parser.add_argument("message", nargs="?")
    parser.add_argument("--lang", choices=("pl", "en"), default="pl")
    parser.add_argument("--user", help="user message ID / ID wiadomości użytkownika")
    parser.add_argument("--session", help="session ID / ID sesji")
    parser.add_argument("--version", help="reply version / wersja odpowiedzi")
    args = parser.parse_args()
    try:
        if args.command in ("usage", "compare"):
            if any(x is not None for x in (args.message, args.session, args.user, args.version)):
                raise ValueError("Unexpected selector")
            result = codex_turn(sys.stdin) if args.command == "usage" else compare(rows(sys.stdin))
            print(json.dumps(result))
            return
        selected = select_answer(rows(sys.stdin), args.message, user=args.user,
                                 session=args.session, version=args.version)
        result = micro(selected, args.lang) if args.command == "micro" else preview(selected, True, args.lang)
        if result:
            print(result)
    except (ValueError, KeyError, TypeError, RecursionError, OverflowError):
        sys.exit(label(args.lang, "Sprawdź dane wejściowe lub wskaż jednoznacznie wersję odpowiedzi.",
                       "Check the input or select an unambiguous answer version."))


if __name__ == "__main__":
    if not sys.stdin.isatty():
        sys.stdin.reconfigure(encoding="utf-8")
    if not sys.stdout.isatty():
        sys.stdout.reconfigure(encoding="utf-8")
    main()
