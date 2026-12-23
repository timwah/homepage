#!/usr/bin/env python3
"""
Build atkinson.woff2 and atkinson-italic.woff2: Atkinson Hyperlegible Next
from Google Fonts, cut down to the weights and characters the page uses
plus a safety margin of common alphanumerics + punctuation.

Needs fontTools:  pip install fonttools brotli
Run from the project root:  ./subset_fonts.py

If the output changes, rename the files (here and wherever they're
referenced): they're served with a 1-year immutable cache.
"""
import html
import re
import urllib.request
from pathlib import Path

from fontTools.subset import Options, Subsetter
from fontTools.ttLib import TTFont
from fontTools.varLib import instancer

ROOT = Path(__file__).parent
FAMILY = "Atkinson+Hyperlegible+Next"

# Upright covers a weight range; italic is only ever used at 400.
FONTS = {
    "atkinson.woff2": (f"{FAMILY}:wght@400..500", (400, 500)),
    "atkinson-italic.woff2": (f"{FAMILY}:ital,wght@1,400", 400),
}

# Safety margin so small copy tweaks don't break.
SAFETY_CHARS = (
    " "
    "0123456789"
    "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
    "abcdefghijklmnopqrstuvwxyz"
    ".,;:!?'\"()/-&@%+#$"
    "—–·…’‘“”"
)

# Google serves woff2 only to browsers it recognises.
USER_AGENT = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 Chrome/120.0 Safari/537.36"


def fetch(url: str) -> bytes:
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    return urllib.request.urlopen(request, timeout=30).read()


def page_chars() -> set[str]:
    """Every character in the page's visible text."""
    page = (ROOT / "index.html").read_text()
    page = re.sub(r"(?s)<(script|style)\b[^>]*>.*?</\1>|<!--.*?-->", "", page)
    return set(html.unescape(re.sub(r"<[^>]+>", "", page)))


def build(name: str, query: str, weight, text: str) -> None:
    css = fetch(f"https://fonts.googleapis.com/css2?family={query}").decode()
    url = re.search(r"/\* latin \*/.*?url\((https:[^)]+)\)", css, re.S)[1]
    path = ROOT / name
    path.write_bytes(fetch(url))

    font = TTFont(path)
    if "fvar" in font:
        font = instancer.instantiateVariableFont(font, {"wght": weight})
    options = Options()
    options.hinting = False
    options.layout_features = ["kern", "liga"]
    options.name_IDs = []
    subsetter = Subsetter(options)
    subsetter.populate(text=text)
    subsetter.subset(font)
    font.flavor = "woff2"
    font.save(path)
    print(f"  {name}: {path.stat().st_size:,} bytes")


def main() -> None:
    text = "".join(sorted(page_chars() | set(SAFETY_CHARS)))
    print(f"{len(text)} characters")
    for name, (query, weight) in FONTS.items():
        build(name, query, weight, text)


if __name__ == "__main__":
    main()
