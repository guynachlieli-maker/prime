#!/usr/bin/env python3
"""WCAG contrast check for the dashboard's color tokens (dark AND light theme).

Catches the classic "black text on a black background" problem before anything is published.

    python check_contrast.py [path/to/dashboard.html]

Exit code 1 when a pair is below its threshold.
"""
import re
import sys
from pathlib import Path

DEFAULT = Path(__file__).resolve().parent.parent / "assets" / "dashboard.html"


def lum(hexv):
    h = hexv.lstrip("#")
    if len(h) == 3:
        h = "".join(c * 2 for c in h)
    r, g, b = (int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))
    f = lambda c: c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4
    return 0.2126 * f(r) + 0.7152 * f(g) + 0.0722 * f(b)


def ratio(a, b):
    la, lb = sorted((lum(a), lum(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


def tokens(block):
    return dict(re.findall(r"(--[\w-]+)\s*:\s*(#[0-9a-fA-F]{3,6})\b", block))


def block_after(css, marker):
    i = css.index(marker)
    start = css.rfind("{", 0, i)
    end = css.index("}", i)
    return css[start:end]


def main():
    html = Path(sys.argv[1] if len(sys.argv) > 1 else DEFAULT).read_text(encoding="utf-8")
    shared = tokens(html[html.index("KPI card gradients"):].split("}", 1)[0])
    themes = {"dark": tokens(block_after(html, "/*T:dark*/")), "light": tokens(block_after(html, "/*T:light*/"))}
    fails = 0
    for name, t in themes.items():
        t = {**shared, **t}
        print(f"== {name} theme")
        checks = []
        for fg in ("--text", "--muted"):
            for bg in ("--bg", "--bg2", "--surface", "--surface2"):
                checks.append((fg, bg, 4.5, "body text"))
        for fg in ("--a1", "--a2", "--a3", "--a4", "--a5", "--a6"):
            for bg in ("--bg", "--surface", "--surface2"):
                checks.append((fg, bg, 3.0, "accent / large text / graphics"))
        for i in range(1, 7):
            for stop in ("a", "b"):
                checks.append((f"--c{i}t", f"--c{i}{stop}", 4.5, f"KPI card {i}"))
        # text drawn on top of accent-colored fills (bars, avatars, podium, race) uses --ink
        for a in ("--a1", "--a2", "--a3", "--a4", "--a5", "--a6"):
            checks.append(("--ink", a, 4.5, "text on accent fill"))
        for fg, bg, need, what in checks:
            if fg not in t or bg not in t:
                print(f"  ! missing token {fg} or {bg}")
                fails += 1
                continue
            r = ratio(t[fg], t[bg])
            if r < need:
                fails += 1
                print(f"  FAIL {fg} {t[fg]} on {bg} {t[bg]} = {r:.2f} (< {need}) [{what}]")
        print(f"  checked {len(checks)} pairs")
    print("ALL GOOD" if not fails else f"{fails} problem(s)")
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
