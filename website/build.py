#!/usr/bin/env python3
"""Render the static site into public/ (stdlib only), then check it.

    python3 website/build.py            # build + check
    python3 website/build.py --check    # check only (builds into a temp dir)
    python3 -m http.server 8000 --bind 127.0.0.1 --directory public

Pages are website/pages/*.html: a few `key: value` header lines, a blank line,
then the body. The build adds the layout, heading anchors and the checks in
check(): internal links and anchors resolve, one h1, alt text, no third-party
requests, size budgets, and WCAG contrast of every text/background pair in
assets/site.css. CI never runs this; publish.py uploads the result.
"""
import hashlib, html, json, re, shutil, subprocess, sys, tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "website"
SITE = "https://deburr-dev.github.io"
REPO = "https://github.com/deburr-dev/deburr"
NAV = [("index.html", "Overview"), ("getting-started.html", "Getting started"),
       ("tools.html", "Tools"), ("rules.html", "Rules"),
       ("design.html", "Design"), ("roadmap.html", "Roadmap"), ("contributing.html", "Contributing")]
HTML_BUDGET = 40_000   # bytes per page, uncompressed


def read_page(path):
    head, _, body = path.read_text().partition("\n\n")
    meta = dict(line.split(": ", 1) for line in head.splitlines())
    return meta, body


def slug(text):
    return re.sub(r"[^a-z0-9]+", "-", re.sub(r"<[^>]+>", "", text).lower()).strip("-")


def anchors(body):
    """Give every h2/h3 an id and a permalink."""
    def sub(m):
        tag, attrs, inner = m.groups()
        idm = re.search(r'id="([^"]+)"', attrs)
        i = idm.group(1) if idm else slug(inner)
        if not idm:
            attrs += f' id="{i}"'
        return f'<{tag}{attrs}>{inner}<a class="anchor" href="#{i}" aria-label="Link to this section">#</a></{tag}>'
    return re.sub(r"<(h[23])([^>]*)>(.*?)</\1>", sub, body, flags=re.S)


