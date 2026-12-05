#!/usr/bin/env python3
"""Exercise install.sh with a locally built, verified release archive. No public release required."""
import hashlib
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile

INSTALLER = Path(__file__).resolve().parents[1] / 'install.sh'


def main(asset):
    match = re.fullmatch(r'deburr-(\d+\.\d+\.\d+)-x86_64-unknown-linux-musl\.tar\.gz', asset.name)
    if not match:
        raise SystemExit('expected the Linux x86_64 musl release archive')
    version = match[1]
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        release = root / 'releases' / f'v{version}'
        release.mkdir(parents=True)
        tarball = release / asset.name
        shutil.copyfile(asset, tarball)
        checksum = tarball.with_suffix('.gz.sha256')
        shutil.copyfile(Path(str(asset) + '.sha256'), checksum)
        env = {'HOME': tmp, 'PATH': os.environ['PATH'], 'DEBURR_DOWNLOAD_BASE': release.parent.as_uri()}
        prefix = root / 'bin with spaces'
        program = prefix / 'deburr'

        def install(*args, success=True):
            p = subprocess.run(['sh', str(INSTALLER), '--prefix', str(prefix), '--version', version, *args],
                               env=env, capture_output=True, text=True, timeout=15)
            if (p.returncode == 0) != success:
                raise AssertionError((args, p.returncode, p.stdout, p.stderr))
            return p

        install('--dry-run')
        assert not prefix.exists()
        install('--version', '../escape', success=False)
        assert not prefix.exists()
        install()
        assert subprocess.check_output([program, '--version'], text=True).splitlines()[0] == f'deburr {version}'
        installed = hashlib.sha256(program.read_bytes()).digest()
        original_sum = checksum.read_bytes()
        checksum.unlink()
        install(success=False)
        checksum.write_bytes(b'0' * 64 + b'  ' + asset.name.encode() + b'\n')
        install(success=False)
        checksum.write_bytes(original_sum)
        assert hashlib.sha256(program.read_bytes()).digest() == installed
        managed = root / 'managed'
        program.rename(managed)
        program.symlink_to(managed)
        install(success=False)
        assert program.is_symlink() and hashlib.sha256(managed.read_bytes()).digest() == installed
        assert list(prefix.iterdir()) == [program]
    print('installer OK: real binary, dry run, invalid version, failed downloads, checksum, managed symlink')


if __name__ == '__main__':
    main(Path(sys.argv[1]).resolve())
