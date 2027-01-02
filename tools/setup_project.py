"""Install, upgrade, roll back or remove English project instructions. Requires Python 3.10+."""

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
# Known, normalized installed content from the public 0.2 release.
# Derived from chatgpt/core.en.txt and chatgpt/guide.md at bfab79c560b9a6b2445667835189d17c8585e1a5.
LEGACY_POLICY_SHA256 = "65f645a670941ab2677627b710b98fda049cde558d9ed1a6c41ef0254d7ee256"
LEGACY_GUIDE_SHA256 = "2e8ecee53c881a7e0e57b8474dee7b71e9432b5e7d6535166675d6b1a59d4a90"
# Normalized 0.3.0 policy (including the guide pointer) and shared English guide.
V03_POLICY_SHA256 = "ba579bfc68a4ec2138355d6ae13f165c2980044519d27e3762a97e7e3a28469e"
V03_GUIDE_SHA256 = "5ff1b956cd4697ab43ded88c474c5177a709534882a55520a9e872ed6798f577"
# Same normalization, from human-agent-collaboration-0.4.0.zip.
V04_POLICY_SHA256 = "a8201d2001864f98e5be0234ee438a80c31e97d015471bdcf95e00686faa580f"
V04_GUIDE_SHA256 = "874bc973a8b054b5d5e29905e8dc787527164ef1ac1ea165d9b69ad17006bc7a"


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


def block_details(data: bytes, target: str):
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
    return body, offset, offset + len(expected), new, nl


def inspect_block(data: bytes, target: str) -> tuple[bytes, bytes | None]:
    body, start, end, new, _ = block_details(data, target)
    remaining = data[:start] + data[end:]
    return body, None if new and not remaining else remaining


def release_files(folder=SOURCE):
    core = read(folder / "core.en.txt")
    source = read(folder / "guide.md")
    if not core or not core.strip() or not source or not source.strip() or MARK in core:
        raise ValueError("Missing or invalid chatgpt/core.en.txt or chatgpt/guide.md.")
    policy = core.decode("utf-8-sig").strip().replace("\r\n", "\n").encode()
    policy += b"\n\nConsult the relevant methods in `.human-agent/guide.md` at the project root."
    return policy, source


def release_digests(policy: bytes, source: bytes) -> tuple[str, str]:
    return hashlib.sha256(policy).hexdigest(), hashlib.sha256(source.replace(b"\r\n", b"\n")).hexdigest()


def apply_upgrade(snapshots, changes):
    """Validate all inputs before writing and roll back only our own changes on error."""
    for path, before in snapshots.items():
        if read(path) != before:
            raise ValueError(f"File changed during upgrade preparation: {path}")
    completed = []
    try:
        for path, after in changes:
            before = snapshots[path]
            save(path, before, after)
            completed.append((path, before, after))
    except (OSError, ValueError) as error:
        failed = []
        for path, before, after in reversed(completed):
            try:
                save(path, after, before)
            except (OSError, ValueError):
                failed.append(str(path))
        if failed:
            raise ValueError(
                f"Upgrade failed: {error}. Review these paths before retrying: "
                + ", ".join(failed)
            ) from error
        raise


