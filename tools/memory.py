"""Optional, local collaboration ledger. Every correction appends an event."""

import argparse
from contextlib import closing
from itertools import islice
from pathlib import Path
import sqlite3
import sys


DEFAULT_DB = Path.home() / ".human-agent" / "memory.sqlite3"
KINDS = ("decision", "preference", "observation", "hypothesis")
RULES = {"decision", "preference"}
EMPTY = "No entries."

# Keep the v0.1 schema so existing ledgers can be opened in place with --db.
SCHEMA = """
CREATE TABLE IF NOT EXISTS events (
    id INTEGER PRIMARY KEY,
    time TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now')),
    scope TEXT NOT NULL, topic TEXT NOT NULL, kind TEXT NOT NULL,
    body TEXT NOT NULL, source TEXT NOT NULL,
    prev INTEGER UNIQUE REFERENCES events(id), withdrawn INTEGER NOT NULL,
    UNIQUE (scope, topic, source)
)
"""
ACTIVE = """
WITH active AS (
    SELECT * FROM events e WHERE e.withdrawn = 0
    AND NOT EXISTS (SELECT 1 FROM events n WHERE n.prev = e.id)
)
SELECT * FROM active e
"""


def clean(value, size, label):
    value = value.strip()
    if not value or len(value) > size or not value.isprintable():
        raise ValueError(f"{label} must contain 1 to {size} printable characters on one line.")
    return value


def require_confirmation(kind, confirmed):
    if kind in RULES and not confirmed:
        raise ValueError("Decisions and preferences require explicit user agreement and --confirmed.")


def record(db, args):
    # Serialize the current-version check and append, including across CLI processes.
    db.execute("BEGIN IMMEDIATE")
    db.execute(SCHEMA)
    if args.action == "add":
        scope, topic, kind = args.scope, args.key, args.kind
        prev = None
    else:
        prev = args.id
        old = db.execute("SELECT * FROM events WHERE id = ?", (prev,)).fetchone()
        if not old or old["withdrawn"]:
            raise ValueError("No such entry to change.")
        scope, topic, kind = old["scope"], old["topic"], old["kind"]
        require_confirmation(kind, args.confirmed)

    withdrawn = int(args.action == "withdraw")
    duplicate = db.execute(
        "SELECT * FROM events WHERE scope = ? AND topic = ? AND source = ?",
        (scope, topic, args.source),
    ).fetchone()
    # A retry remains a no-op even if a later event has superseded this one.
    if duplicate:
        prior = tuple(duplicate[k] for k in ("kind", "body", "prev", "withdrawn"))
        if (kind, args.text, prev, withdrawn) == prior:
            return f"Entry #{duplicate['id']} already exists. No changes."
        raise ValueError("This source already has a different entry for this key. Check history.")

    if prev is not None:
        if not db.execute(ACTIVE + " WHERE id = ?", (prev,)).fetchone():
            raise ValueError("This entry has already changed. Check history.")
    elif kind in RULES:
        existing = db.execute(
            ACTIVE + " WHERE scope = ? AND topic = ? AND kind IN ('decision','preference')",
            (scope, topic),
        ).fetchone()
        if existing:
            raise ValueError(f"Review active entry #{existing['id']} before using replace.")

    entry = db.execute(
        "INSERT INTO events(scope,topic,kind,body,source,prev,withdrawn) VALUES (?,?,?,?,?,?,?)",
        (scope, topic, kind, args.text, args.source, prev, withdrawn),
    )
    return f"Saved entry #{entry.lastrowid}."


