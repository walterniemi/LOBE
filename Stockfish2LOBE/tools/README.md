# Source import

Run from the LOBE repository root with Git and Python 3:

    git submodule update --init research/engine/upstream/stockfish
    python Stockfish2LOBE/tools/import_stockfish.py
    python Stockfish2LOBE/tools/import_stockfish.py --verify

The importer copies every tracked regular file from the pinned commit using Git blob bytes, checks SHA-1 identities and executable modes on POSIX, and refuses to overwrite an existing engine directory. Windows does not enforce POSIX executable bits. It does not clone a second repository, modify upstream, download NNUE, build, run games, or commit.

Before building or editing, review the imported files and commit the clean source mirror on Stockfish2LOBE (not main):

    git add -f Stockfish2LOBE/engine
    git diff --cached --stat
    git commit -m "Import exact pinned Stockfish source as editable mirror"

Only use force-add on the freshly verified mirror, before generating artifacts. The mirror is ordinary editable Git content, not a submodule. Verification is deliberately strict and will reject changes and extra files after building or surgery. Use a clean checkout of the baseline for future exact checks. The script has not been executed against the real submodule yet.
