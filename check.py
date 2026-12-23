#!/usr/bin/env python3
"""Speed and accessibility check. Run after every change; deploy.sh runs it before every deploy.

  ./check.py           everything (about a minute)
  ./check.py --quick   file checks only (instant)

Both look at the minified copy build.py makes, which is what ships.

1. File checks: size budgets, and nothing that delays the first paint.
2. Lighthouse, simulated mid-range phone on slow 4G: median of three runs.
   Fails on how soon content shows and whether it moves. CPU time and the
   overall score depend on how busy this computer is, so they only warn.
3. Lighthouse accessibility: any failed audit blocks. It judges text against
   the plain card, not the torus lines behind it, and tools only catch some
   problems, so passing isn't proof the page is accessible.

Exits non-zero on any failure. Raising a limit is a decision to make the
page slower: do it on purpose, not to get a change through.
"""
import functools
import gzip
import http.server
import json
import re
import statistics
import subprocess
import sys
import tempfile
import threading
from html.parser import HTMLParser
from pathlib import Path

from build import build

# Bytes over the wire (gzip for text; fonts are already compressed).
BUDGETS = {"html": 3_500, "js": 3_000, "fonts": 20_000, "total": 24_000}

RUNS = 3
# Lighthouse audit: (limit, blocks?)
LIMITS = {
    "first-contentful-paint": (1_000, True),  # ms
    "largest-contentful-paint": (1_500, True),  # ms
    "cumulative-layout-shift": (0.01, True),
    "total-blocking-time": (150, False),  # ms
}
MIN_SCORE = 95

failures = []


def report(ok, text, blocks=True):
    print(f"  {'ok  ' if ok else 'FAIL' if blocks else 'warn'}  {text}")
    if not ok and blocks:
        failures.append(text)


class Page(HTMLParser):
    """Collects what the browser loads for the page, and what blocks paint."""

    LOADING_RELS = {"stylesheet", "preload", "modulepreload", "icon", "preconnect", "dns-prefetch"}

    def __init__(self):
        super().__init__()
        self.loads, self.preloads, self.blocking = [], set(), []
        self.in_head = False

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        rels = set((a.get("rel") or "").split())
        if tag == "head":
            self.in_head = True
        if tag == "link" and rels & self.LOADING_RELS:
            self.loads.append(a.get("href") or "")
            if "preload" in rels:
                self.preloads.add(a.get("href"))
            if "stylesheet" in rels:
                self.blocking.append(f"external stylesheet {a.get('href')}")
        elif tag == "script":
            if a.get("src"):
                self.loads.append(a["src"])
            deferred = a.get("type") in ("module", "application/ld+json") or (
                a.get("src") and ("defer" in a or "async" in a)
            )
            if not deferred and (a.get("src") or self.in_head):
                self.blocking.append(f"blocking script {a.get('src') or '(inline, in head)'}")
        elif tag in ("img", "iframe", "source", "video", "audio", "embed"):
            self.loads += [a[k] for k in ("src", "srcset", "poster") if a.get(k)]

    def handle_endtag(self, tag):
        if tag == "head":
            self.in_head = False


def wire_size(path):
    data = path.read_bytes()
    return len(data) if path.suffix in (".woff2", ".png") else len(gzip.compress(data))


def check_files(site):
    print("Files")
    html = (site / "index.html").read_text()
    page = Page()
    page.feed(html)
    css_urls = re.findall(r"url\(\s*['\"]?([^'\")]+)", html)
    # og.png and apple-touch-icon.png aren't fetched on a page view.
    loads = sorted(set(page.loads + css_urls))

    external = [u for u in loads if re.match(r"(https?:)?//", u)]
    local = [u.lstrip("/") for u in loads if u not in external and not u.startswith("data:")]
    script = "".join((site / u).read_text() for u in local if u.endswith(".js") and (site / u).is_file())
    if re.search(r"\bimport\b[\s(]|\bfetch\(|XMLHttpRequest|https?://", script):
        external.append("a request or import in a script")
    report(not external, "nothing loaded from elsewhere" + "".join(f": {u}" for u in external))

    if "@import" in html:
        page.blocking.append("CSS @import")
    report(not page.blocking, "nothing blocks the first paint" + "".join(f": {b}" for b in page.blocking))

    faces = re.findall(r"@font-face\s*{[^}]*}", html)
    report(all(re.search(r"font-display:\s*swap", f) for f in faces), "text shows before its font loads")
    fonts = {u for u in local if u.endswith(".woff2")}
    report(fonts <= page.preloads, "fonts are preloaded")

    lost = [u for u in local if not (site / u).is_file()]
    report(not lost, "every file it needs is published" + "".join(f": {u}" for u in lost))

    sizes = {"html": wire_size(site / "index.html"), "js": 0, "fonts": 0, "total": 0}
    for u in local:
        if (site / u).is_file():
            size = wire_size(site / u)
            sizes["total"] += size
            if u.endswith(".js"):
                sizes["js"] += size
            elif u in fonts:
                sizes["fonts"] += size
    sizes["total"] += sizes["html"]
    for name, limit in BUDGETS.items():
        report(sizes[name] <= limit, f"{name}: {sizes[name] / 1000:.1f} KB (limit {limit / 1000:g} KB)")


