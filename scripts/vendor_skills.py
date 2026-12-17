"""Maintainer script for the vendored skills (ADR 0008). It ships to no user.

    python3 scripts/vendor_skills.py status [CLONE] [--project DIR]

`status` prints one line per vendored skill, `<skill>: current|behind|drifted`:

- drifted: the skill folder no longer hashes to the hash recorded in the lock file;
- behind: upstream changed the skill's path since the recorded commit (or the commit is unknown);
- current: neither.

    python3 scripts/vendor_skills.py update [CLONE] [--project DIR]

`update` replaces every upstream-owned skill folder with the clone's checked-out commit, records that
commit and the new folder hash in the lock file, and refreshes each recorded licence text. It stops,
changing nothing, when an upstream licence text differs from the recorded one. It never commits and
never pushes: it lists every changed file, marking any under a `scripts/` folder, so a maintainer can
read vendored executable files before committing.

    python3 scripts/vendor_skills.py own SKILL [--project DIR]

`own` marks a vendored skill as Anvil-owned in the lock file (its `owner` becomes `anvil`; nothing else
changes). `update` then merges that skill file by file instead of replacing it: a three-way
`git merge-file` of the recorded commit's version (base), the current file and upstream's latest. Files
added or removed upstream are applied and listed. A conflict stays in the file as markers naming it, and
the skill's recorded commit moves only once no conflict remains. The lock entry records the conflicted
files and the commit they were merged against under `pending`, with each file's content hash at
conflict time (`state`; null for an absent file). Some conflicts write no marker (edited here and
removed upstream, deleted here and changed upstream, a file git cannot merge): such a file counts as
resolved only once its state differs from the recorded one, so the maintainer must edit or delete it
(or edit it to keep it). The next update treats a skill whose pending files hold no marker and have
all changed as resolved: it moves the commit to the pending one and leaves the files exactly as the
maintainer left them, without merging again. Until then a rerun changes nothing.

With no CLONE it fetches the upstream repository into a fresh scratch folder. With a CLONE path it
reads that clone's checked-out commit and makes no network call. Either way the clone's `origin`
must be exactly UPSTREAM_URL. Only git reads the clone: nothing in it is imported or run.
Standard library only.
"""
import argparse
import hashlib
import io
import json
import shutil
import subprocess
import sys
import tarfile
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "skills" / "doctor" / "scripts"))
import lockfile  # noqa: E402

UPSTREAM_URL = "https://github.com/mattpocock/skills.git"


class Stop(Exception):
    """The command cannot go on; the message is for the maintainer."""


def git(clone, *args, check=True):
    return subprocess.run(
        ["git", "--no-pager", "-C", str(clone), *args], capture_output=True, text=True, check=check)


def fetch(url, into):
    """Clone `url` (shallow is not enough: status compares against recorded commits) into `into`."""
    result = subprocess.run(["git", "clone", "--quiet", url, str(into)], capture_output=True, text=True)
    if result.returncode:
        raise Stop(f"could not fetch {url}: {result.stderr.strip()}")
    return Path(into)


def check_origin(clone):
    result = git(clone, "remote", "get-url", "origin", check=False)
    origin = result.stdout.strip() if result.returncode == 0 else None
    if origin != UPSTREAM_URL:
        raise Stop(f"origin of {clone} is {origin or 'missing'}, not {UPSTREAM_URL}; refusing to read it")


def skill_state(clone, project, name, entry):
    if lockfile.hash_folder(Path(project) / "skills" / name) != entry["hash"]:
        return "drifted"
    path = entry["upstream_path"]
    known = git(clone, "cat-file", "-e", entry["commit"] + "^{commit}", check=False).returncode == 0
    if not known:
        return "behind"
    changed = git(clone, "diff", "--quiet", entry["commit"], "HEAD", "--", path, check=False).returncode
    return "current" if changed == 0 else "behind"


def status(clone, project):
    lock = lockfile.load(Path(project) / lockfile.LOCK_NAME)
    return [f"{name}: {skill_state(clone, project, name, entry)}" for name, entry in sorted(lock["skills"].items())]


def upstream_files(clone, path, rev="HEAD"):
    """The files at `path` in the clone's commit `rev`, as {relative path: (bytes, executable)}.

    Read with `git archive`: the clone's files are never imported, run or checked out.
    """
    where = "upstream's checked-out commit" if rev == "HEAD" else f"commit {rev}"
    result = subprocess.run(["git", "--no-pager", "-C", str(clone), "archive", rev, "--", path],
                            capture_output=True)
    if result.returncode:
        raise Stop(f"{path} is not in {where}")
    files = {}
    with tarfile.open(fileobj=io.BytesIO(result.stdout)) as tar:
        for member in tar:
            if member.isfile():
                rel = member.name[len(path) + 1:] if member.name != path else ""
                files[rel] = (tar.extractfile(member).read(), bool(member.mode & 0o111))
    if not files:
        raise Stop(f"{path} holds no files in {where}")
    return files


