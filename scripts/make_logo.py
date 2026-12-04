#!/usr/bin/env python3
"""Generate the deburr logo candidates and the chosen brand assets.

    uv run --with fonttools python scripts/make_logo.py

Writes assets/logo-candidates/*.svg (+ contact sheet) and assets/brand/*.svg.
The wordmark is outlined from DejaVu Sans Mono Bold so the SVG needs no font.
"""
from pathlib import Path
from fontTools.ttLib import TTFont
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen

ROOT = Path(__file__).resolve().parents[1]
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf"

LIGHT = dict(ink="#27313D", hot="#D93A14")   # steel, filing-spark vermilion
DARK = dict(ink="#E4EAF0", hot="#FF6B45")

# 64x64 grid. Chamfer = the corner cut off; chip = that corner, displaced.
def mark_a(c):  # outline part, chip beside it
    return f'''<g transform="translate(.5 7.5)" fill="none" stroke="{c['ink']}" stroke-width="5" stroke-linejoin="miter">
<path d="M10.5 10.5H34L45.5 22V45.5H10.5Z"/></g>
<path transform="translate(.5 7.5)" d="M41 1.5H55V15.5Z" fill="{c['hot']}"/>'''

def mark_b(c):  # solid part, bottom-right chamfer, the chip fallen away, span underline
    return f'''<g transform="translate(3 1)"><path d="M6 4H50V34L36 48H6Z" fill="{c['ink']}"/>
<path d="M56 40V54H42Z" fill="{c['hot']}"/>
<path d="M6 53H35V58H6Z" fill="{c['hot']}"/></g>'''

def mark_c(c):  # a full stop with a nick, and the span
    return f'''<path d="M10 8H54V40H34L28 46H10Z" fill="{c['ink']}"/>
<path d="M28 46L34 40V46Z" fill="{c['hot']}"/>
<path d="M10 54H54V60H10Z" fill="{c['hot']}"/>'''

def mark_d(c):  # three carets: the underline as the whole mark
    ch = lambda x: f'<path d="M{x} 44L{x+9} 26L{x+18} 44" fill="none" stroke="{c["hot"]}" stroke-width="6" stroke-linejoin="miter" stroke-linecap="butt"/>'
    return f'''<path d="M8 8H46L56 18V34H8Z" fill="{c['ink']}"/>
{ch(7)}{ch(23)}{ch(39)}'''

def wordmark(c, underline=True):
    f = TTFont(FONT); gs = f.getGlyphSet(); cmap = f.getBestCmap()
    upm = f["head"].unitsPerEm; adv = f["hmtx"]["d"][0]
    size = 46; s = size / upm; out = []
    for i, ch in enumerate("deburr"):
        pen = SVGPathPen(gs)
        tp = TransformPen(pen, (s, 0, 0, -s, i * adv * s, 0))
        gs[cmap[ord(ch)]].draw(tp)
        out.append(pen.getCommands())
    width = 6 * adv * s
    ul = ""
    if underline:  # the span under "burr"
        x0 = 2 * adv * s + 1
        ul = f'<path d="M{x0:.1f} 9H{width-1:.1f}V14H{x0:.1f}Z" fill="{c["hot"]}"/>'
    return f'<g fill="{c["ink"]}"><path d="{" ".join(out)}"/></g>{ul}', width

def svg(mark, c, word=True, title="deburr"):
    if not word:
        return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64" role="img"><title>{title}</title>{mark(c)}</svg>\n'
    w, ww = wordmark(c)
    total = 64 + 10 + ww
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {total:.0f} 64" role="img"><title>{title}</title>'
            f'{mark(c)}<g transform="translate(74 43)">{w}</g></svg>\n')

cands = {"a-chamfer-outline": mark_a, "b-solid-chip-span": mark_b, "c-full-stop-nick": mark_c, "d-carets": mark_d}
cdir = ROOT / "assets/logo-candidates"
for name, fn in cands.items():
    (cdir / f"{name}.svg").write_text(svg(fn, LIGHT))
    (cdir / f"{name}-dark.svg").write_text(svg(fn, DARK))

# contact sheet: each candidate at 128, 32 and 16 px, light and dark
cells = []
for i, (name, fn) in enumerate(cands.items()):
    for j, (bg, c) in enumerate(((" #F4F6F8", LIGHT), ("#161B22", DARK))):
        x = j * 330; y = i * 170
        cells.append(f'<rect x="{x}" y="{y}" width="330" height="170" fill="{bg.strip()}"/>')
        cells.append(f'<g transform="translate({x+16} {y+16})"><svg width="110" height="110" viewBox="0 0 64 64">{fn(c)}</svg></g>')
        cells.append(f'<g transform="translate({x+160} {y+16})"><svg width="32" height="32" viewBox="0 0 64 64">{fn(c)}</svg></g>')
        cells.append(f'<g transform="translate({x+210} {y+16})"><svg width="16" height="16" viewBox="0 0 64 64">{fn(c)}</svg></g>')
        w, ww = wordmark(c); sc = 0.9
        cells.append(f'<g transform="translate({x+16} {y+158}) scale({sc})">{w}</g>')
        cells.append(f'<text x="{x+160}" y="{y+90}" font-family="monospace" font-size="12" fill="{c["ink"]}">{name[:1].upper()}</text>')
(cdir / "contact-sheet.svg").write_text(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 660 680" width="660" height="680">{"".join(cells)}</svg>\n')

# chosen: B
bdir = ROOT / "assets/brand"
for suffix, c in (("", LIGHT), ("-dark", DARK)):
    (bdir / f"deburr-icon{suffix}.svg").write_text(svg(mark_b, c, word=False))
    (bdir / f"deburr-logo{suffix}.svg").write_text(svg(mark_b, c))
print("ok")
