#!/usr/bin/env python3
"""Refresh this skill from a clone of
github.com/liangdabiao/Claude-Code-Stock-Deep-Research-Agent.

Usage: python3 sync.py <path-to-clone>

Replaces upstream/ with the stock workflow files, unchanged except that each
SKILL.md is renamed to GUIDE.md so it is not picked up as a separate skill.
SKILL.md in this folder is written by hand and is left alone.
"""
import shutil
import subprocess
import sys
from pathlib import Path

SKILL = Path(__file__).resolve().parent.parent
PARTS = ["stock-question-refiner", "stock-research-executor",
         "citation-validator", "synthesizer", "got-controller"]


def main():
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    src = Path(sys.argv[1]).resolve()
    # Upstream ships the folder as "1.claude"; accept a corrected name too.
    root = next((src / n for n in ("1.claude", ".claude") if (src / n / "skills").is_dir()), None)
    if root is None:
        sys.exit(f"No skills folder found in {src}")
    missing = [p for p in PARTS if not (root / "skills" / p / "SKILL.md").is_file()]
    if missing:
        sys.exit(f"Missing in the clone: {', '.join(missing)}")
    commit = subprocess.run(["git", "-C", str(src), "rev-parse", "HEAD"],
                            capture_output=True, text=True, check=True).stdout.strip()

    out = SKILL / "upstream"
    shutil.rmtree(out, ignore_errors=True)
    for part in PARTS:
        (out / part).mkdir(parents=True)
        for f in sorted((root / "skills" / part).glob("*.md")):
            name = "GUIDE.md" if f.name == "SKILL.md" else f.name
            shutil.copyfile(f, out / part / name)
    shutil.copyfile(root / "commands" / "stock-research.md", out / "COMMAND.md")
    (out / "COMMIT").write_text(commit + "\n", encoding="utf-8")
    print(f"Copied {len(list(out.rglob('*.md')))} files from {commit[:7]}")


if __name__ == "__main__":
    main()