def folder_files(folder):
    folder = Path(folder)
    if not folder.is_dir():
        return {}
    return {p.relative_to(folder).as_posix(): p.read_bytes() for p in folder.rglob("*")
            if p.is_file() and not lockfile.IGNORED & set(p.relative_to(folder).parts)}


def text_hash(data):
    return hashlib.sha256(data.replace(b"\r\n", b"\n")).hexdigest()


def mark(path):
    return "  [scripts/]" if "scripts" in Path(path).parts[:-1] else ""


def has_markers(data):
    return any(line.startswith(b"<<<<<<< ") for line in data.splitlines())


def file_state(data):
    """A file's identity for `pending.state`: its content hash, or None when the file is absent."""
    return None if data is None else hashlib.sha256(data).hexdigest()


def pending_resolved(pending, local):
    """True once the maintainer acted on every conflicted file.

    A conflict without markers (edited here and removed upstream, deleted here and changed upstream,
    a file git cannot merge) leaves the file as it was, so absence of markers proves nothing. Each
    pending file's state at conflict time is recorded; it counts as acted on only once its current
    state differs from that record and it holds no markers. A lock without a record falls back to
    the markers alone.
    """
    state = pending.get("state")
    for rel in pending["files"]:
        data = local.get(rel)
        if data is not None and has_markers(data):
            return False
        if state is not None and rel in state and file_state(data) == state[rel]:
            return False
    return True


def three_way(name, rel, base, local, latest):
    """`git merge-file` of one file: (merged bytes, conflict count); None when git cannot merge it."""
    path = f"skills/{name}/{rel}"
    with tempfile.TemporaryDirectory(prefix="vendor-merge-") as scratch:
        files = []
        for label, data in (("local", local), ("base", base), ("latest", latest)):
            files.append(Path(scratch) / label)
            files[-1].write_bytes(data)
        result = subprocess.run(
            ["git", "merge-file", "-p", "-L", f"{path} (anvil)", "-L", f"{path} (recorded upstream)",
             "-L", f"{path} (upstream latest)", *map(str, files)], capture_output=True)
    if result.returncode > 127:
        return None
    return result.stdout, result.returncode


def merge_owned(project, name, base, latest):
    """Merge upstream's latest into an Anvil-owned skill; return ([(kind, path)], conflicted files)."""
    folder = project / "skills" / name
    local = folder_files(folder)
    changes, conflicts = [], 0

    def put(rel, data, executable=False):
        target = folder / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)
        if executable:
            target.chmod(target.stat().st_mode | 0o111)

    for rel in sorted(set(base) | set(local) | set(latest)):
        path = f"skills/{name}/{rel}"
        b = base[rel][0] if rel in base else None
        u = latest[rel][0] if rel in latest else None
        mine = local.get(rel)
        if u == b or mine == u:
            continue
        if mine is not None and has_markers(mine):
            changes.append(("conflict", path))
            conflicts += 1
        elif u is None:
            if mine == b:
                (folder / rel).unlink()
                changes.append(("removed", path))
            else:
                changes.append(("conflict", path))
                conflicts += 1
        elif mine is None:
            if b is None:
                put(rel, u, latest[rel][1])
                changes.append(("added", path))
            else:
                changes.append(("conflict", path))
                conflicts += 1
        elif mine == b:
            put(rel, u, latest[rel][1])
            changes.append(("changed", path))
        else:
            merged = three_way(name, rel, b or b"", mine, u)
            if merged is None:
                changes.append(("conflict", path))
                conflicts += 1
            elif merged[1]:
                put(rel, merged[0])
                changes.append(("conflict", path))
                conflicts += 1
            else:
                put(rel, merged[0])
                changes.append(("merged", path))
    return changes, conflicts


def own(project, name):
    """Mark a vendored skill as Anvil-owned; nothing else in the lock file changes."""
    lock_path = Path(project) / lockfile.LOCK_NAME
    lock = json.loads(lock_path.read_text())
    if name not in lock["skills"]:
        raise Stop(f"{name} is not a vendored skill in {lockfile.LOCK_NAME}")
    if lock["skills"][name]["owner"] == "anvil":
        return [f"{name}: already owned by anvil"]
    lock["skills"][name]["owner"] = "anvil"
    lock_path.write_text(json.dumps(lock, indent=2) + "\n")
    return [f"{name}: owner is now anvil"]


