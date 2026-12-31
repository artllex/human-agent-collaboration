"""Maintain one local HAC Markdown card in a private directory per access scope.

Use the approved path and project code. They identify the card but grant no access.
All writers must use this tool on the same local filesystem. No background sync.
"""
import argparse
from datetime import date
import hashlib
import html
import os
from pathlib import Path
import re
import sys
import tempfile


ROLES = ("archivist", "main", "walkthrough", "maintenance", "research")
KINDS = ("proposal", "decision", "implementation", "verification", "report", "gap", "correction")
MAP = ("id", "initiative", "role", "thread", "basis", "checked", "source", "open", "previous")
RECORD = ("id", "initiative", "kind", "date", "checked", "source", "text", "corrects", "remains")
NONE = "-"


def check(condition, message):
    if not condition:
        raise ValueError(message)


def identifier(value):
    check(re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]*", value), "Invalid project or entry ID.")


def insert(rows, entry):
    """Replay the same rules on read and on append. IDs span both sections."""
    identifier(entry["id"])
    for value in entry.values():
        check(value and value == value.strip() and value.isprintable(), "Use nonempty, single-line fields.")
    for key in ("date", "checked"):
        value = entry.get(key, "unknown")
        if value != "unknown":
            check(re.fullmatch(r"\d{4}-\d{2}-\d{2}", value), "Use YYYY-MM-DD or unknown.")
            date.fromisoformat(value)
    if entry["id"] in rows:
        check(rows[entry["id"]] == entry, "Entry ID conflict. Compare the original with the proposed change.")
        return False
    scope = entry["initiative"]
    check(scope != NONE and entry["source"] != NONE, "Supply the initiative and source.")
    if "role" in entry:
        role = entry["role"]
        check(role in ROLES and entry["basis"] in ("owner", "inferred"), "Invalid role or basis.")
        check((role == "archivist") == (scope == "@project"), "Use @project only for the archivist role.")
        check(entry["thread"] != NONE and not re.search(r"\s", entry["thread"]), "Supply a stable thread ID.")
        current = next((r["thread"] for r in reversed(rows.values())
                        if r.get("role") == role and r["initiative"] == scope and r["basis"] == "owner"), NONE)
        if current == NONE:
            check(entry["previous"] == NONE, "No confirmed predecessor for this role.")
        else:
            check(entry["basis"] == "owner", "An inference cannot replace a confirmed role.")
            previous = current if entry["thread"] != current else NONE
            check(entry["previous"] == previous, "For a handover, supply the current thread as --previous.")
    else:
        check(entry["kind"] in KINDS and entry["text"] != NONE, "Invalid record kind or text.")
        if entry["kind"] == "correction":
            target = rows.get(entry["corrects"])
            check(target and "kind" in target and target["initiative"] == scope,
                  "Use --corrects with an earlier record ID in this initiative.")
            check(entry["remains"] != NONE, "State what still holds with --remains.")
        else:
            check(entry["corrects"] == entry["remains"] == NONE, "Only corrections can revise a record.")
    rows[entry["id"]] = entry
    return True


def line(cells):
    # Keep pipes, raw HTML and Markdown links in free text from changing the table.
    def escape(value):
        return (html.escape(value, quote=False).replace("|", "&#124;")
                .replace("[", "&#91;").replace("\\", "&#92;"))
    return "| " + " | ".join(map(escape, cells)) + " |\n"


def section(title, note, fields):
    labels = ["ID" if field == "id" else field.title() for field in fields]
    return f"\n## {title}\n\n{note}\n\n" + line(labels) + line(["---"] * len(fields))


MAP_HEADER = section("Role map", "Use the last owner assignment for each initiative and role. "
                     "A previous thread marks a handover. Inferred roles are unconfirmed.", MAP)
RECORD_HEADER = section("Record", "Rows follow entry order. Check later corrections before using a result. "
                        "Date refers to the event. Checked refers to the last review.", RECORD)


def render(project, rows):
    def table(fields):
        return "".join(line(r[f] for f in fields) for r in rows.values() if fields[2] in r)
    return f"# HAC project card · {project}\n" + MAP_HEADER + table(MAP) + RECORD_HEADER + table(RECORD)


