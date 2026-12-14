#!/usr/bin/env python3
"""Deterministic helpers for the ship skill: remote parsing, PR lookup, merge order.

Anvil's ship skill keeps repo scope in layout.md and merge edges in the tickets'
declared blocking edges; this script only covers the three judgment-free steps an
agent is most likely to get wrong:

    remote <repo-path>          host/org/repo of the origin remote, for picking the
                                PR CLI and writing <org>/<repo>#<n> references
    prs <repo-path> <branch>    PRs already on the branch, normalized to one state:
                                open | closed | none | unknown | unsupported
    order                       merge order from declared edges, read as JSON on
                                stdin: {"repos": [...], "edges": [{"repo", "after",
                                "type"}], "groups": [[...]]}. Edge (repo, after)
                                means repo ships after the repo named by "after".
                                "groups" are ships-with sets whose members merge at
                                the same position.

Exit codes: 0 = answered, 1 = the answer is a stop condition (no usable remote, a
dependency cycle), 2 = bad input. `prs` prints its verdict in JSON and exits 0 even
when the verdict is "unknown": a failed lookup is a fact to act on, not a crash.

Semantics adapted from investor-toolkit's open-multi-repo-prs script
(three-state PR lookup, org/repo remote parsing, producers-first ordering);
this is an original implementation — no downloaded code is bundled.
"""
from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import urllib.parse
from typing import Dict, List, Optional

REMOTE_SCP = re.compile(r"^(?:[^@\s]+@)?(?P<host>[^:/\s]+):(?P<path>[^\s]+)$")
REMOTE_URL = re.compile(r"^(?P<scheme>[a-zA-Z][a-zA-Z0-9+.-]*)://(?:[^@\s]+@)?(?P<host>[^/\s:]+)(?::\d+)?/(?P<path>[^\s]+)$")


def run(args: List[str], env: Optional[Dict[str, str]] = None) -> "tuple[int, str, str]":
    try:
        proc = subprocess.run(args, capture_output=True, text=True, timeout=60,
                              env={**os.environ, **(env or {})})
    except (OSError, subprocess.TimeoutExpired) as exc:
        return 1, "", str(exc)
    return proc.returncode, proc.stdout.strip(), proc.stderr.strip()


def classify_host(host: str) -> str:
    for kind in ("github", "gitlab"):
        if host == f"{kind}.com" or host.startswith(f"{kind}.") or host.endswith(f".{kind}.com"):
            return kind
    return "other"


def parse_remote(url: str) -> Optional[Dict[str, str]]:
    """Parse an origin URL into {host, org, repo, slug}; None when it has no <owner>/<name>."""
    text = url.strip()
    if text.startswith("file:"):
        return {"host": "other", "hostname": None, "org": None, "repo": None,
                "slug": None, "url": text}
    match = REMOTE_URL.match(text)
    if match is None and "://" not in text:
        match = REMOTE_SCP.match(text)
    if not match:
        return None
    parts = [p for p in match.group("path").strip("/").split("/") if p]
    if len(parts) < 2:
        return None
    repo = parts[-1]
    if repo.endswith(".git"):
        repo = repo[:-4]
    if not repo:
        return None
    org = "/".join(parts[:-1])
    if org.endswith(".git"):  # single-segment path like host:org.git has no owner
        return None
    hostname = match.group("host")
    return {"host": classify_host(hostname), "hostname": hostname, "org": org,
            "repo": repo, "slug": f"{org}/{repo}", "url": text}


def remote_for(repo_path: str) -> "tuple[Optional[Dict[str, str]], Optional[str]]":
    code, out, err = run(["git", "-C", repo_path, "remote", "get-url", "origin"])
    if code != 0:
        return None, f"cannot read origin remote: {err or out or 'not a git repository'}"
    parsed = parse_remote(out)
    if parsed is None:
        return None, f"unparseable origin remote: {out!r}"
    return parsed, None


def github_prs(slug: str, branch: str, hostname: str) -> "tuple[Optional[list], Optional[str]]":
    env = {"GH_HOST": hostname}
    code, out, err = run(["gh", "pr", "list", "--head", branch, "--repo", slug,
                          "--state", "all", "--json", "number,url,state"], env)
    if code != 0:
        return None, f"gh pr list failed: {err or out}"
    try:
        entries = json.loads(out or "[]")
    except json.JSONDecodeError:
        return None, f"unparseable gh pr list output: {out[:200]}"
    normalized = [{"number": e.get("number"), "url": e.get("url"), "state": e.get("state")}
                  for e in entries if isinstance(e, dict)]
    return normalized, None


def gitlab_prs(slug: str, branch: str, hostname: str) -> "tuple[Optional[list], Optional[str]]":
    env = {"GITLAB_HOST": hostname}
    project = urllib.parse.quote(slug, safe="")
    query = urllib.parse.quote(branch, safe="")
    code, out, err = run(["glab", "api",
                          f"projects/{project}/merge_requests?state=all&source_branch={query}&per_page=100"],
                         env)
    if code != 0:
        return None, f"glab api failed: {err or out}"
    try:
        entries = json.loads(out or "[]")
    except json.JSONDecodeError:
        return None, f"unparseable glab api output: {out[:200]}"
    if not isinstance(entries, list):
        return None, f"unexpected glab api output: {out[:200]}"
    normalized = [{"number": e.get("iid"), "url": e.get("web_url"),
                   "state": {"opened": "OPEN", "merged": "MERGED", "closed": "CLOSED"}.get(
                       e.get("state"), e.get("state"))}
                  for e in entries if isinstance(e, dict)]
    return normalized, None


