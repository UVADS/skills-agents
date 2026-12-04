#!/usr/bin/env python3
"""Record that a Mneme snippet was saved from, or used in, a project.

Usage:
    record_use.py <slug> [--dir PATH] [--origin]

Detects the project root (git toplevel, else PATH) and its `origin` remote, then
adds or updates one entry for that project in the snippet's `uses:` frontmatter
and refreshes `last_used`. Runs reindex afterward.
"""

import argparse
import json
import re
import subprocess
import sys
from datetime import date
from pathlib import Path

from reindex import LIBRARY, main as reindex


def git(args: list, cwd: Path) -> str:
    """Run a git command in cwd; return stripped stdout, or '' on any failure."""
    try:
        out = subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True, timeout=10)
    except (OSError, subprocess.TimeoutExpired):
        return ""
    return out.stdout.strip() if out.returncode == 0 else ""


def normalize_remote(url: str) -> str:
    """Convert a git remote to a credential-free https URL without a .git suffix."""
    if not url:
        return ""
    scp = re.match(r"^[\w.-]+@([\w.-]+):(.+)$", url)  # git@github.com:org/repo.git
    if scp:
        url = f"https://{scp.group(1)}/{scp.group(2)}"
    url = re.sub(r"^ssh://(?:[^@/]+@)?([^/:]+)(?::\d+)?/", r"https://\1/", url)
    url = re.sub(r"^(https?://)[^@/]+@", r"\1", url)  # drop user:token@
    return re.sub(r"\.git/?$", "", url)


def find_snippet(slug: str) -> Path:
    matches = sorted(LIBRARY.glob(f"*/{slug}.md"))
    if len(matches) != 1:
        sys.exit(f"Expected one snippet named '{slug}', found {len(matches)}.")
    return matches[0]


def update_frontmatter(path: Path, entry: dict) -> list:
    """Merge entry into the snippet's uses list (keyed by dir); rewrite the file. Returns uses."""
    lines = path.read_text(encoding="utf-8").splitlines()
    if not lines or lines[0].strip() != "---" or "---" not in [l.strip() for l in lines[1:]]:
        sys.exit(f"{path} has no frontmatter.")
    end = 1 + [l.strip() for l in lines[1:]].index("---")
    head, body = lines[1:end], lines[end:]

    uses, kept, in_uses = [], [], False
    for line in head:
        if line.startswith("uses:"):
            in_uses = True
            continue
        if in_uses and line.startswith(("  -", "- ")):
            try:
                uses.append(json.loads(line.split("-", 1)[1].strip()))
            except json.JSONDecodeError:
                sys.exit(f"Unreadable uses entry in {path}: {line}")
            continue
        in_uses = False
        if not line.startswith("last_used:"):
            kept.append(line)

    for u in uses:
        if u.get("dir") == entry["dir"]:
            u["last"] = entry["last"]
            u["repo"] = entry["repo"] or u.get("repo", "")
            u["origin"] = u.get("origin", False) or entry["origin"]
            break
    else:
        uses.append(entry)

    last_used = max(u.get("last", "") for u in uses)
    kept += [f"last_used: {last_used}", "uses:"]
    kept += [f"  - {json.dumps(u)}" for u in uses]
    path.write_text("\n".join(["---", *kept, *body]) + "\n", encoding="utf-8")
    return uses


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("slug")
    p.add_argument("--dir", default=".", help="project directory (default: cwd)")
    p.add_argument("--origin", action="store_true", help="mark as the project it was saved from")
    args = p.parse_args()

    start = Path(args.dir).expanduser().resolve()
    root = Path(git(["rev-parse", "--show-toplevel"], start) or start)
    today = date.today().isoformat()
    entry = {
        "dir": str(root),
        "repo": normalize_remote(git(["remote", "get-url", "origin"], root)),
        "first": today,
        "last": today,
        "origin": args.origin,
    }

    path = find_snippet(args.slug)
    uses = update_frontmatter(path, entry)
    print(f"Recorded {args.slug} in {entry['dir']}" + (f" ({entry['repo']})" if entry["repo"] else ""))
    print(f"Projects using it: {len(uses)}")
    reindex()


if __name__ == "__main__":
    main()
