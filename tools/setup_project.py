"""Install or remove English project instructions. Requires Python 3.10+."""

import argparse
import hashlib
import os
from pathlib import Path
import stat
from tempfile import NamedTemporaryFile


TARGETS = {
    "codex": "AGENTS.md",
    "claude": "CLAUDE.md",
    "copilot": ".github/copilot-instructions.md",
}
SOURCE = Path(__file__).resolve().parents[1] / "chatgpt"
GUIDE = ".human-agent/guide.md"
MARK = b"<!-- human-ai:"
START = MARK + b"begin "
END = MARK + b"end -->"


def checked(path: Path, directory=False):
    """Reject symlinks, Windows reparse points, special files and hard links."""
    try:
        info = path.lstat()
    except FileNotFoundError:
        return None
    valid = stat.S_ISDIR(info.st_mode) if directory else (
        stat.S_ISREG(info.st_mode) and info.st_nlink == 1
    )
    if not valid or getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT:
        raise ValueError(f"Refusing linked or unexpected path: {path}")
    return info


def read(path: Path) -> bytes | None:
    if checked(path.parent, directory=True) and checked(path):
        return path.read_bytes()
    return None


def save(path: Path, before: bytes | None, after: bytes | None):
    if not checked(path.parent, directory=True):
        path.parent.mkdir()
    if before is None:
        with path.open("xb") as file:
            file.write(after)
    elif after is None:
        if read(path) != before:
            raise ValueError(f"File changed during removal: {path}")
        path.unlink()
    else:
        # Stage edits beside the original so a failed write cannot truncate it.
        file = NamedTemporaryFile(dir=path.parent, delete=False)
        temp = Path(file.name)
        try:
            with file:
                file.write(after)
            if read(path) != before:
                raise ValueError(f"File changed during setup: {path}")
            temp.chmod(stat.S_IMODE(path.stat().st_mode))
            os.replace(temp, path)
        finally:
            temp.unlink(missing_ok=True)


def block(target: str, new: bool, body: bytes, nl: bytes) -> bytes:
    # Remember whether to restore an empty file or remove a newly created one.
    kind = target.encode() + (b" new" if new else b" keep")
    digest = hashlib.sha256(kind + b"\n" + body).hexdigest().encode()
    header = START + kind + b" " + digest + b" -->"
    return (b"" if new else nl) + nl.join([header, body.replace(b"\n", nl), END, b""])


def inspect_block(data: bytes, target: str) -> tuple[bytes, bytes | None]:
    """Validate the entire block including its separator before removing it."""
    error = "Edited, misplaced or duplicate human-ai block. Review it manually."
    if data.count(MARK) != 2 or data.count(START) != 1 or data.count(END) != 1:
        raise ValueError(error)
    prefix, _, rest = data.partition(START)
    header, _, rest = rest.partition(b"\n")
    nl = b"\r\n" if header.endswith(b"\r") else b"\n"
    body = rest.partition(END)[0].removesuffix(nl).replace(b"\r\n", b"\n")
    new = header.startswith(target.encode() + b" new ")
    expected = block(target, new, body, nl)
    offset = len(prefix) - (0 if new else len(nl))
    if offset < 0 or not data.startswith(expected, offset):
        raise ValueError(error)
    remaining = data[:offset] + data[offset + len(expected):]
    return body, None if new and not remaining else remaining


def setup(action: str, project: Path, target: str, dry_run: bool) -> str:
    if not checked(project, directory=True):
        raise ValueError("PROJECT must be an existing directory.")
    path = project / TARGETS[target]
    guide = project / GUIDE
    original = read(path)
    data = original or b""
    if b"\0" in data:
        raise ValueError(f"Refusing binary or UTF-16 instructions: {path}")
    installed = MARK in data
    if installed:
        body, remaining = inspect_block(data, target)
    elif action != "install":
        return "not installed"

    if action == "remove":
        if not dry_run:
            save(path, original, remaining)
        return ("would remove" if dry_run else "removed") + f" block. Shared {GUIDE} left alone."

    core = read(SOURCE / "core.en.txt")
    source = read(SOURCE / "guide.md")
    if not core or not core.strip() or not source or not source.strip() or MARK in core:
        raise ValueError("Missing or invalid chatgpt/core.en.txt or chatgpt/guide.md.")
    policy = core.decode("utf-8-sig").strip().replace("\r\n", "\n").encode()
    policy += b"\n\nConsult the relevant methods in `.human-agent/guide.md` at the project root."
    shared = read(guide)
    if shared is not None and shared.replace(b"\r\n", b"\n") != source.replace(b"\r\n", b"\n"):
        raise ValueError(f"Conflicting {GUIDE}. Review it manually.")
    if installed and body != policy:
        raise ValueError("Installed policy differs from this release. Remove it before installing.")
    if action == "status" and shared is None:
        raise ValueError(f"Missing {GUIDE}. Run install to restore it.")
    if installed and shared is not None:
        return "already installed"

    if not dry_run:
        if shared is None:
            save(guide, None, source)
        if not installed:
            nl = b"\r\n" if b"\r\n" in data else b"\n"
            added = block(target, original is None, policy, nl)
            save(path, original, data + added)
    return "would install" if dry_run else "installed"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("install", "status", "remove"))
    parser.add_argument("project", type=Path, metavar="PROJECT")
    parser.add_argument("--target", choices=TARGETS, required=True)
    parser.add_argument("--dry-run", action="store_true", help="preview without writing")
    args = parser.parse_args()
    try:
        result = setup(args.action, args.project, args.target, args.dry_run)
    except (OSError, ValueError) as error:
        parser.exit(1, f"Error: {error}\n")
    print(f"{TARGETS[args.target]}: {result}")


if __name__ == "__main__":
    main()
