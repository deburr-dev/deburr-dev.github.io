#!/usr/bin/env python3
"""Render favicon.svg (light/dark aware), favicon-32.png, apple-touch-icon.png and og.png.

    uv run --with playwright python scripts/make_raster.py

Needs Chromium; set PLAYWRIGHT_CHROMIUM to an executable if Playwright's own is missing.
Run scripts/make_logo.py first. Outputs are committed.
"""
import os, re
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
A = ROOT / "assets"
icon = (A / "brand/deburr-icon.svg").read_text()
icon_dark = (A / "brand/deburr-icon-dark.svg").read_text()

# favicon.svg: one file, colours switch with the browser theme
ink, hot = "#27313D", "#D93A14"
body = re.search(r"</title>(.*)</svg>", icon, re.S).group(1).replace(f'fill="{ink}"', 'class="i"').replace(f'fill="{hot}"', 'class="h"')
(A / "favicon.svg").write_text(
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64"><title>deburr</title>'
    '<style>.i{fill:#27313D}.h{fill:#D93A14}@media (prefers-color-scheme:dark){.i{fill:#E4EAF0}.h{fill:#FF6B45}}</style>'
    f'{body}</svg>\n')

logo = (A / "brand/deburr-logo.svg").read_text()
mono = "'DejaVu Sans Mono',monospace"
og = f"""<!doctype html><html><body style="margin:0;width:1200px;height:630px;background:#F5F7F9;color:#1D2630;
font-family:system-ui,sans-serif;display:flex;flex-direction:column;justify-content:center;padding:0 72px;box-sizing:border-box">
<div style="height:84px;width:auto">{logo.replace('<svg ', '<svg height="84" ', 1)}</div>
<h1 style="font-size:66px;line-height:1.08;letter-spacing:-.04em;margin:30px 0 14px;font-weight:700">Take the burrs off your config.</h1>
<p style="font-size:27px;margin:0 0 30px;color:#47525F">A linter for dotfiles that knows which version you run. Pre-release.</p>
<pre style="margin:0;background:#fff;border:1px solid #7B8794;border-left:5px solid #D93A14;border-radius:6px;padding:16px 22px;font:21px/1.5 {mono};white-space:pre">
<b style="color:#BF300F">error[DBR-K001]</b>: unknown key `scrollof` in [editor]
 <span style="color:#1B5B93">--&gt;</span> helix/config.toml:4:1
<span style="color:#1B5B93">4 |</span> scrollof = 5
  <span style="color:#1B5B93">|</span> <b style="color:#BF300F">^^^^^^^^</b> not a helix 25.07 key</pre></body></html>"""

exe = os.environ.get("PLAYWRIGHT_CHROMIUM")
with sync_playwright() as p:
    b = p.chromium.launch(executable_path=exe) if exe else p.chromium.launch()
    t = b.new_page(viewport={"width": 1200, "height": 630}); t.set_content(og); t.screenshot(path=str(A / "og.png"))
    for size, name, pad in ((32, "favicon-32.png", 0), (180, "apple-touch-icon.png", 24)):
        t = b.new_page(viewport={"width": size, "height": size})
        bg = "#F5F7F9" if pad else "transparent"
        t.set_content(f'<body style="margin:0;background:{bg};padding:{pad}px;box-sizing:border-box;height:{size}px"><img src="data:image/svg+xml;utf8,{icon.replace("#","%23")}" width="{size-2*pad}" height="{size-2*pad}"></body>')
        t.screenshot(path=str(A / name), omit_background=not pad)
    b.close()
print("ok")
