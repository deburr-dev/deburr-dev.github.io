#!/bin/sh
# Linux x86_64. Installs the verified GitHub release; no sudo or shell-profile changes.
# Keep the invocation last: a truncated curl | sh must not start the installation.
set -eu

die() { printf 'deburr-install: %s\n' "$*" >&2; exit 1; }
usage() {
    cat <<'EOF'
Usage: sh install.sh [--version X.Y.Z] [--prefix DIR] [--dry-run]
  --version   Select a release tag (an optional leading v is accepted).
  --prefix    Binary directory, default $HOME/.local/bin.
  --dry-run   Show the source and destination; download and write nothing.
  --help      Show this help.

Only the deburr executable is installed. No sudo or PATH changes.
To pass options through a pipe, use: sh -s -- --version X.Y.Z --dry-run
EOF
}

main() {
    # Set only after uploading and verifying a qualified release (docs/RELEASING.md).
    published_version=''
    version=${DEBURR_VERSION-$published_version}
    prefix=${DEBURR_INSTALL_DIR:-${HOME:+$HOME/.local/bin}}
    base=${DEBURR_DOWNLOAD_BASE:-https://github.com/deburr-dev/deburr/releases/download}
    dry_run=no
    while [ "$#" -gt 0 ]; do
        case "$1" in
            --help|-h) usage; return ;;
            --dry-run) dry_run=yes ;;
            --prefix) [ "$#" -ge 2 ] || die '--prefix needs a directory'; prefix=$2; shift ;;
            --version) [ "$#" -ge 2 ] && [ -n "$2" ] || die '--version needs a release'; version=$2; shift ;;
            *) die "unknown option: $1 (try --help)" ;;
        esac
        shift
    done
    platform=$(uname -s)-$(uname -m)
    [ "$platform" = Linux-x86_64 ] || die "unsupported platform: $platform (requires Linux x86_64)"
    [ -n "$version" ] || die 'no qualified binary release is published yet; see https://github.com/deburr-dev/deburr/releases'
    version=${version#v}
    case "$version" in ''|*[!0-9.]*) die 'expected a numeric X.Y.Z release' ;; esac
    printf '%s\n' "$version" | grep -Eq '^(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)$' || die 'expected a numeric X.Y.Z release'
    [ -n "$prefix" ] || die 'set HOME or pass --prefix DIR'
    case "$prefix" in /*) ;; *) prefix=$PWD/$prefix ;; esac
    dest=$prefix/deburr
    [ ! -L "$dest" ] || die "$dest is a symbolic link; update it through its manager or choose another --prefix"
    [ ! -e "$dest" ] || [ -f "$dest" ] || die "$dest is not a regular file"
    name=deburr-$version-x86_64-unknown-linux-musl
    url=${base%/}/v$version/$name.tar.gz
    case "$base" in https://*) protocols='=https' ;; file:///*) protocols='=file' ;; *) die 'download base must use HTTPS or an explicit local file mirror' ;; esac
    printf 'Source:      %s\nDestination: %s\n' "$url" "$dest"
    [ "$dry_run" = no ] || return 0

    work=$(mktemp -d); stage=''
    trap 'rm -rf -- "$work"; if [ -n "$stage" ]; then rm -f -- "$stage"; fi' EXIT
    trap 'exit 1' HUP INT TERM
    printf 'Downloading deburr %s and its SHA-256 checksum…\n' "$version"
    for suffix in '' .sha256; do
        curl --proto "$protocols" --proto-redir '=https' --tlsv1.2 --fail --silent --show-error --location --retry 2 \
            --output "$work/$name.tar.gz$suffix" "$url$suffix" || die "could not download $url$suffix; nothing installed"
    done
    (cd "$work" && sha256sum "$name.tar.gz" > actual && cmp -s actual "$name.tar.gz.sha256") || die 'release checksum mismatch; nothing installed'
    mkdir -p -- "$prefix"
    stage=$(mktemp -- "$prefix/.deburr.XXXXXXXX")
    # Read only the expected member to stdout. Never unpack links or archive paths into the user's home.
    tar -xzOf "$work/$name.tar.gz" -- "$name/deburr" > "$stage" || die 'release archive does not contain deburr'
    chmod 755 "$stage"
    result=$("$stage" --version </dev/null) || die 'downloaded binary failed its version check; nothing installed'
    [ "$(printf '%s\n' "$result" | head -n 1)" = "deburr $version" ] || die 'archive version does not match the release; nothing installed'
    mv -fT -- "$stage" "$dest"; stage=''
    printf 'Installed deburr %s to %s (SHA-256 verified).\n' "$version" "$dest"
    case ":${PATH:-}:" in
        *":$prefix:"*) printf 'Next: deburr packs list\n' ;;
        *) printf 'This directory is not on PATH. Use the installed executable directly, or add %s to PATH.\n' "$prefix" ;;
    esac
}

main "$@"
