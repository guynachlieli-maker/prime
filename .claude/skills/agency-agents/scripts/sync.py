#!/usr/bin/env python3
"""Refresh this skill from a clone of github.com/msitarzewski/agency-agents.

Usage: python3 sync.py <path-to-clone>

Replaces agents/ and strategy/, then rewrites INDEX.md and the LICENSE.
SKILL.md is written by hand and is left alone.
"""
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

SKILL = Path(__file__).resolve().parent.parent


def frontmatter(path):
    text = path.read_text(encoding="utf-8")
    block = re.match(r"---\n(.*?)\n---", text, re.S)
    if not block:
        return None
    out = {}
    for key in ("name", "description"):
        # A value is the rest of its line plus any indented lines (folded YAML).
        m = re.search(rf"^{key}:(.*(?:\n[ \t]+.*)*)", block[1], re.M)
        value = re.sub(r"\s+", " ", m[1]).strip() if m else ""
        value = re.sub(r"^[>|][+-]?\s+", "", value)
        if len(value) > 1 and value[0] == value[-1] and value[0] in "\"'":
            value = value[1:-1]
        out[key] = value
    return out if all(out.values()) else None


def main():
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    src = Path(sys.argv[1]).resolve()
    divisions = json.loads((src / "divisions.json").read_text(encoding="utf-8"))["divisions"]
    commit = subprocess.run(["git", "-C", str(src), "rev-parse", "HEAD"],
                            capture_output=True, text=True, check=True).stdout.strip()

    # Read everything first, so a bad clone fails before anything is replaced.
    found = {d: [(p, frontmatter(p)) for p in sorted((src / d).rglob("*.md"))] for d in divisions}
    skipped = [p for rows in found.values() for p, meta in rows if not meta]
    total = sum(1 for rows in found.values() for _, meta in rows if meta)
    if not total:
        sys.exit(f"No agents found in {src}")

    for name in ("agents", "strategy"):
        shutil.rmtree(SKILL / name, ignore_errors=True)
    for rows in found.values():
        for path, meta in rows:
            if meta:
                dest = SKILL / "agents" / path.relative_to(src)
                dest.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(path, dest)
    shutil.copytree(src / "strategy", SKILL / "strategy")
    shutil.copyfile(src / "LICENSE", SKILL / "LICENSE")

    lines = ["# Agency roster", "",
             f"{total} specialists from github.com/msitarzewski/agency-agents, commit {commit[:7]}.",
             "Written by scripts/sync.py. Each line: file | name | what it covers.", ""]
    for d, info in divisions.items():
        rows = [(p, meta) for p, meta in found[d] if meta]
        lines += [f"## {info['label']} ({len(rows)})", ""]
        lines += [f"- agents/{p.relative_to(src).as_posix()} | {m['name']} | {m['description']}" for p, m in rows]
        lines.append("")
    (SKILL / "INDEX.md").write_text("\n".join(lines), encoding="utf-8")
    print(f"{total} agents, commit {commit[:7]}")
    for path in skipped:
        print(f"skipped (no name or description): {path.relative_to(src)}")


if __name__ == "__main__":
    main()
