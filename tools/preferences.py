"""Opt-in personal preferences. One explicitly selected owner per local SQLite file."""
import argparse
from contextlib import closing, contextmanager
from datetime import date, datetime, timezone
import hashlib
import hmac
import json
from pathlib import Path
import secrets
import sqlite3
import sys

KINDS = ("preference", "decision", "observation", "hypothesis")
RULES = KINDS[:2]
SCHEMA = """
CREATE TABLE profile (
    id INTEGER PRIMARY KEY CHECK(id=1), owner TEXT NOT NULL, salt BLOB NOT NULL,
    allow_evidence INTEGER NOT NULL, paused INTEGER NOT NULL DEFAULT 0
);
CREATE TABLE scopes (scope TEXT PRIMARY KEY, allowed INTEGER NOT NULL DEFAULT 1);
CREATE TABLE entries (
    id INTEGER PRIMARY KEY AUTOINCREMENT, scope TEXT NOT NULL REFERENCES scopes,
    topic TEXT NOT NULL, kind TEXT NOT NULL, body TEXT NOT NULL, source TEXT NOT NULL,
    created TEXT NOT NULL, until_date TEXT,
    replaces INTEGER UNIQUE REFERENCES entries(id),
    state TEXT NOT NULL DEFAULT 'current',
    ended_source TEXT, reason TEXT,
    UNIQUE(scope, topic, source)
);
CREATE TABLE dependencies (
    entry_id INTEGER NOT NULL REFERENCES entries(id) ON DELETE CASCADE,
    basis_id INTEGER NOT NULL REFERENCES entries(id) ON DELETE CASCADE,
    PRIMARY KEY(entry_id, basis_id)
);
CREATE TABLE blocked_sources (digest BLOB PRIMARY KEY);
PRAGMA user_version=1;
"""


def clean(value, size, label):
    value = value.strip()
    if not value or len(value) > size or not value.isprintable():
        raise ValueError(f"{label} must contain 1–{size} printable characters.")
    return value


def scope_of(value):
    return clean(value, 100, "Scope").casefold()


def utcnow():
    return datetime.now(timezone.utc)


def expiry(value):
    if value is None:
        return None
    d = date.fromisoformat(value)
    if d.isoformat() != value or d <= utcnow().date():
        raise ValueError("An expiry date must be a future YYYY-MM-DD (UTC).")
    return value


def confirm(args):
    if not args.confirmed:
        raise ValueError("This operation requires explicit user agreement and --confirmed.")


def initialize(path, args):
    confirm(args)
    allowed = sorted({scope_of(s) for s in args.scope})
    # Exclusive creation; never open or convert a legacy database.
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    with path.open("xb"):
        pass
    with closing(sqlite3.connect(path)) as db, db:
        db.execute("PRAGMA foreign_keys=ON")
        db.executescript(SCHEMA)
        db.execute("INSERT INTO profile VALUES (1,?,?,?,0)",
                   (args.owner, secrets.token_bytes(32), int(args.allow_evidence)))
        db.executemany("INSERT INTO scopes(scope) VALUES (?)", ((s,) for s in allowed))
    return {"status": "initialized", "scopes": allowed, "allow_evidence": args.allow_evidence}


@contextmanager
def connection(path, owner, write=False):
    mode = "rw" if write else "ro"
    if not path.is_file():
        raise ValueError("Profile not initialized. Run init with the owner's explicit agreement.")
    with closing(sqlite3.connect(path.as_uri() + "?mode=" + mode, uri=True)) as db, db:
        db.row_factory = sqlite3.Row
        db.execute("PRAGMA foreign_keys=ON")
        db.execute("BEGIN IMMEDIATE" if write else "BEGIN")
        if db.execute("PRAGMA user_version").fetchone()[0] != 1:
            raise ValueError("Unsupported profile format. No data loaded.")
        info = db.execute("SELECT owner,salt,allow_evidence,paused FROM profile WHERE id=1").fetchone()
        if info is None or info["owner"] != owner:
            raise ValueError("The selected owner does not match this profile. No data loaded.")
        if write:
            if db.execute("PRAGMA journal_mode").fetchone()[0].lower() != "delete":
                raise ValueError("Close other clients and use SQLite DELETE journal mode for profile writes.")
            db.execute("PRAGMA secure_delete=ON")
        yield db, info


