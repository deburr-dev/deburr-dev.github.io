# deburr-dev.github.io

Source of the website for [deburr](https://github.com/deburr-dev/deburr), an offline
TOML checker for user dotfiles on Linux x86_64. There is no public binary release.
If Pages is unavailable, follow the [source build instructions](https://github.com/deburr-dev/deburr/blob/833e73576aae4e8b32548c03086091c2ccd0d287/README.md#try-it-from-source).
The [raw HTTPS installer source](https://raw.githubusercontent.com/deburr-dev/deburr-dev.github.io/77e2e0e6447c9e02ca39e648714fd6af1dab55fd/install.sh) is for inspection; no release is selected by default.

## Build and preview

Python 3.11+, standard library only.

```console
$ python3 website/build.py            # renders public/ and runs the checks
$ python3 -m http.server 8000 --bind 127.0.0.1 --directory public
```

The checks cover internal links and anchors, one h1 per page, alt text, no third-party
requests, a size budget and WCAG contrast of the palette.

## Refresh the checker reference

The normal build reads the checked-in pages, not a sibling repository or a network
service. To regenerate `website/pages/{rules,tools}.html`, pass the path to a local
deburr Git repository containing the pinned product commit:

```sh
python3 scripts/refresh_catalog.py /path/to/deburr
python3 website/build.py --check
```

The generator reads committed blobs, never the checkout's working files. When
updating `PRODUCT`, review the pinned source links, examples and proof boundary
on the authored pages as well.

## Publish

Run `python3 website/build.py` and then `python3 website/publish.py`. The publisher
pushes only the rendered `public/` tree to `published-site`. Pages is configured to
deploy from the root of that branch; `.nojekyll` disables Jekyll. No workflow
dispatch or remote site generation is needed. After deployment, compare the live
installer with the local build:

```sh
curl -fsS https://deburr-dev.github.io/install.sh | cmp public/install.sh -
```

## Logo and images

`assets/brand/` holds the chosen mark and wordmark (light and dark); `assets/logo-candidates/`
holds the alternatives and a contact sheet. Regenerate with:

```console
$ uv run --with fonttools python scripts/make_logo.py
$ uv run --with playwright python scripts/make_raster.py   # favicon, apple-touch-icon, og.png
```
