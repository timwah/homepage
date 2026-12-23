#!/usr/bin/env python3
"""Build what ships: every deployed file, with comments and spacing stripped.

  ./build.py OUT_DIR

The sources stay readable and still run as they are (python3 -m http.server);
only the published copy is minified. Scripts and fonts are published as
assets/NAME.HASH.EXT, so a changed file always has a new address and no cache
can pair a new page with an old script. deploy.sh publishes this output and
check.py measures it, so what's checked is what ships.
"""
import hashlib
import re
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
ESBUILD = "esbuild@0.28.2"

# Everything that ships. A file not listed here is never published.
FILES = [
    "index.html", "script.js", "sw.js",
    "atkinson.woff2", "atkinson-italic.woff2",
    "favicon.svg", "og.png", "apple-touch-icon.png",
    "_headers", "robots.txt",
]

# Published under a name made from their contents, and cached for a year.
HASHED = ["script.js", "atkinson.woff2", "atkinson-italic.woff2"]


def esbuild(code, loader, *flags):
    cmd = ["npx", "-y", ESBUILD, "--minify", f"--loader={loader}", *flags]
    return subprocess.run(cmd, input=code, capture_output=True, text=True, check=True).stdout.strip()


def minify_script(code):
    # esbuild leaves template strings alone, so strip the shaders here. Line
    # breaks stay: GLSL needs them after a # directive.
    def shader(m):
        lines = (re.sub(r"//.*", "", line).strip() for line in m[0].splitlines())
        return "\n".join(line for line in lines if line)

    code = re.sub(r"(?<=const [vf]s = )`.*?`", shader, code, flags=re.S)
    return esbuild(code, "js", "--format=esm")


def minify_html(html):
    html = re.sub(r"<!--.*?-->", "", html, flags=re.S)
    html = re.sub(r"(?<=<style>).*?(?=</style>)", lambda m: esbuild(m[0], "css"), html, flags=re.S)
    html = re.sub(r"(?<=<script>).*?(?=</script>)", lambda m: esbuild(m[0], "js"), html, flags=re.S)
    # Drop indentation and blank lines; a line break still counts as a space.
    return "\n".join(line.strip() for line in html.splitlines() if line.strip())


MINIFY = {
    "index.html": minify_html,
    "script.js": minify_script,
    "sw.js": lambda code: esbuild(code, "js"),
}


def build(out):
    out = Path(out)
    for name in FILES:
        if name in MINIFY:
            (out / name).write_text(MINIFY[name]((ROOT / name).read_text()))
        else:
            shutil.copy(ROOT / name, out / name)

    (out / "assets").mkdir()
    users = [out / "index.html", out / "sw.js"]
    for name in HASHED:
        file = out / name
        digest = hashlib.sha256(file.read_bytes()).hexdigest()[:10]
        address = f"assets/{file.stem}.{digest}{file.suffix}"
        file.rename(out / address)
        for user in users:
            text = user.read_text()
            if name not in text:
                raise SystemExit(f"{user.name} doesn't mention {name}")
            user.write_text(text.replace(name, address))


if __name__ == "__main__":
    if len(sys.argv) != 2 or not Path(sys.argv[1]).is_dir():
        sys.exit(__doc__)
    build(sys.argv[1])