def scope_access(db, scope, review=False):
    row = db.execute("SELECT allowed FROM scopes WHERE scope=?", (scope,)).fetchone()
    if not row or (not review and not row["allowed"]):
        raise ValueError("Scope is not authorized for this profile.")


def require_running(info):
    if info["paused"]:
        raise ValueError("Personalization is paused; the owner may review, forget or resume.")


def digest(info, source):
    return hmac.digest(info["salt"], source.encode("utf-8"), hashlib.sha256)


def check_source(db, info, source):
    source = clean(source, 200, "Original source ID")
    if db.execute("SELECT 1 FROM blocked_sources WHERE digest=?", (digest(info, source),)).fetchone():
        raise ValueError("This original source was forgotten. Reuse is blocked.")
    return source


def selected_entries(db, scope=None, review=False):
    if scope is None:
        query, params = "SELECT * FROM entries ORDER BY id", ()
    else:
        scope_access(db, scope, review)
        query, params = "SELECT * FROM entries WHERE scope IN (?, 'global') ORDER BY id", (scope,)
    disabled = {r[0] for r in db.execute("SELECT scope FROM scopes WHERE allowed=0")}
    if not review and scope is not None and "global" in disabled:
        query = "SELECT * FROM entries WHERE scope=? ORDER BY id"
    rows = [dict(row) for row in db.execute(query, params)]
    # Dependencies can only target the same scope or global; do not load another project's text.
    ids = {row["id"]: row for row in rows}
    query = "SELECT d.entry_id,d.basis_id FROM dependencies d JOIN entries e ON e.id=d.entry_id"
    if scope is not None and not review and "global" in disabled:
        query += " WHERE e.scope=?"
    elif scope is not None:
        query += " WHERE e.scope IN (?, 'global')"
    for row in rows:
        row["based_on"] = []
    for edge in db.execute(query, params):
        if edge["entry_id"] in ids:
            ids[edge["entry_id"]]["based_on"].append(edge["basis_id"])
    # Edges always point backwards. Evaluate from oldest to newest without recursion.
    today = utcnow().date().isoformat()
    for row in rows:
        state = row["state"]
        if state == "current":
            if row["scope"] in disabled:
                state = "scope_disabled"
            elif row["until_date"] and row["until_date"] <= today:
                state = "expired"
            elif any(ids.get(n, {}).get("status") != "current" for n in row["based_on"]):
                state = "invalidated"
        row["status"] = state
    return rows


def review(db, info, args):
    if args.action == "show":
        require_running(info)
    rows = selected_entries(db, args.scope, args.action == "review")
    if args.action == "show":
        rows = [r for r in rows if r["kind"] in RULES and r["status"] == "current"]
        local_keys = {r["topic"] for r in rows if r["scope"] == args.scope}
        rows = [r for r in rows if r["scope"] != "global" or args.scope == "global"
                or r["topic"] not in local_keys]
    # Filter only after resolving applicable overrides.
    if args.key:
        rows = [r for r in rows if r["topic"] == scope_of(args.key)]
    if args.action == "show":
        rows.sort(key=lambda r: (r["scope"] == "global", -r["id"]))
        return {"entries": rows[:args.limit], "more": len(rows) > args.limit}
    return {"paused": bool(info["paused"]), "entries": rows}


def find_entry(db, entry_id, review=False):
    row = db.execute("SELECT scope FROM entries WHERE id=?", (entry_id,)).fetchone()
    if row is None:
        raise ValueError("No entry with this ID.")
    scope_access(db, row["scope"], review)
    return dict(db.execute("SELECT * FROM entries WHERE id=?", (entry_id,)).fetchone())


