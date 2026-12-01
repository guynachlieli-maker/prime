#!/usr/bin/env python3
"""Inject stats.json into the dashboard template -> a single self-contained HTML file.

    python build_dashboard.py stats.json -o wrapped.html [--title "Group name"]
"""
import argparse
import json
import re
from pathlib import Path

TEMPLATE = Path(__file__).resolve().parent.parent / "assets" / "dashboard.html"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("stats")
    ap.add_argument("-o", "--out", default="wrapped.html")
    ap.add_argument("--title")
    ap.add_argument("--template", default=str(TEMPLATE))
    ap.add_argument("--artifact", action="store_true",
                    help="emit a page fragment for the Artifact tool (it adds its own doctype/head/body skeleton)")
    a = ap.parse_args()

    data = json.loads(Path(a.stats).read_text(encoding="utf-8"))
    if a.title:
        data["meta"]["title"] = a.title
    blob = json.dumps(data, ensure_ascii=False, separators=(",", ":"))
    # keep the JSON safe inside a <script> element
    blob = blob.replace("</", "<\\/").replace("\u2028", "\\u2028").replace("\u2029", "\\u2029")
    html = Path(a.template).read_text(encoding="utf-8")
    if "/*__DATA__*/null" not in html:
        raise SystemExit("template is missing the /*__DATA__*/null placeholder")
    html = html.replace("/*__DATA__*/null", blob, 1)
    title = re.escape("Group Wrapped")
    html = re.sub(r"<title>" + title + "</title>", lambda _m: "<title>" + re.sub(r"[<>&]", "", data["meta"]["title"]) + ("" if data["meta"].get("lang") == "he" else " Wrapped") + "</title>", html, count=1)
    if a.artifact:
        # keep <title>, <link>, <style>, body content; drop the document wrapper the publisher supplies
        html = re.sub(r"(?is)<!doctype[^>]*>|</?html[^>]*>|</?head>|</?body[^>]*>|<meta charset[^>]*>|<meta name=\"viewport\"[^>]*>", "", html)
        html = html.strip() + "\n"
    Path(a.out).write_text(html, encoding="utf-8")
    print(f"wrote {a.out} ({len(html) / 1024:.0f} KB)")


if __name__ == "__main__":
    main()
