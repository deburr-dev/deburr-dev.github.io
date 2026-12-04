# deburr-dev.github.io

Source of the website for [deburr](https://github.com/deburr-dev/deburr), a planned
offline, version-aware linter for user dotfiles. Live at https://deburr-dev.github.io.
The project is pre-release; the site says so.

## Build and preview

Python 3.11+, standard library only.

```console
$ python3 website/build.py            # renders public/ and runs the checks
$ python3 -m http.server 8000 --bind 127.0.0.1 --directory public
```

The checks cover internal links and anchors, one h1 per page, alt text, no third-party
requests, a size budget and WCAG contrast of the palette.

## Publish

The site is built locally; Pages only uploads. `python3 website/publish.py` pushes `public/` to
the `published-site` branch and dispatches `.github/workflows/pages.yml` with that commit's SHA.
CI never builds the site.

## Logo and images

`assets/brand/` holds the chosen mark and wordmark (light and dark); `assets/logo-candidates/`
holds the alternatives and a contact sheet. Regenerate with:

```console
$ uv run --with fonttools python scripts/make_logo.py
$ uv run --with playwright python scripts/make_raster.py   # favicon, apple-touch-icon, og.png
```
