# CLAUDE.md

Personal site for Tim Robles. Single-page, no build step, deployed to
Cloudflare Pages at https://timrobles.xyz.

Built end-to-end with Claude Code. This file documents conventions
that aren't obvious from the code.

## Project shape

- `index.html` — markup + inlined CSS + inlined `@font-face` + JSON-LD
  + preload/modulepreload hints. All visual styles and metadata live
  in `<head>`.
- `script.js` — raw WebGL wireframe torus. No library — procedural
  geometry, hand-written GLSL shaders, manual 4×4 matrix math.
  Mouse-driven positional parallax + very slow ambient rotation.
- `sw.js` — service worker. Stale-while-revalidate cache strategy +
  auto-reload on update. `__VERSION__` is replaced by `deploy.sh`
  with the git short hash, so every deploy invalidates the cache.
- `subset_fonts.py` — regenerates `jbm.woff2` / `jbm-italic.woff2`
  by re-downloading the full Latin subset from Google Fonts and then
  subsetting to just the characters used on the page (plus a safety
  margin). Run if you add copy with new glyphs that aren't covered.
  Drops hinting (not needed at our sizes) and unused tables, hits
  ~71% reduction vs the full Latin subset.
- `jbm.woff2` / `jbm-italic.woff2` — self-hosted JetBrains Mono
  (Latin subset, variable weight 400–500).
- `favicon.svg` — wireframe torus echoing the WebGL form.
- `og.png` (1200×630) / `apple-touch-icon.png` (180×180) — link-preview
  card + icon (iMessage, Slack, etc.). Generated from `og/*.html` by
  `./og/render.sh` (headless Chrome; the card reuses `script.js` with
  reduced motion forced). Re-run if copy or `--accent` changes — the
  `og/` sources carry their own copy of the accent.
- `_headers` — Cloudflare Pages cache + security headers (immutable
  1-year cache on fonts, short cache on HTML).
- `preview.html` — local-only Phone/Desktop preview frames, plus a Rotate
  mode (drag sideways to scrub the spin, read off `baseRotY` in degrees).
  Its opening angle is copied from `script.js`; keep them in step. Not in
  `deploy.sh`'s file list, so it never ships.
- `robots.txt` — explicit allow.
- `check.py` — the speed check (see "Speed" below). Not deployed.
- `deploy.sh` — wrangler-based explicit deploy. Runs `check.py` first and
  stops if it fails.

## Don't break these

- **CSS stays inlined in `index.html`.** No external stylesheet —
  inlining eliminates a render-blocking round trip. Edit inside the
  `<style>` block in `<head>`.
- **No 3D library — raw WebGL only.** We use ~5% of three.js, so
  hand-rolled the whole thing (~150 lines, ~9 KB). Don't reach for
  three.js / OGL / similar without a strong reason. If you add a new
  geometry, write a procedural generator alongside `makeTorusWireframe`.
- **Service worker uses `__VERSION__` placeholder, NOT a hard-coded
  version.** `deploy.sh` injects the git short hash at deploy time
  into a temp build dir, so cache invalidation is automatic per deploy.
  Don't manually edit `VERSION` in `sw.js`. SW registration is skipped
  on `localhost` / `127.0.0.1` so dev edits never get masked by SW
  cache — only production has SW caching.
- **Don't auto-deploy on git push.** Tim runs `./deploy.sh` manually
  when he wants changes live. Git is decoupled from deploys
  intentionally so incremental commits don't ship.
- **`--accent` CSS variable is the single source of truth for color.**
  It drives both the WebGL torus (read at runtime in script.js) and
  the SVG fallback. Don't hard-code accent hex values anywhere else.
- **Speed is the top priority.** How fast the page loads and shows
  content outranks any visual effect. See "Speed" below.
- **Apex is canonical.** `www.timrobles.xyz` 301-redirects to
  `timrobles.xyz` via a Cloudflare Redirect Rule. `<link rel="canonical">`
  in `index.html` agrees. Don't add www as a Pages custom domain.

## Speed

Run `./check.py` after every change to anything the page loads, before
calling the change done, and report the result. It enforces:

- Size over the wire: HTML 3.5 KB, script 5 KB, fonts 20 KB, 28 KB total.
- Nothing from another origin, and nothing that blocks the first paint.
- Lighthouse on a simulated phone (median of 3): first content within
  1.0 s, main content within 1.5 s, no layout shift.

If it fails, make the page faster. Don't raise a limit unless Tim agrees.
CPU time and the overall score only warn, because they vary with how busy
the computer is. Animation smoothness isn't measured; check it by eye.

## Workflow

Local preview:

```bash
python3 -m http.server 8765
```

Open http://localhost:8765 (or `/preview.html` for the site in a phone
frame, with a Desktop switch) — DeviceOrientation needs HTTPS in the wild
but localhost is exempt.

Deploy to production:

```bash
./deploy.sh
```

One-time setup: `npm install -g wrangler && wrangler login`. Pages
project name is `timrobles-home` on Cloudflare account
`personal account`.

## Visual + interaction conventions

- Mono body (JetBrains Mono); h1 same font at weight 500, tighter
  tracking (-0.04em).
- Italics for roles and descriptors ("Senior Director of Engineering,
  Data"). Bold (weight 500) for company/project names.
- Section labels: 12px uppercase, 0.08em tracking, 50% opacity.
- Content card: translucent (rgba(10,10,10,0.6)) with subtle blur,
  faint hairline border.
- Torus is lines only: never fill it or hide the far side. One light fixed
  in view space tints the lines as they turn; lines facing the viewer are
  stronger, far lines dimmer but still visible. Lines add light where
  they cross.
- Torus is anchored upper-left, scaled to feel abstract (extends past
  the viewport edges).
- Mouse parallax = position offset, NOT rotation. Max ±0.07 world units
  on desktop. Mobile has no input handlers (touch-drag was removed
  because it conflicted with scroll).
- Slow ambient drift always runs: linear rotation (~7 min/rev) + small
  sine wobble for organic easing.

## Original design constraints (from spec)

- Single column, max-width 640px, left-aligned (NOT centered).
- Dark only. No light mode toggle.
- No icons, emoji, decorative dividers, or "available for work" copy.
- No analytics scripts, no cookie banner.
- `prefers-reduced-motion` respected — renders a single static frame.
- Page is fully readable without JS (text is the primary content; the
  WebGL torus is purely decorative).
- WCAG AA contrast.
