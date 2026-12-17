"""Maintainer script for the vendored skills (ADR 0008). It ships to no user.

    python3 scripts/vendor_skills.py status [CLONE] [--project DIR]

`status` prints one line per vendored skill, `<skill>: current|behind|drifted`:

- drifted: the skill folder no longer hashes to the hash recorded in the lock file;
- behind: upstream changed the skill's path since the recorded commit (or the commit is unknown);
- current: neither.

With no CLONE it fetches the upstream repository into a fresh scratch folder. With a CLONE path it
reads that clone's checked-out commit and makes no network call. Either way the clone's `origin`
must be exactly UPSTREAM_URL. Only git reads the clone: nothing in it is imported or run.
Standard library only.
"""
import argparse
import shutil
import subprocess
import sys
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


def main(argv=None, clone=None):
    parser = argparse.ArgumentParser(prog="vendor_skills.py")
    sub = parser.add_subparsers(dest="command", required=True)
    st = sub.add_parser("status", help="report each vendored skill as current, behind or drifted")
    st.add_argument("source", nargs="?", help="a local clone of upstream; omit to fetch from GitHub")
    st.add_argument("--project", default=str(ROOT), help="the repo holding skills/ and the lock file")
    args = parser.parse_args(argv)

    scratch = None
    try:
        if args.source:
            source = Path(args.source)
        else:
            scratch = tempfile.mkdtemp(prefix="vendor-skills-")
            source = (clone or (lambda url: fetch(url, Path(scratch) / "upstream")))(UPSTREAM_URL)
        check_origin(source)
        lines = status(source, args.project)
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