def layout(name, meta, body):
    title = meta["title"]
    full = title if name == "index.html" else f"{title} · deburr"
    desc = html.escape(meta["description"], quote=True)
    current = ' aria-current="page"'
    nav = "".join(
        f'<li><a href="{href}"{current if href == name else ""}>{label}</a></li>'
        for href, label in NAV)
    url = f"{SITE}/" if name == "index.html" else f"{SITE}/{name}"
    base = f'<base href="{SITE}/">\n' if name == "404.html" else ""
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
{base}<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{html.escape(full)}</title>
<meta name="description" content="{desc}">
<meta name="color-scheme" content="light dark">
<link rel="canonical" href="{url}">
<link rel="icon" href="assets/favicon.svg" type="image/svg+xml">
<link rel="icon" href="assets/favicon-32.png" sizes="32x32" type="image/png">
<link rel="apple-touch-icon" href="assets/apple-touch-icon.png">
<link rel="stylesheet" href="assets/site.css">
<script src="assets/theme.js"></script>
<meta property="og:type" content="website">
<meta property="og:site_name" content="deburr">
<meta property="og:title" content="{html.escape(full, quote=True)}">
<meta property="og:description" content="{desc}">
<meta property="og:url" content="{url}">
<meta property="og:image" content="{SITE}/assets/og.png">
<meta property="og:image:alt" content="deburr: take the burrs off your config. A mock-up diagnostic with the mistyped key underlined.">
<meta name="twitter:card" content="summary_large_image">
</head>
<body>
<a class="skip" href="#main">Skip to content</a>
<header class="site-header"><div class="wrap bar">
<a class="brand" href="index.html"><img class="logo-light" src="assets/brand/deburr-icon.svg" width="28" height="28" alt=""><img class="logo-dark" src="assets/brand/deburr-icon-dark.svg" width="28" height="28" alt="">deburr</a>
<label class="theme" hidden>Theme <select id="theme-select"><option value="system">System</option><option value="light">Light</option><option value="dark">Dark</option></select></label>
<nav class="site-nav" aria-label="Main"><ul>{nav}<li><a href="{REPO}">GitHub</a></li></ul></nav>
</div></header>
<main id="main" class="wrap">
{anchors(body)}
</main>
<footer class="site-footer"><div class="wrap">
<ul><li><a href="{REPO}">Source on GitHub</a></li><li><a href="contributing.html">Contributing</a></li><li><a href="roadmap.html">Roadmap</a></li></ul>
<p class="small" style="margin-top:12px"><a href="getting-started.html#install">Install deburr for Linux x86_64.</a> This site sets no cookies, loads nothing from other hosts and runs no analytics. The only script remembers your theme choice in this browser.</p>
</div></footer>
</body>
</html>
"""


def build(out):
    if out.exists():
        shutil.rmtree(out)
    shutil.copytree(SRC / "assets", out / "assets")
    shutil.copytree(ROOT / "assets" / "brand", out / "assets" / "brand")
    shutil.copyfile(ROOT / "install.sh", out / "install.sh")
    for f in ("og.png", "favicon.svg", "favicon-32.png", "apple-touch-icon.png"):
        shutil.copy(ROOT / "assets" / f, out / "assets" / f)
    names = []
    for src in sorted((SRC / "pages").glob("*.html")):
        meta, body = read_page(src)
        (out / src.name).write_text(layout(src.name, meta, body))
        names.append(src.name)
    pages = [n for n in names if n != "404.html"]
    (out / ".nojekyll").touch()
    (out / "robots.txt").write_text(f"User-agent: *\nAllow: /\nSitemap: {SITE}/sitemap.xml\n")
    urls = "".join(f"<url><loc>{SITE}/{'' if n == 'index.html' else n}</loc></url>" for n in pages)
    (out / "sitemap.xml").write_text(f'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{urls}</urlset>\n')
    try:
        sha = subprocess.check_output(["git", "-C", str(ROOT), "rev-parse", "HEAD"], text=True, stderr=subprocess.DEVNULL).strip()
    except Exception:
        sha = None
    (out / "build-info.json").write_text(json.dumps({"source_commit": sha, "pages": pages}, indent=1) + "\n")


# ---- checks ---------------------------------------------------------------

def lum(hexc):
    c = [int(hexc[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    c = [x / 12.92 if x <= .03928 else ((x + .055) / 1.055) ** 2.4 for x in c]
    return .2126 * c[0] + .7152 * c[1] + .0722 * c[2]


def ratio(a, b):
    la, lb = sorted((lum(a), lum(b)), reverse=True)
    return (la + .05) / (lb + .05)


def check_contrast(css, errors):
    themes = {"light": re.search(r":root\{(.*?)color-scheme:light", css, re.S).group(1),
              "dark": re.search(r':root\[data-theme="dark"\]\{(.*?)color-scheme:dark', css, re.S).group(1)}
    base = {}
    for name, block in themes.items():
        v = dict(re.findall(r"--([a-z-]+):(#[0-9A-Fa-f]{6})", block))
        if name == "dark":
            v = {**base, **v}
        else:
            base = v
        for fg in ("text", "muted", "link", "hot", "plan", "ok"):
            for bg in ("bg", "card", "surface"):
                if ratio(v[fg], v[bg]) < 4.5:
                    errors.append(f"contrast {name}: --{fg} on --{bg} = {ratio(v[fg], v[bg]):.2f} < 4.5")
        if ratio(v["hot-bar"], v["bg"]) < 3:
            errors.append(f"contrast {name}: --hot-bar on --bg < 3")
        if ratio(v["bg"], v["text"]) < 4.5:
            errors.append(f"contrast {name}: primary button")
        if ratio(v["bg"], v["plan"]) < 4.5:
            errors.append(f"contrast {name}: .badge.now")


def check(out):
    errors = []
    files = {p.name: p.read_text() for p in out.glob("*.html")}
    ids = {n: set(re.findall(r'\bid="([^"]+)"', t)) for n, t in files.items()}
    for name, text in files.items():
        if len(text.encode()) > HTML_BUDGET:
            errors.append(f"{name}: {len(text)} bytes over budget {HTML_BUDGET}")
        if len(re.findall(r"<h1[ >]", text)) != 1:
            errors.append(f"{name}: needs exactly one h1")
        for img in re.findall(r"<img\b[^>]*>", text):
            if "alt=" not in img:
                errors.append(f"{name}: img without alt: {img[:60]}")
        for attr, url in re.findall(r'\b(src|href)="([^"]*)"', text):
            if re.match(r"https?://", url):
                if attr == "src" or url.startswith("http://"):
                    errors.append(f"{name}: third-party/insecure {attr} {url}")
                continue
            if url.startswith(("mailto:", "data:")):
                continue
            path, _, frag = url.partition("#")
            target = name if path == "" else path
            tp = out / target
            if not tp.is_file():
                errors.append(f"{name}: broken link {url}")
            elif frag and target.endswith(".html") and frag not in ids.get(target, set()):
                errors.append(f"{name}: missing anchor {url}")
        dup = [i for i in ids[name] if len(re.findall(rf'\bid="{re.escape(i)}"', text)) > 1]
        errors += [f"{name}: duplicate id {i}" for i in dup]
        for forbidden in ("google-analytics", "gtag(", "fonts.googleapis", "<iframe"):
            if forbidden in text:
                errors.append(f"{name}: forbidden {forbidden}")
    check_contrast((out / "assets/site.css").read_text(), errors)
    for need in ("assets/og.png", "assets/favicon.svg", "sitemap.xml", "404.html", "index.html"):
        if not (out / need).is_file():
            errors.append(f"missing {need}")
    return errors


def main():
    only_check = "--check" in sys.argv
    out = Path(tempfile.mkdtemp(prefix="deburr-site-")) / "public" if only_check else ROOT / "public"
    build(out)
    errors = check(out)
    for e in errors:
        print("ERROR", e)
    if errors:
        sys.exit(1)
    pages = sorted(p.name for p in out.glob("*.html"))
    print(f"ok: {len(pages)} pages, checks passed ({'check only' if only_check else out})")


if __name__ == "__main__":
    main()