def update(clone, project):
    """Replace upstream-owned skills and licence texts; return the report lines."""
    project = Path(project)
    lock_path = project / lockfile.LOCK_NAME
    original = lock_path.read_text()
    lock = json.loads(original)
    head = git(clone, "rev-parse", "HEAD").stdout.strip()

    # Read everything and check every licence before changing anything.
    licences = {}
    for name, entry in sorted(lock.get("licenses", {}).items()):
        data = upstream_files(clone, entry["upstream_path"])[""][0]
        if text_hash(data) != entry["hash"]:
            raise Stop(f"the upstream licence {name} ({entry['upstream_path']}) differs from the recorded "
                       f"text in {entry['path']}; read it, decide, and update it by hand. Nothing was changed")
        licences[name] = data
    skills = {name: upstream_files(clone, entry["upstream_path"])
              for name, entry in sorted(lock["skills"].items()) if entry["owner"] == "upstream"}
    owned = {}
    for name, entry in sorted(lock["skills"].items()):
        if entry["owner"] != "anvil":
            continue
        if git(clone, "cat-file", "-e", entry["commit"] + "^{commit}", check=False).returncode:
            raise Stop(f"the clone lacks commit {entry['commit']} recorded for {name}; "
                       "fetch it and run again. Nothing was changed")
        owned[name] = (upstream_files(clone, entry["upstream_path"], entry["commit"]),
                       upstream_files(clone, entry["upstream_path"]))

    changes, notes = [], []
    for name, files in skills.items():
        folder = project / "skills" / name
        old = folder_files(folder)
        for rel in sorted(set(old) | set(files)):
            rel_path = f"skills/{name}/{rel}"
            if rel not in files:
                changes.append(("removed", rel_path))
            elif rel not in old:
                changes.append(("added", rel_path))
            elif old[rel] != files[rel][0]:
                changes.append(("changed", rel_path))
        if old != {rel: data for rel, (data, _) in files.items()}:
            shutil.rmtree(folder, ignore_errors=True)
            for rel, (data, executable) in files.items():
                target = folder / rel
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(data)
                if executable:
                    target.chmod(target.stat().st_mode | 0o111)
        entry = lock["skills"][name]
        entry["commit"] = head
        entry["hash"] = lockfile.hash_folder(folder)
    for name, (base, latest) in owned.items():
        entry = lock["skills"][name]
        folder = project / "skills" / name
        pending = entry.get("pending")
        local = folder_files(folder) if pending else {}
        if pending and pending_resolved(pending, local):
            # A conflict was recorded, no marker remains and every conflicted file differs from how
            # the conflict left it: the maintainer resolved it. Keep their files exactly as they are
            # and move the pin to the commit the conflict was against.
            entry["commit"] = pending["commit"]
            entry["hash"] = lockfile.hash_folder(folder)
            del entry["pending"]
            changes.append(("resolved", f"skills/{name}"))
            continue
        merged, conflicts = merge_owned(project, name, base, latest)
        changes.extend(merged)
        if conflicts:
            files = sorted(path[len(f"skills/{name}/"):] for kind, path in merged if kind == "conflict")
            after = folder_files(folder)
            kept = pending.get("state", {}) if pending else {}
            state = {rel: kept[rel] if rel in kept else file_state(after.get(rel)) for rel in files}
            entry["pending"] = {"commit": pending["commit"] if pending else head, "files": files,
                                "state": state}
            notes.append(f"{name}: {conflicts} conflicted file(s); recorded commit stays at {entry['commit']}")
        else:
            entry["commit"] = head
            entry["hash"] = lockfile.hash_folder(folder)
            entry.pop("pending", None)
    for name, data in licences.items():
        entry = lock["licenses"][name]
        target = project / entry["path"]
        if not target.is_file() or target.read_bytes() != data:
            changes.append(("changed", entry["path"]))
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(data)
        entry["commit"] = head
    updated = json.dumps(lock, indent=2) + "\n"
    if updated != original:
        changes.append(("changed", lockfile.LOCK_NAME))
        lock_path.write_text(updated)
    if not changes:
        return [f"nothing to change: already at {head}"]
    return [f"{kind} {path}{mark(path)}" for kind, path in changes] + notes


def main(argv=None, clone=None):
    parser = argparse.ArgumentParser(prog="vendor_skills.py")
    sub = parser.add_subparsers(dest="command", required=True)
    for command, text in (("status", "report each vendored skill as current, behind or drifted"),
                          ("update", "replace upstream-owned skills with upstream's and record the commit")):
        cmd = sub.add_parser(command, help=text)
        cmd.add_argument("source", nargs="?", help="a local clone of upstream; omit to fetch from GitHub")
        cmd.add_argument("--project", default=str(ROOT), help="the repo holding skills/ and the lock file")
    owner = sub.add_parser("own", help="mark a vendored skill as Anvil-owned in the lock file")
    owner.add_argument("skill")
    owner.add_argument("--project", default=str(ROOT), help="the repo holding skills/ and the lock file")
    args = parser.parse_args(argv)

    if args.command == "own":
        try:
            lines = own(args.project, args.skill)
        except Stop as stop:
            print(f"error: {stop}", file=sys.stderr)
            return 1
        print("\n".join(lines))
        return 0

    scratch = None
    try:
        if args.source:
            source = Path(args.source)
        else:
            scratch = tempfile.mkdtemp(prefix="vendor-skills-")
            source = (clone or (lambda url: fetch(url, Path(scratch) / "upstream")))(UPSTREAM_URL)
        check_origin(source)
        lines = (status if args.command == "status" else update)(source, args.project)
    except Stop as stop:
        print(f"error: {stop}", file=sys.stderr)
        return 1
    finally:
        if scratch:
            shutil.rmtree(scratch, ignore_errors=True)
    print("\n".join(lines))
    return 0


if __name__ == "__main__":
    sys.exit(main())
