# E020 research analytics — first implementation

Research-only tools; no changes to the engine, upstream submodule or app.

- freeze_experiment.py: hash explicit files, record reported build metadata, reject existing output. This is a manifest, not a backup or attestation of build provenance. Preserve the files separately.
- paired_statistics.py: strict Fastchess annotated mainline PGN format, with integer Round pair identifiers, FEN and normal termination headers. Requires the expected completed game count and exact engine labels. Validates terminal result markers, consistent time control, exact reversed opening pairs and reports W/D/L, descriptive logistic Elo, pentanomial counts and an exploratory two-sided sign test on non-tied pairs. Sign tests assume independent pairs; repeated opening suites across matches are not independent confirmation. No confidence interval or SPRT inference yet.
- Optional --legal uses the existing python-chess==1.999 dependency for replay, initial-board validity, PlyCount and final-board result checks. Strictly intended for naturally terminated games without adjudication or time forfeits. This path is implemented but not executed in the coding sandbox because python-chess could not be installed. Header and result validation alone does not establish legality.

From LOBE root (adjust PGN path to match your file):

    python -m pip install -r research/engine/forensics/requirements.txt
    python research/engine/forensics/paired_statistics.py ../LOBE-Arena/E020-Magnitude-vs-SF19.pgn --candidate LOBE-Magnitude --opponent Stockfish19 --games 40 --legal --out research/engine/results/e020-f-a-audit.json

Create the output directory first. Supply explicit binary, network, book, patch, PGN, config and raw console-log paths to freeze_experiment.py; pass --id, --source-commit, --build and --out. Use the actual compiler and flags from the build log. Do not reuse config.json if it was overwritten by another match or is an earlier autosave; preserve its status accurately. Reports containing absolute local paths are local evidence unless explicitly approved for publication.

## Local sandbox verification

The header/statistics path reproduced all five completed E020 matches from the user's uploaded files (200 games). Magnitude-A 21.5/40, QIMO-A 20.5/40, Magnitude-D 23/40, QIMO-D 19.5/40, QIMO-F 16.5/40. The earlier 34-game Magnitude PGN was rejected when 40 games were required. Both scripts passed Python syntax compilation; manifest hashes matched independently recomputed hashes and an existing manifest could not be overwritten.

Next: dependency-enabled legal replay on the user's machine, holdout preparation and F003 diagnostic counters. No changes to frozen coefficients or new experiment identifiers.