def validate_bases(rows, scope, bases, replaces):
    by_id = {r["id"]: r for r in rows}
    for ref in bases:
        obj = by_id.get(ref)
        if ref == replaces or not obj or obj["status"] != "current":
            raise ValueError("An evidence dependency must be an existing active earlier entry.")
        if obj["scope"] not in (scope, "global"):
            raise ValueError("A dependency cannot widen the scope of its evidence.")
        # An indirectly dependent basis would become invalid on replacement.
        todo, seen = list(obj["based_on"]), set()
        while todo:
            ref2 = todo.pop()
            if ref2 == replaces:
                raise ValueError("A replacement cannot depend on its own superseded version.")
            if ref2 not in seen:
                seen.add(ref2)
                todo.extend(by_id[ref2]["based_on"])


def write_entry(db, info, args):
    require_running(info)
    source = check_source(db, info, args.source)
    body = clean(args.text, 500, "Text")
    old = None if args.action == "add" else find_entry(db, args.id)
    if old:
        confirm(args)
        scope, topic, kind = (old[k] for k in ("scope", "topic", "kind"))
    else:
        scope, topic, kind = scope_of(args.scope), scope_of(args.key), args.kind
        scope_access(db, scope)
        if kind in RULES:
            confirm(args)
        elif not info["allow_evidence"]:
            raise ValueError("Learning from observations/hypotheses was not authorized.")
    rows = selected_entries(db, scope)
    current = {row["id"]: row for row in rows}
    if old and old["state"] != "current":
        raise ValueError("Entry already changed. Review first.")
    if args.action == "withdraw":
        db.execute("UPDATE entries SET state='withdrawn',ended_source=?,reason=? WHERE id=?",
                   (source, body, old["id"]))
        return {"status": "withdrawn", "id": old["id"]}
    if old and current[old["id"]]["status"] != "current":
        raise ValueError("Entry is no longer applicable. Review and add a fresh decision if intended.")
    until = expiry(args.until) if args.until else (old["until_date"] if old else None)
    if args.based_on is None:
        bases = current[old["id"]]["based_on"] if old else []
    else:
        bases = sorted(set(args.based_on))
    validate_bases(rows, scope, bases, old["id"] if old else None)
    if old is None and kind in RULES and any(
            row["scope"] == scope and row["topic"] == topic and row["kind"] in RULES
            and row["status"] == "current" for row in rows):
        raise ValueError("A current rule already exists for this key. Review and replace it.")
    # Source uniqueness is checked by the database as part of the same transaction.
    new = db.execute(
        """INSERT INTO entries(scope,topic,kind,body,source,created,until_date,replaces)
           VALUES(?,?,?,?,?,?,?,?)""",
        (scope, topic, kind, body, source, utcnow().isoformat(), until, old["id"] if old else None)
    ).lastrowid
    db.executemany("INSERT INTO dependencies VALUES(?,?)", ((new, ref) for ref in bases))
    if old:
        db.execute("UPDATE entries SET state='superseded' WHERE id=?", (old["id"],))
    return {"status": "saved", "id": new}


def forget(db, info, args):
    find_entry(db, args.id, review=True)
    # Work with IDs and canonical source IDs only; do not expose erased text.
    rows = [dict(r) for r in db.execute("SELECT id,source,ended_source,replaces FROM entries")]
    edges = list(db.execute("SELECT entry_id,basis_id FROM dependencies"))
    affected = {args.id}
    while True:
        before = len(affected)
        sources = {r[k] for r in rows if r["id"] in affected
                   for k in ("source", "ended_source") if r[k] is not None}
        for row in rows:
            if row["id"] in affected and row["replaces"] is not None:
                affected.add(row["replaces"])
            if row["replaces"] in affected or row["source"] in sources or row["ended_source"] in sources:
                affected.add(row["id"])
        affected.update(r["entry_id"] for r in edges if r["basis_id"] in affected)
        if before == len(affected):
            break
    if not args.confirmed:
        return {"status": "preview", "affected_ids": sorted(affected)}
    # Refuse WAL or any other journal mode: a completed deletion must not leave managed WAL text.
    if db.execute("PRAGMA journal_mode").fetchone()[0].lower() != "delete":
        raise ValueError("Use a closed profile with SQLite DELETE journal mode before forgetting.")
    db.execute("PRAGMA secure_delete=ON")
    if db.execute("PRAGMA secure_delete").fetchone()[0] != 1:
        raise ValueError("Secure deletion is unavailable.")
    db.executemany("INSERT OR IGNORE INTO blocked_sources VALUES(?)",
                   ((digest(info, s),) for s in sources))
    # Descendants have larger IDs and foreign-key cascades remove their dependency edges.
    for entry_id in sorted(affected, reverse=True):
        db.execute("DELETE FROM entries WHERE id=?", (entry_id,))
    return {"status": "forgotten_in_profile", "affected_ids": sorted(affected)}


