# Copied from LobbyChess scripts/fetch_engine.py on 2026-10-21, pins unchanged. Reused
# because the corpus must use exactly the engine players' browsers run (DECISIONS.md).
# Usage here: npm run fetch-engine  (writes engine/bin/, which is gitignored)
"""Fetch the browser chess engine: Lichess's Stockfish 19 WebAssembly build.

Why this is a download and not a committed file: the same reason `render_build.sh`
downloads the native Stockfish and Node rather than vendoring them. Engine binaries are
large, opaque and republished on their own schedule, and every version of one would sit in
git history forever.

Why Lichess's build rather than the official Stockfish WASM: size. The official Full build
is 113MB, which is over GitHub's hard per-file limit and unshippable to a browser. Lichess
compiles Stockfish 19 against a size-optimised network, giving a 0.49MB engine plus a
0.93MB net. That is what lichess.org itself serves, and about a fifth of what our previous
Stockfish 18 Lite cost.

Every artifact is pinned by SHA-256 and verified before it is written, matching the
runtime-integrity control in docs/security/control-register.md. A hash mismatch is fatal.

Licensing: this package is AGPL-3.0-or-later. Its LICENSE ships alongside the binaries and
the page must carry attribution and a link to the source.

Usage:
    python scripts/fetch_engine.py static/engine
"""
import hashlib, io, os, shutil, sys, tarfile, tempfile, urllib.request
from pathlib import Path

# The two SHA-256 constants below are published release checksums, the same kind as the
# Stockfish and Node hashes in render_build.sh: they are meant to be public and are worthless
# to anyone who cannot also replace the file they verify. Allowlisted inline rather than in
# .secrets.baseline because a baseline entry is pinned to a line number and drifts whenever
# this file is edited, while a pragma travels with its line.
PACKAGE = 'https://registry.npmjs.org/@lichess-org/stockfish-web/-/stockfish-web-0.5.0.tgz'
PACKAGE_SHA256 = '1282a5503594c3b808fcd761b93b3f8864fc3c59de0d45782e602ae063d0f9aa'  # pragma: allowlist secret
# Stockfish names its networks after their own digest, so the filename is the checksum.
NET = 'https://tests.stockfishchess.org/api/nn/nn-61e7af4bb97d.nnue'
NET_SHA256 = '61e7af4bb97d51eeeb25d322916f86513b5cd3a827ce189c98c6e31946f99e5b'  # pragma: allowlist secret

# The size-optimised build and its relaxed-SIMD twin, which the page picks between at
# runtime. Both are small enough that shipping the pair costs less than getting it wrong.
WANTED = ['sf_19_smallnet.js', 'sf_19_smallnet.wasm',
          'sf_19_smallnet_relaxed-simd.js', 'sf_19_smallnet_relaxed-simd.wasm',
          'LICENSE']


def fetch(url, expected):
    print('  GET %s' % url, flush=True)
    # The network host redirects to a CDN that rejects urllib's default User-Agent with
    # a 403, so send a real one.
    req = urllib.request.Request(url, headers={'User-Agent': 'lobbychess-build/1.0'})
    with urllib.request.urlopen(req, timeout=300) as r:
        blob = r.read()
    got = hashlib.sha256(blob).hexdigest()
    if got != expected:
        raise SystemExit('SHA-256 mismatch for %s\n  expected %s\n  got      %s'
                         % (url, expected, got))
    print('      %d bytes, sha256 verified' % len(blob), flush=True)
    return blob


def main(target):
    target = Path(target)
    target.mkdir(parents=True, exist_ok=True)

    tarball = fetch(PACKAGE, PACKAGE_SHA256)
    written = []
    with tarfile.open(fileobj=io.BytesIO(tarball)) as tf:
        for want in WANTED:
            member = tf.getmember('package/' + want)
            # Never trust a path out of an archive.
            if member.issym() or member.islnk() or '..' in want or want.startswith('/'):
                raise SystemExit('Refusing unsafe archive member: %r' % want)
            data = tf.extractfile(member).read()
            (target / want).write_bytes(data)
            written.append((want, len(data)))

    net_name = NET.rsplit('/', 1)[-1]
    (target / net_name).write_bytes(fetch(NET, NET_SHA256))
    written.append((net_name, (target / net_name).stat().st_size))

    print('\n  engine ready in %s' % target)
    total = 0
    for name, size in written:
        total += size
        print('    %-36s %8.2f MB' % (name, size / 1048576))
    print('    %-36s %8.2f MB' % ('TOTAL', total / 1048576))


if __name__ == '__main__':
    if len(sys.argv) != 2:
        raise SystemExit(__doc__.strip().splitlines()[-1].strip())
    main(sys.argv[1])
