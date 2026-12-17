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


def upstream_files(clone, path):
    """The files at `path` in the clone's checked-out commit, as {relative path: (bytes, executable)}.

    Read with `git archive`: the clone's files are never imported, run or checked out.
    """
    result = subprocess.run(["git", "--no-pager", "-C", str(clone), "archive", "HEAD", "--", path],
                            capture_output=True)
    if result.returncode:
        raise Stop(f"{path} is not in upstream's checked-out commit")
    files = {}
    with tarfile.open(fileobj=io.BytesIO(result.stdout)) as tar:
        for member in tar:
            if member.isfile():
                rel = member.name[len(path) + 1:] if member.name != path else ""
                files[rel] = (tar.extractfile(member).read(), bool(member.mode & 0o111))
    if not files:
        raise Stop(f"{path} holds no files in upstream's checked-out commit")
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

    changes = []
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
    return [f"{kind} {path}{mark(path)}" for kind, path in changes]


def main(argv=None, clone=None):
    parser = argparse.ArgumentParser(prog="vendor_skills.py")
    sub = parser.add_subparsers(dest="command", required=True)
    for command, text in (("status", "report each vendored skill as current, behind or drifted"),
                          ("update", "replace upstream-owned skills with upstream's and record the commit")):
        cmd = sub.add_parser(command, help=text)
        cmd.add_argument("source", nargs="?", help="a local clone of upstream; omit to fetch from GitHub")
        cmd.add_argument("--project", default=str(ROOT), help="the repo holding skills/ and the lock file")
    args = parser.parse_args(argv)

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
