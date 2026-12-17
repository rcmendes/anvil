"""The lock file of vendored skills (ADR 0008): its name, how to load it, and the one content hash.

Shared by the maintainer script and doctor. Standard library only.
"""
import hashlib
import json
from pathlib import Path

LOCK_NAME = "skills.lock.json"
IGNORED = {"__pycache__", ".DS_Store"}


def load(path) -> dict:
    return json.loads(Path(path).read_text())


def hash_folder(folder) -> str:
    """SHA-256 over every file under `folder` in sorted path order, line endings normalised to LF.

    Each file contributes its relative POSIX path and its content, so a rename changes the hash.
    """
    folder = Path(folder)
    files = sorted(
        (p for p in folder.rglob("*") if p.is_file() and not IGNORED & set(p.relative_to(folder).parts)),
        key=lambda p: p.relative_to(folder).as_posix(),
    )
    digest = hashlib.sha256()
    for p in files:
        digest.update(p.relative_to(folder).as_posix().encode() + b"\0")
        digest.update(p.read_bytes().replace(b"\r\n", b"\n") + b"\0")
    return digest.hexdigest()


def hash_file(path) -> str:
    """SHA-256 of one file's content, line endings normalised to LF."""
    return hashlib.sha256(Path(path).read_bytes().replace(b"\r\n", b"\n")).hexdigest()