def run(args):
    args.owner = clean(args.owner, 100, "Owner ID")
    path = args.db.expanduser().resolve()
    if args.action == "init":
        return initialize(path, args)
    if args.action in ("show", "review"):
        if args.action == "review" and (bool(args.scope) == args.all):
            raise ValueError("Review one scope or explicitly select --all.")
        if args.scope:
            args.scope = scope_of(args.scope)
    write = args.action not in ("show", "review") and not (
        args.action == "forget" and not args.confirmed)
    with connection(path, args.owner, write) as (db, info):
        if args.action in ("show", "review"):
            return review(db, info, args)
        if args.action == "forget":
            return forget(db, info, args)
        if args.action in ("pause", "resume", "allow", "revoke"):
            confirm(args)
            if args.action == "allow":
                db.execute("INSERT INTO scopes(scope) VALUES(?) ON CONFLICT(scope) DO UPDATE SET allowed=1",
                           (scope_of(args.scope),))
            elif args.action == "revoke":
                scope = scope_of(args.scope)
                scope_access(db, scope, review=True)
                db.execute("UPDATE scopes SET allowed=0 WHERE scope=?", (scope,))
            else:
                db.execute("UPDATE profile SET paused=? WHERE id=1", (int(args.action == "pause"),))
            return {"status": args.action}
        return write_entry(db, info, args)


def arguments(argv):
    p = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    p.add_argument("--db", type=Path, required=True, help="Private per-owner database")
    p.add_argument("--owner", required=True, help="Explicit owner ID; not authentication")
    subs = p.add_subparsers(dest="action", required=True)

    def sub(name):
        return subs.add_parser(name, allow_abbrev=False)

    def confirmed(s):
        s.add_argument("--confirmed", action="store_true", help="Explicit owner agreement")

    s = sub("init")
    s.add_argument("--scope", action="append", required=True)
    s.add_argument("--allow-evidence", action="store_true")
    confirmed(s)
    for name in ("allow", "revoke"):
        s = sub(name)
        s.add_argument("scope")
        confirmed(s)
    for name in ("pause", "resume"):
        confirmed(sub(name))
    s = sub("show")
    s.add_argument("scope")
    s.add_argument("--key")
    s.add_argument("--limit", type=int, default=8, choices=range(1,101), metavar="1..100")
    s = sub("review")
    s.add_argument("scope", nargs="?")
    s.add_argument("--all", action="store_true")
    s.add_argument("--key")
    for action in ("add", "replace", "withdraw", "forget"):
        s = sub(action)
        if action == "add":
            s.add_argument("scope")
            s.add_argument("key")
            s.add_argument("kind", choices=KINDS)
        else:
            s.add_argument("id", type=int)
        confirmed(s)
        if action != "forget":
            s.add_argument("text")
            s.add_argument("--source", required=True)
        if action in ("add", "replace"):
            s.add_argument("--until", help="Expiry from YYYY-MM-DD at 00:00 UTC")
            s.add_argument("--based-on", type=int, action="append")
    return p.parse_args(argv)


if __name__ == "__main__":
    try:
        print(json.dumps(run(arguments(sys.argv[1:])), ensure_ascii=False))
    except (OSError, sqlite3.Error, ValueError, OverflowError) as err:
        sys.exit(f"Preferences error. {err}")
