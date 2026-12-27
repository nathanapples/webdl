"""Runs inside the gallery-dl virtualenv. Shows what profile templates produce for one item.

Reads {"meta": {...}, "tags": {tag: template}, "metadata": {field: template}} on stdin and prints
{"tags": {tag: {"text": str, "error": str}}, "metadata": {...}}.

It uses gallery-dl's own formatter and the same code that writes the tags, so formulas
("\\fF ...") come out exactly as they do in a download.
"""
import json
import re
import sys
from datetime import datetime

from gallery_dl import formatter

import gdl_tagger  # same folder

DATE = re.compile(r"\d{4}-\d\d-\d\d \d\d:\d\d:\d\d")


def revive(v):
    """Dates arrive as text; gallery-dl has real dates, which templates can format."""
    if isinstance(v, str) and DATE.fullmatch(v):
        try:
            return datetime.strptime(v, "%Y-%m-%d %H:%M:%S")
        except ValueError:
            pass
    return v


def problem(tmpl):
    try:
        formatter.parse(tmpl, "")
    except Exception as e:
        return f"{e.__class__.__name__}: {e}"
    return ""


def plain(tmpl, meta):
    try:
        return str(formatter.parse(tmpl).format_map(meta))
    except Exception:
        return ""


def main():
    spec = json.load(sys.stdin)
    meta = {k: revive(v) for k, v in (spec.get("meta") or {}).items()}
    meta["source_url"] = gdl_tagger.clean_url(str(meta.get("source_url") or ""))
    out = {"tags": {}, "metadata": {}}
    for tag, tmpl in (spec.get("tags") or {}).items():
        text = gdl_tagger.render(meta, {tag: tmpl}).get(tag, "")
        out["tags"][tag] = {"text": text, "error": "" if text else problem(str(tmpl))}
    for field, tmpl in (spec.get("metadata") or {}).items():
        out["metadata"][field] = {"text": plain(str(tmpl), meta), "error": problem(str(tmpl))}
    print(json.dumps(out))


if __name__ == "__main__":
    main()