KNOWN_STATES = {"OPEN", "MERGED", "CLOSED"}


def pr_state(entries: list) -> str:
    if any(e.get("state") not in KNOWN_STATES for e in entries):
        return "unknown"
    if any(e["state"] == "OPEN" for e in entries):
        return "open"
    return "closed" if entries else "none"


def cmd_remote(path: str) -> int:
    parsed, error = remote_for(path)
    if error:
        print(json.dumps({"path": path, "error": error}))
        return 1
    print(json.dumps({"path": path, **parsed}))
    return 0


def cmd_prs(path: str, branch: str) -> int:
    parsed, error = remote_for(path)
    if error:
        print(json.dumps({"path": path, "branch": branch, "state": "unknown",
                          "tool": None, "error": error}))
        return 0
    result = {"path": path, "branch": branch, "host": parsed["host"], "slug": parsed["slug"]}
    if parsed["host"] == "other":
        print(json.dumps({**result, "state": "unsupported", "tool": None}))
        return 0
    tool, lookup = ("gh", github_prs) if parsed["host"] == "github" else ("glab", gitlab_prs)
    entries, error = lookup(parsed["slug"], branch, parsed["hostname"])
    if error:
        print(json.dumps({**result, "state": "unknown", "tool": tool, "error": error}))
        return 0
    state = pr_state(entries)
    if state == "unknown":
        error = "unrecognized PR state in lookup output"
    open_prs = [e for e in entries if e.get("state") == "OPEN"]
    closed = [e for e in entries if e.get("state") != "OPEN"]
    print(json.dumps({**result, "state": state, "tool": tool,
                      "open": open_prs, "closed": closed,
                      **({"error": error} if error else {})}))
    return 0


def order_repos(repos: List[str], edges: List[Dict[str, str]],
                groups: List[List[str]]) -> Dict[str, object]:
    """Blockers first; ties keep the input order. Returns order, per-repo positions and
    the repos left unordered by a cycle. Groups constrain members to one position."""
    known = set(repos)
    deps = {name: set() for name in repos}
    seen = set()
    normalized = []
    for edge in edges:
        pair = (edge["repo"], edge["after"])
        if pair not in seen:
            seen.add(pair)
            normalized.append(edge)
        deps[edge["repo"]].add(edge["after"])

    remaining = list(repos)
    order: List[str] = []
    while remaining:
        ready = [n for n in remaining if deps[n] <= set(order)]
        if not ready:
            return {"order": order, "cycle": remaining, "positions": {}, "edges": normalized}
        order.append(ready[0])
        remaining.remove(ready[0])

    positions = {name: i for i, name in enumerate(order)}
    for group in groups:
        members = [g for g in group if g in known]
        if members:
            latest = max(positions[m] for m in members)
            for member in members:
                positions[member] = latest
    conflicts = [f"{e['repo']} must ship after {e['after']}" for e in normalized
                 if positions[e["repo"]] < positions[e["after"]]]
    if conflicts:
        return {"order": order, "cycle": [], "positions": positions, "edges": normalized,
                "error": "ships-with group contradicts an edge: " + "; ".join(conflicts)}
    return {"order": order, "cycle": [], "positions": positions, "edges": normalized}


def cmd_order() -> int:
    try:
        payload = json.loads(sys.stdin.read())
    except json.JSONDecodeError as exc:
        print(json.dumps({"error": f"input is not JSON: {exc}"}))
        return 2
    repos = payload.get("repos")
    if not isinstance(repos, list) or not all(isinstance(r, str) for r in repos):
        print(json.dumps({"error": "'repos' must be a list of repo names"}))
        return 2
    edges = payload.get("edges", [])
    groups = payload.get("groups", [])
    if not isinstance(groups, list) or not all(
            isinstance(g, list) and all(isinstance(m, str) for m in g) for g in groups):
        print(json.dumps({"error": "'groups' must be a list of repo-name lists"}))
        return 2
    known = set(repos)
    for edge in edges:
        if not isinstance(edge, dict) or not isinstance(edge.get("repo"), str) \
                or not isinstance(edge.get("after"), str) \
                or not isinstance(edge.get("type"), str):
            print(json.dumps({"error": f"edge must be {{'repo', 'after', 'type'}}: {edge!r}"}))
            return 2
        if edge["repo"] not in known or edge["after"] not in known:
            print(json.dumps({"error": f"edge names a repo outside the shipped set: {edge!r}"}))
            return 2
    result = order_repos(repos, edges, groups)
    print(json.dumps(result))
    if "error" in result:
        return 2
    return 1 if result["cycle"] else 0


def main() -> int:
    if len(sys.argv) < 2:
        print(json.dumps({"error": "usage: ship.py remote <path> | prs <path> <branch> | order"}))
        return 2
    command = sys.argv[1]
    if command == "remote" and len(sys.argv) == 3:
        return cmd_remote(sys.argv[2])
    if command == "prs" and len(sys.argv) == 4:
        return cmd_prs(sys.argv[2], sys.argv[3])
    if command == "order" and len(sys.argv) == 2:
        return cmd_order()
    print(json.dumps({"error": "usage: ship.py remote <path> | prs <path> <branch> | order"}))
    return 2


if __name__ == "__main__":
    sys.exit(main())
