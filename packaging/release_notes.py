#!/usr/bin/env python3
"""The release's own text, from app/whatsnew.json: what's new in English for the release page, and the same notes in
all the app's languages in a hidden block. A copy of the app that has this update waiting reads the block and shows
the notes in its update window (glintmail_app.release_notes).

    python packaging/release_notes.py 0.12.1 > notes.md

It stops when whatsnew.json is for another version: write the new notes before the tag.
"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def text(d):
    out = ["## What's new in %s" % d["version"], ""]
    for s in d["sections"]:
        if s.get("title"):
            out += ["### " + s["title"]["en"], ""]
        out += ["- " + i["en"] for i in s["items"]] + [""]
    # the block stays one HTML comment: no "--" inside it (JSON reads - as "-")
    block = json.dumps(d, ensure_ascii=False, separators=(",", ":")).replace("-", "\\u002d")
    out += ["<!-- glintmail-whatsnew", block, "-->", ""]
    # the same block under Ragdoll Mail's name: its 0.15.0 update window reads only that one
    out += ["<!-- ragdoll-whatsnew", block, "-->", ""]
    return "\n".join(out)


def main():
    version = sys.argv[1].lstrip("v") if len(sys.argv) > 1 else ""
    with open(os.path.join(ROOT, "app", "whatsnew.json"), encoding="utf-8") as f:
        d = json.load(f)
    if d.get("version") != version:
        sys.exit("app/whatsnew.json is for %s, not %s: write what's new in %s first" % (d.get("version"), version, version))
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stdout.write(text(d))


if __name__ == "__main__":
    main()
