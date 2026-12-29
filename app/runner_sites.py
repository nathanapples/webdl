"""Runs inside an engine's virtualenv. Prints which sites that engine has support for.

usage: runner_sites.py gallery-dl | yt-dlp

Prints {"hosts": [...], "patterns": [...]}. Neither engine keeps a list of domains, so the hosts are
those of the example links that come with every extractor, checked against the extractor's own link
pattern. The patterns (unescaped) are for domains no example uses.
"""
import json
import os
import re
import sys
from urllib.parse import urlparse

# Extractors for "any page" or "any file" say nothing about a site.
CATCH_ALL = {"generic", "directlink", "ytdl", "recursive", "noop"}


def host(url):
    try:
        return (urlparse(url).hostname or "").lower().removeprefix("www.")
    except ValueError:
        return ""


def plain(pattern):
    # verbose patterns: drop comments and line breaks
    return re.sub(r"\s+", "", re.sub(r"\s#[^\n]*", "", pattern)).replace("\\", "").lower()


def gallery_dl():
    from gallery_dl import extractor
    for cls in extractor.extractors():
        if cls.category in CATCH_ALL or cls.__module__.rpartition(".")[2] in CATCH_ALL:
            continue
        pat = getattr(cls.pattern, "pattern", cls.pattern)
        yield pat, [cls.example] if getattr(cls, "example", "") else []


def yt_dlp():
    os.environ["YTDLP_NO_LAZY_EXTRACTORS"] = "1"   # the lazy ones have no example links
    from yt_dlp.extractor import gen_extractor_classes
    for cls in gen_extractor_classes():
        if cls.__name__ == "GenericIE":
            continue
        pats = cls._VALID_URL if isinstance(cls._VALID_URL, (list, tuple)) else [cls._VALID_URL]
        pats = [p for p in pats if isinstance(p, str)]
        try:
            urls = [t["url"] for t in cls.get_testcases(include_onlymatching=True)]
        except Exception:
            urls = []
        for p in pats:
            yield p, [u for u in urls if re.match(p, u)]


def main(tool):
    hosts, patterns = set(), []
    for pattern, urls in gallery_dl() if tool == "gallery-dl" else yt_dlp():
        patterns.append(plain(pattern))
        hosts.update(host(u) for u in urls)
    print(json.dumps({"hosts": sorted(hosts - {""}), "patterns": patterns}))


if __name__ == "__main__":
    main(sys.argv[1])
