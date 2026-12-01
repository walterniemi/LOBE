# F003 / E017 — independent 20-position pilot protocol

Use a local copy of human games from The Week in Chess issue 1671 (16 November 2026), archive https://theweekinchess.com/twic . Download its PGN ZIP, use for personal research; do not redistribute the archive in GitHub. This source was chosen before engine evaluation. The pilot is game-derived rather than a claim of tactical or balanced evaluation stratification. Seed 20261201; 5 games each at ply 40,41,60,61 (10 white and 10 black to move). One position per distinct game hash; deterministic ranking independent of engine, game result, scores or tactics. Full standard-start history retained; verified ply-16 opening anchor used by overlap validator. Exclude known old game/position paths and opening book roots. Supply ALL earlier experiment game files / used opening books (additional --exclude-pgn/--exclude-epd options), not just one discovery corpus. Reject known overlaps, no guarantee of independent game provenance beyond supplied records. Freeze manifest and corpus before engine runs; do not replace poor-performing positions. No C++ changes.

From LOBE root in PowerShell (adjust source file path if needed):

    python research/engine/forensics/build_holdout.py `
      --source ../LOBE-Arena/twic1671g.zip `
      --source-url https://theweekinchess.com/twic `
      --exclude-jsonl research/engine/experiments/E010/discovery.jsonl `
      --exclude-epd ../LOBE-Arena/UHO_Lichess_4852_v1.epd `
      --exclude-pgn research/engine/evidence/E001-control.pgn `
      --exclude-pgn ../LOBE-Arena/E020-Magnitude-vs-SF19.pgn `
      --out research/engine/results/f003-holdout20.jsonl `
      --manifest research/engine/results/f003-holdout20-manifest.json

Add all other prior PGNs if available. Entire old UHO book is excluded, so sample may fail strict quota; do not relax after seeing outcomes. Use another predetermined source or report failure. Default Latin-1 for TWIC headers; change --encoding if necessary before selection. ZIP or extracted PGN supported. No automated download.

Validation:

    python research/engine/forensics/validate_holdout.py `
      --candidate research/engine/results/f003-holdout20.jsonl `
      --exclude-jsonl research/engine/experiments/E010/discovery.jsonl `
      --exclude-epd ../LOBE-Arena/UHO_Lichess_4852_v1.epd `
      --out research/engine/results/f003-holdout20-validation.json

After passing run analyze_search_metrics.py with existing four binaries, --positions research/engine/results/f003-holdout20.jsonl --limit 20 --budgets 100000 500000 --gate-all and unique --out. 80 diagnostic searches, 24M nominal nodes, plus 40 frozen gate searches at 100K (4M nominal); gate diagnostics reused. Gate failure halts. Primary 100K final decision quality, secondary 500K; report same/strictly favored/unresolved and separate trajectory metrics. Do not treat repeated budgets or events as independent. Before grading, count distinct choices and set explicit workload cap (pilot initially final choices only; max 80 evaluations, 160M nominal at 2M cap, consider smaller pilot if fatigue). No automatic referee or tournament launch. Expand toward 100 only after reviewing pilot. Separate fresh paired-opening tournament remains planned.

New corpus generator and validator update not executed in native environment. User must obtain source and run them. No claim a corpus exists until files produced and checked.
