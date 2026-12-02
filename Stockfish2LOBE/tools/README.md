# Source verification and recovery

The exact pinned Stockfish source is already committed under engine/. No import is needed for normal checkout. To independently verify a pristine checkout from the LOBE repository root:

    git submodule update --init research/engine/upstream/stockfish
    python Stockfish2LOBE/tools/import_stockfish.py --verify

The committed Git tree and all 119 file blob hashes and modes have been independently compared with upstream through GitHub. The Python verifier itself has not been run against the local submodule.

The importer is retained for recovery in a separate checkout where engine/ does not exist:

    python Stockfish2LOBE/tools/import_stockfish.py

It copies every tracked regular file from the pinned commit using Git blob bytes, checks SHA-1 identities and executable modes on POSIX, and refuses to overwrite an existing engine directory. Windows does not enforce POSIX executable bits. It does not modify upstream, download NNUE, build, run games, or commit. Verification is strict and rejects modifications and extra files after building or surgery. Use a clean checkout of the baseline for exact checks. Avoid deleting existing work merely to re-import.