def upgrade(project: Path, dry_run: bool, rollback_from: Path | None = None) -> str:
    """Change installed targets and the shared guide together. Never run old code."""
    if not checked(project, directory=True):
        raise ValueError("PROJECT must be an existing directory.")
    policy, source = release_files()
    releases = {
        (V03_POLICY_SHA256, V03_GUIDE_SHA256): "0.3.0",
        (V04_POLICY_SHA256, V04_GUIDE_SHA256): "0.4.0",
        ("118dee09364d364f957e5d72ff48eb7e92eeabb9f6576183eb826579939a3be5",
         "05ba97a266c32205000bd9e595daf66c848c71084c15443a1607b28c6f48b0d3"): "0.5.0",
    }
    if rollback_from is None:
        # A previous upgrade may have stopped between targets.
        allowed_policies = {LEGACY_POLICY_SHA256} | {p for p, _ in releases}
        allowed_guides = {LEGACY_GUIDE_SHA256} | {g for _, g in releases}
    else:
        if not checked(rollback_from, directory=True):
            raise ValueError("Expected an unpacked 0.3.0, 0.4.0 or 0.5.0 release directory.")
        current_policy, current_guide = release_digests(policy, source)
        allowed_policies = {current_policy}
        allowed_guides = {current_guide}
        policy, source = release_files(rollback_from / "chatgpt")
        version = releases.get(release_digests(policy, source))
        if version is None:
            raise ValueError("Expected matching, unmodified 0.3.0, 0.4.0 or 0.5.0 instructions and guide.")
    guide = project / GUIDE
    shared = read(guide)
    snapshots = {guide: shared}
    changes = []
    installed = []
    for target, name in TARGETS.items():
        path = project / name
        data = read(path)
        snapshots[path] = data
        if data is None or MARK not in data:
            continue
        if b"\0" in data:
            raise ValueError(f"Refusing binary or UTF-16 instructions: {path}")
        body, start, end, new, nl = block_details(data, target)
        installed.append(target)
        if body == policy:
            continue
        if hashlib.sha256(body).hexdigest() not in allowed_policies:
            raise ValueError(f"Unrecognized installed policy: {path}. Review it manually.")
        changes.append((path, data[:start] + block(target, new, policy, nl) + data[end:]))

    if shared is None:
        if installed:
            raise ValueError(f"Missing {GUIDE}. Restore the previous release guide before upgrading.")
        return "not installed"
    normalized = shared.replace(b"\r\n", b"\n")
    if normalized != source.replace(b"\r\n", b"\n"):
        if hashlib.sha256(normalized).hexdigest() not in allowed_guides:
            raise ValueError(f"Conflicting {GUIDE}. Review it manually.")
        changes.append((guide, source))

    if not changes:
        return "already current"
    if not dry_run:
        apply_upgrade(snapshots, changes)
    count = sum(path != guide for path, _ in changes)
    if rollback_from is not None:
        action = "would restore" if dry_run else "restored"
        return f"{action} {version} for {count} target(s) and shared guide."
    guide_state = "shared guide upgraded" if any(path == guide for path, _ in changes) else "shared guide current"
    return ("would upgrade" if dry_run else "upgraded") + f" {count} target(s), {guide_state}."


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

    policy, source = release_files()
    shared = read(guide)
    if shared is not None and shared.replace(b"\r\n", b"\n") != source.replace(b"\r\n", b"\n"):
        raise ValueError(f"Conflicting {GUIDE}. Use upgrade for an unmodified previous release or review it manually.")
    if installed and body != policy:
        raise ValueError("Installed policy differs from this release. Use upgrade for an unmodified previous release.")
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
    parser.add_argument("action", choices=("install", "status", "remove", "upgrade", "rollback"))
    parser.add_argument("project", type=Path, metavar="PROJECT")
    parser.add_argument("--target", choices=TARGETS, help="client for install, status or remove")
    parser.add_argument("--from-release", type=Path, help="unpacked 0.3.0, 0.4.0 or 0.5.0 directory for rollback")
    parser.add_argument("--dry-run", action="store_true", help="preview without writing")
    args = parser.parse_args()
    project_wide = args.action in ("upgrade", "rollback")
    if (args.action == "rollback") != (args.from_release is not None):
        parser.error("--from-release is required for rollback only.")
    if project_wide and args.target:
        parser.error(f"{args.action} is project-wide. Omit --target.")
    if not project_wide and not args.target:
        parser.error("--target is required for this action.")
    try:
        if project_wide:
            result = upgrade(args.project, args.dry_run, args.from_release)
        else:
            result = setup(args.action, args.project, args.target, args.dry_run)
    except (OSError, ValueError) as error:
        parser.exit(1, f"Error: {error}\n")
    print(result if project_wide else f"{TARGETS[args.target]}: {result}")


if __name__ == "__main__":
    main()
