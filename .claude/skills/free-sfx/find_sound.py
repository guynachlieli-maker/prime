#!/usr/bin/env python3
"""Search and download sounds from the Free SFX Library (7,863 CC0 / public domain files).

Works with no clone of the repo: the catalog and the audio come from raw GitHub.
Inside a clone, it reads the local CATALOG.csv and copies the local files.

  find_sound.py search whoosh fast            # best matches, numbered
  find_sound.py search impact --max 1.5 -n 5  # only sounds up to 1.5 s
  find_sound.py get 1 3 --out ./sfx           # download results 1 and 3 of the last search
  find_sound.py get sounds/sfx-kit/whooshes/whoosh-fast-hard.wav --out ./sfx
  find_sound.py categories [word]             # list categories with counts
"""
import argparse
import csv
import json
import os
import re
import shutil
import sys
import time
import urllib.parse
import urllib.request

REPO = "Robj1925/free-sfx-library"
BRANCH = "main"
RAW = f"https://raw.githubusercontent.com/{REPO}/{BRANCH}/"
CACHE = os.path.join(os.path.expanduser("~"), ".cache", "free-sfx")
LAST = os.path.join(CACHE, "last-search.json")
MAX_AGE = 7 * 24 * 3600


def local_root():
    """The repo root when this script runs inside a clone, else None."""
    env = os.environ.get("FREE_SFX_LIBRARY")
    here = os.path.dirname(os.path.abspath(__file__))
    for root in filter(None, [env, os.path.join(here, "..", "..")]):
        if os.path.isfile(os.path.join(root, "CATALOG.csv")) and os.path.isdir(os.path.join(root, "sounds")):
            return os.path.abspath(root)
    return None


def catalog_path():
    root = local_root()
    if root:
        return os.path.join(root, "CATALOG.csv")
    os.makedirs(CACHE, exist_ok=True)
    path = os.path.join(CACHE, "CATALOG.csv")
    if not os.path.isfile(path) or time.time() - os.path.getmtime(path) > MAX_AGE:
        print("Downloading the catalog (1.4 MB)...", file=sys.stderr)
        urllib.request.urlretrieve(RAW + "CATALOG.csv", path + ".part")
        os.replace(path + ".part", path)
    return path


def load():
    with open(catalog_path(), newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def words(text):
    return [w for w in re.split(r"[^a-z0-9]+", text.lower()) if w]


def score(row, terms):
    name = os.path.splitext(os.path.basename(row["path"]))[0]
    name_w = set(words(name))
    cat_w = set(words(row["category"]))
    path_w = set(words(row["path"]))
    total = 0
    for t in terms:
        if t in name_w:
            total += 3
        elif t in cat_w:
            total += 2
        elif t in path_w:
            total += 1
        elif any(t in w for w in path_w):
            total += 0.5
        else:
            return 0  # every term must match somewhere
    return total


def fmt(row):
    return f"{float(row['duration_s'] or 0):6.2f}s  {row['category'][:28]:<28}  {row['path']}"


def cmd_search(a):
    terms = [t for q in a.query for t in words(q)]
    rows = load()
    hits = []
    for r in rows:
        d = float(r["duration_s"] or 0)
        if a.max is not None and d > a.max:
            continue
        if a.min is not None and d < a.min:
            continue
        if a.source and r["source"] != a.source:
            continue
        s = score(r, terms) if terms else 1
        if s:
            hits.append((s, -abs(d - 1.0), r))
    hits.sort(key=lambda h: (h[0], h[1]), reverse=True)
    top = [h[2] for h in hits[: a.n]]
    os.makedirs(CACHE, exist_ok=True)
    with open(LAST, "w") as f:
        json.dump([r["path"] for r in top], f)
    print(f"{len(hits)} matches for '{' '.join(terms)}', showing {len(top)}:")
    for i, r in enumerate(top, 1):
        print(f"{i:3}. {fmt(r)}")
    if top:
        print("Download with: find_sound.py get <numbers> --out <folder>")


def cmd_get(a):
    last = json.load(open(LAST)) if os.path.isfile(LAST) else []
    paths = []
    for item in a.items:
        if item.isdigit():
            i = int(item)
            if not 1 <= i <= len(last):
                sys.exit(f"No result {i} in the last search ({len(last)} results).")
            paths.append(last[i - 1])
        else:
            paths.append(item if item.startswith("sounds/") else "sounds/" + item)
    os.makedirs(a.out, exist_ok=True)
    root = local_root()
    for p in paths:
        dest = os.path.join(a.out, os.path.basename(p))
        if root and os.path.isfile(os.path.join(root, p)):
            shutil.copyfile(os.path.join(root, p), dest)
        else:
            url = RAW + urllib.parse.quote(p)
            urllib.request.urlretrieve(url, dest)
        print(dest)


def cmd_categories(a):
    counts = {}
    for r in load():
        key = f"{r['source']}/{r['category']}"
        counts[key] = counts.get(key, 0) + 1
    word = (a.word or "").lower()
    for k, v in sorted(counts.items()):
        if word in k.lower():
            print(f"{v:5}  {k}")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("search", help="find sounds by words")
    s.add_argument("query", nargs="*")
    s.add_argument("-n", type=int, default=10, help="results to show (default 10)")
    s.add_argument("--max", type=float, help="longest duration in seconds")
    s.add_argument("--min", type=float, help="shortest duration in seconds")
    s.add_argument("--source", help="only this source folder, e.g. sfx-kit")
    s.set_defaults(fn=cmd_search)
    g = sub.add_parser("get", help="download sounds by result number or path")
    g.add_argument("items", nargs="+")
    g.add_argument("--out", default="sfx", help="folder to save into (default ./sfx)")
    g.set_defaults(fn=cmd_get)
    c = sub.add_parser("categories", help="list categories with counts")
    c.add_argument("word", nargs="?")
    c.set_defaults(fn=cmd_categories)
    a = ap.parse_args()
    a.fn(a)


if __name__ == "__main__":
    main()