def read(db, args):
    if not db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='events'").fetchone():
        return
    if args.action == "history":
        rows = db.execute(
            "SELECT * FROM events WHERE scope IN ('global', ?) AND topic = ? ORDER BY id",
            (args.scope, args.key),
        )
        match = None
    else:
        # Resolve local overrides before filtering text, even when only the global rule matches.
        query = ACTIVE + """
            WHERE scope IN ('global', :scope)
              AND (kind IN ('decision','preference') OR :evidence)
              AND (:key IS NULL OR topic = :key)
              AND (scope != 'global' OR :scope = 'global'
                   OR kind IN ('hypothesis','observation')
                   OR NOT EXISTS (
                       SELECT 1 FROM active p WHERE p.scope = :scope
                       AND p.topic = e.topic AND p.kind IN ('decision','preference')
                   ))
            ORDER BY kind IN ('decision','preference') DESC, scope != 'global' DESC, id DESC
        """
        rows = db.execute(query, {"scope": args.scope, "key": args.key, "evidence": args.evidence})
        match = args.match.casefold() if args.match else None
    for row in rows:
        if match and match not in f"{row['topic']} {row['body']}".casefold():
            continue
        change = ""
        if row["prev"] is not None:
            verb = "withdraws" if row["withdrawn"] else "replaces"
            change = f"{verb} #{row['prev']} | "
        yield (
            f"#{row['id']} | {row['scope']}/{row['topic']} | {row['kind']} | "
            f"{change}{row['body']} | {row['source']} | {row['time']}"
        )


def run(args):
    if hasattr(args, "scope"):
        args.scope = clean(args.scope, 100, "Scope").casefold()
        if args.key is not None:
            args.key = clean(args.key, 100, "Key").casefold()
    path = args.db.expanduser().resolve()
    if args.action in ("show", "history"):
        if not path.exists():
            return EMPTY
        with closing(sqlite3.connect(path.as_uri() + "?mode=ro", uri=True)) as db:
            db.row_factory = sqlite3.Row
            lines = read(db, args)
            if args.action == "history":
                return "\n".join(lines) or EMPTY
            page = list(islice(lines, args.limit + 1))
            if len(page) > args.limit:
                page[-1] = "More entries available. Narrow the search with --key or --match."
            return "\n".join(page) or EMPTY

    args.text = clean(args.text, 500, "Text")
    args.source = clean(args.source, 200, "Source")
    if args.action == "add":
        require_confirmation(args.kind, args.confirmed)
        path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    elif not path.exists():
        raise ValueError("No such entry to change.")
    with closing(sqlite3.connect(path)) as db, db:
        db.row_factory = sqlite3.Row
        db.execute("PRAGMA foreign_keys = ON")
        return record(db, args)


def arguments(argv):
    parser = argparse.ArgumentParser(
        description="Keep a private, local record of collaboration choices.",
        allow_abbrev=False,
    )
    parser.add_argument("--db", type=Path, default=DEFAULT_DB,
                        help="SQLite file (default ~/.human-agent/memory.sqlite3)")
    actions = parser.add_subparsers(dest="action", required=True)
    for action, description in (
        ("show", "Show current rules for a project, including applicable global rules"),
        ("history", "Show all changes for one key, including global entries and withdrawals"),
        ("add", "Record a rule or a piece of evidence"),
        ("replace", "Revise an active entry while keeping its scope, key and kind"),
        ("withdraw", "Retire an active entry and record the reason"),
    ):
        sub = actions.add_parser(action, help=description, description=description, allow_abbrev=False)
        if action in ("add", "show", "history"):
            sub.add_argument("scope", help="Project name or global")
            sub.add_argument("--key" if action == "show" else "key", help="Stable topic key")
        else:
            sub.add_argument("id", type=int, help="Active entry number")
        if action == "show":
            sub.add_argument("--limit", type=int, default=8, help="Return 1 to 100 entries (default 8)")
            sub.add_argument("--match", help="Find a substring in the key or text")
            sub.add_argument("--evidence", action="store_true", help="Include observations and hypotheses")
        if action == "add":
            sub.add_argument("kind", choices=KINDS)
        if action in ("add", "replace", "withdraw"):
            sub.add_argument("text", help="Brief statement or withdrawal reason without sensitive data")
            sub.add_argument("--source", required=True, help="Stable identifier for the original source and version")
            sub.add_argument("--confirmed", action="store_true",
                             help="Use only when the user explicitly agreed to this decision or preference")
    args = parser.parse_args(argv)
    if args.action == "show" and not 1 <= args.limit <= 100:
        parser.error("--limit must be between 1 and 100")
    return args


if __name__ == "__main__":
    try:
        print(run(arguments(sys.argv[1:])))
    except (OSError, sqlite3.Error, ValueError, OverflowError) as error:
        sys.exit(f"Local ledger error. {error}")