def parse(project, raw):
    """Reject the wrong project and any content that would be lost on rewrite."""
    text = raw.decode("utf-8").replace("\r\n", "\n")
    header = f"# HAC project card · {project}\n" + MAP_HEADER
    check(text.startswith(header), "Wrong project code or unrecognized card.")
    role_rows, marker, record_rows = text[len(header):].partition(RECORD_HEADER)
    check(marker, "Record section missing.")
    rows = {}
    for fields, body in ((MAP, role_rows), (RECORD, record_rows)):
        for row in body.splitlines():
            values = [html.unescape(v) for v in row[2:-2].split(" | ")]
            check(len(values) == len(fields), "Unexpected table format.")
            check(insert(rows, dict(zip(fields, values))), "Duplicate ID in card.")
    check(render(project, rows) == text, "Unexpected card content. Review before writing.")
    return rows


def version(raw):
    return hashlib.sha256(raw).hexdigest()


def update(path, project, entry, expected):
    """Serialize cooperating writers. A stale lock after a crash requires inspection."""
    lock = path.with_name(path.name + ".lock")
    try:
        lock.touch(exist_ok=False)
    except FileExistsError:
        raise ValueError("Card locked. Check for an active writer before recovering an abandoned lock.")
    try:
        rows = {}
        if entry is not None:
            with path.open("r+b") as card:
                before = card.read()
            check(version(before) == expected, "Version conflict. Read again and reconcile changes.")
            rows = parse(project, before)
            if not insert(rows, entry):
                return "Unchanged", before
        after = render(project, rows).encode("utf-8")
        staged = tempfile.NamedTemporaryFile(dir=path.parent, delete=False)
        tmp = Path(staged.name)
        try:
            with staged:
                staged.write(after)
                staged.flush()
                os.fsync(staged.fileno())
            if entry is None:
                # Windows rename fails if the destination exists. POSIX rename replaces it.
                if os.name == "nt":
                    os.rename(tmp, path)
                else:
                    os.link(tmp, path)
            else:
                check(path.read_bytes() == before, "Card changed during write. Read again.")
                os.replace(tmp, path)
        finally:
            tmp.unlink(missing_ok=True)
        try:
            verified = path.read_bytes() == after
        except OSError:
            verified = False
        check(verified, "Write unconfirmed. Read again before retrying.")
        return "Verified", after
    finally:
        lock.unlink()


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    for name, description in (("init", "Create a new card"), ("read", "Show the version and Markdown"),
                              ("role", "Record a role or confirmed transfer"), ("add", "Record a change")):
        sub = commands.add_parser(name, help=description)
        sub.add_argument("card", type=Path, help="approved local .md path")
        sub.add_argument("--project", required=True, help="confirmed project code")
        if name in ("init", "read"):
            continue
        sub.add_argument("--expect", required=True, help="version from read")
        sub.add_argument("--id", required=True, help="stable entry ID, reused for retries or copied history")
        sub.add_argument("--initiative", required=True, help="stable initiative name or @project")
        sub.add_argument("--source", required=True, help="authorized reference to the original source or gap")
        sub.add_argument("--checked", default="unknown", help="last review YYYY-MM-DD or unknown")
        if name == "role":
            sub.add_argument("--role", required=True, choices=ROLES)
            sub.add_argument("--thread", required=True, help="stable thread ID or reference")
            sub.add_argument("--basis", required=True, choices=("owner", "inferred"))
            sub.add_argument("--open", default="unknown", help="remaining work and transfer scope")
            sub.add_argument("--previous", default=NONE, help="current thread ID for a confirmed handover")
        else:
            sub.add_argument("--kind", required=True, choices=KINDS)
            sub.add_argument("--text", required=True, help="change, author, reason, scope, exceptions or limits")
            sub.add_argument("--date", default="unknown", help="event YYYY-MM-DD or unknown")
            sub.add_argument("--corrects", default=NONE, help="affected record ID for a correction")
            sub.add_argument("--remains", default=NONE, help="what a correction leaves in force")
    args = parser.parse_args(argv)
    try:
        identifier(args.project)
        path = args.card
        check(path.suffix.lower() == ".md" and not path.is_symlink(), "Use a direct .md path.")
        if args.command == "read":
            raw = path.read_bytes()
            parse(args.project, raw)
            print("Version", version(raw))
            print(raw.decode("utf-8").replace("\r\n", "\n"), end="")
        else:
            fields = {"add": RECORD, "role": MAP}.get(args.command)
            entry = {key: vars(args)[key] for key in fields} if fields else None
            status, raw = update(path, args.project, entry, getattr(args, "expect", None))
            print("Version", version(raw))
            print(status)
    except (OSError, ValueError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
