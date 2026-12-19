#!/usr/bin/env python3
"""Print the autonomous loop's effective settings for a repo, and which ones layout.md lacks. Read-only.

JSON: `max_attempts`, `verify_timeout_minutes`, `reviewer`, `driver` (each the layout.md value, else the
default), `missing` (keys absent from the top-level front matter: what a re-run of setup offers) and
`invalid` (keys present with a value that is not allowed; the default is used for them, as the gate script does).
Defaults: cap 3, 30 minutes, a reviewer in the given harness (`claude:opus` on Claude Code; elsewhere the
harness name alone, its own strongest model), and the harness's own driver (`native` on Claude Code, else `prose`).
Standard library only.
"""
import argparse
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent / "implement/scripts"))
import gate  # noqa: E402

HARNESSES = ("claude", "codex", "devin")
DRIVERS = ("native", "prose")
REVIEWER = re.compile(rf"({'|'.join(HARNESSES)})(:[\w.-]+)?")
KEYS = ("max_attempts", "verify_timeout_minutes", "reviewer", "driver")


def defaults(harness):
    return {"max_attempts": 3, "verify_timeout_minutes": 30,
            "reviewer": "claude:opus" if harness == "claude" else harness,
            "driver": "native" if harness == "claude" else "prose"}


def minutes(raw):
    try:
        return float(raw)
    except ValueError:
        return 0


def valid(key, raw):
    if key == "max_attempts":
        return raw.isdigit() and int(raw) >= 1
    if key == "verify_timeout_minutes":
        return 0 < minutes(raw) < float("inf")
    if key == "reviewer":
        return bool(REVIEWER.fullmatch(raw))
    return raw in DRIVERS


def settings(repo, harness):
    out, missing, invalid = defaults(harness), [], []
    for key in KEYS:
        raw = gate.layout_value(repo, key)
        if raw is None:
            missing.append(key)
        elif not valid(key, raw):
            invalid.append(key)
        else:
            out[key] = int(raw) if key == "max_attempts" else minutes(raw) if key == "verify_timeout_minutes" else raw
    return {**out, "missing": missing, "invalid": invalid}


def main(argv=None):
    a = argparse.ArgumentParser(description=__doc__)
    a.add_argument("repo", type=Path, help="the folder holding docs/agents/layout.md")
    a.add_argument("--harness", required=True, choices=HARNESSES)
    n = a.parse_args(argv)
    if not (n.repo / gate.LAYOUT).is_file():
        sys.exit(f"{n.repo / gate.LAYOUT} not found: settings were not read")
    print(json.dumps(settings(n.repo, n.harness)))


if __name__ == "__main__":
    main()
