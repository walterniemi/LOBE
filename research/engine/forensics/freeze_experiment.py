"""Create a non-overwriting SHA-256 manifest of explicit research artifacts."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import platform


def record(path):
    path = path.resolve(strict=True)
    if not path.is_file():
        raise ValueError(f"Not a regular file: {path}")
    before = path.stat()
    digest = hashlib.sha256()
    with path.open('rb') as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b''):
            digest.update(block)
    after = path.stat()
    if (before.st_size, before.st_mtime_ns) != (after.st_size, after.st_mtime_ns):
        raise ValueError(f"File changed while hashing: {path}")
    return dict(path=str(path), bytes=after.st_size, sha256=digest.hexdigest())


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--id', required=True)
    p.add_argument('--source-commit', required=True, help='Reported source commit, not independently verified')
    p.add_argument('--build', required=True, help='Reported compiler and build configuration')
    p.add_argument('--out', required=True, type=Path)
    p.add_argument('files', nargs='+', type=Path)
    a = p.parse_args()
    files = [record(path) for path in a.files]
    if len({f['path'] for f in files}) != len(files):
        raise ValueError('Duplicate file paths')
    manifest = dict(schema=1, experiment=a.id, created_utc=datetime.now(timezone.utc).isoformat(), host=platform.platform(), reported_source_commit=a.source_commit, reported_build=a.build, files=files)
    with a.out.open('x', encoding='utf-8') as stream:
        json.dump(manifest, stream, indent=2)
        stream.write('\n')
    print(f'Wrote {len(files)} hashes to {a.out}')


if __name__ == '__main__':
    main()