class GzipHandler(http.server.SimpleHTTPRequestHandler):
    """Serves the site compressed, as Cloudflare does."""

    def do_GET(self):
        path = Path(self.translate_path(self.path))
        path = path / "index.html" if path.is_dir() else path
        if not path.is_file():
            return self.send_error(404)
        body = path.read_bytes()
        self.send_response(200)
        self.send_header("Content-Type", self.guess_type(str(path)))
        if path.suffix in (".html", ".js", ".svg"):
            body = gzip.compress(body)
            self.send_header("Content-Encoding", "gzip")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *args):
        pass


def lighthouse(url):
    cmd = ["npx", "-y", "lighthouse@12", url, "--quiet", "--output=json",
           "--only-categories=performance,accessibility", "--no-enable-error-reporting",
           "--chrome-flags=--headless=new"]
    out = subprocess.run(cmd, capture_output=True, text=True, timeout=180)
    if out.returncode:
        raise RuntimeError(out.stderr.strip()[-500:])
    result = json.loads(out.stdout)
    if result.get("runtimeError"):
        raise RuntimeError(result["runtimeError"]["message"])
    return result


def check_lighthouse(site):
    print(f"\nLighthouse, simulated phone, median of {RUNS}")
    handler = functools.partial(GzipHandler, directory=str(site))
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        # One at a time: parallel runs would slow each other down.
        runs = [lighthouse(f"http://127.0.0.1:{server.server_port}/") for _ in range(RUNS)]
    except (OSError, RuntimeError, ValueError, subprocess.TimeoutExpired) as e:
        report(False, f"Lighthouse did not run (needs Node and Chrome): {e}")
        return
    finally:
        server.shutdown()

    for audit, (limit, blocks) in LIMITS.items():
        value = statistics.median(r["audits"][audit]["numericValue"] for r in runs)
        shown = f"{value:.3f} (limit {limit})" if limit < 1 else f"{value:.0f} ms (limit {limit} ms)"
        report(value <= limit, f"{runs[0]['audits'][audit]['title']}: {shown}", blocks)
    score = statistics.median(r["categories"]["performance"]["score"] * 100 for r in runs)
    report(score >= MIN_SCORE, f"Score: {score:.0f} (want {MIN_SCORE}+)", blocks=False)

    print("\nAccessibility")
    a11y = runs[0]["categories"]["accessibility"]
    audits = [runs[0]["audits"][ref["id"]] for ref in a11y["auditRefs"]]
    failed = [a for a in audits if a["scoreDisplayMode"] == "error" or (a["score"] is not None and a["score"] < 1)]
    for a in failed:
        where = [i["node"]["selector"] for i in a.get("details", {}).get("items", []) if "node" in i]
        report(False, f"{a['title']} {', '.join(where)}")
    if a11y["score"] is None:
        report(False, "Accessibility was not scored")
    elif not failed:
        report(True, f"Score: {a11y['score'] * 100:.0f}, no failed audits")


if __name__ == "__main__":
    if set(sys.argv[1:]) - {"--quick"}:
        sys.exit(__doc__)
    with tempfile.TemporaryDirectory() as out:
        site = Path(out)
        build(site)
        check_files(site)
        if "--quick" not in sys.argv:
            check_lighthouse(site)
    print(f"\n{len(failures)} failed." if failures else "\nAll good.")
    sys.exit(bool(failures))
