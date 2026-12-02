# N003 — teacher-label calibration (first executable increment)

Research only. No neural weights or production assets changed. Freeze 100 roots
(25 each N002 stratum) from TWIC1600 and the decompressed Lichess CSV, excluding
the committed N002 roots and any additional supplied JSONL roots. Select 5 per
stratum for D30 audit by a separate deterministic hash before any search.
Distinct source game IDs / exact normalized root boards do not establish opening
family independence. Material buckets recorded at roots, not a guarantee of
balanced child-layer training data. Calibration corpus is not a confirmation set.

Each root: frozen native smallnet cold searches at 25/50/100/200K and 200ms;
one full-network cold 50K free search; candidate union of these and recorded move.
Independently force each candidate at 50K, 200K and 1M on frozen full engine.
Run all tiers for calibration, not yet an adaptive labeling policy. Audit roots:
separate D30 free/forced searches (4 threads, 512 MiB, 50M cap); include a new
deep reference candidate if necessary, label its absence from cheap tiers.
Full raw UCI reports retained. Unbounded aligned CP reports at cheap tiers
are estimates, not depth-qualified labels. D26/28/30 stable direction with
25cp minimum separation is a provisional audit definition inherited from N002.
No acceptance threshold selected from audit yet. Report tier-wise coverage,
MAE on matched labels, correct/wrong/undecided rank directions and nodes. Cheap
label yield denominator is forced nodes only; report candidate-reference,
screen and deep costs separately. Audit strata selected before any score:
includes apparently easy and difficult cases without outcome-based selection.
Compare on shared qualified observations in follow-up, not MAE alone.

For D30 audit roots: signed reference-relative sampled regret, positive-part
equal-weight cumulative regret (only when all four fixed-node grades available),
first and sustained sampled support, known later loss, missing vs right-censored.
Consequence-aware pair weight uses maximum sampled budget selecting that
specific inferior sibling, NOT measured wasted nodes or causal NNUE attribution.
25K scale, 100cp saturation, max 200K; unknown evidence is None, known never
selected gives weight 1. N004 must use common eligible pairs and per-root
normalization; no training from this calibration increment. Preserve all N002
models; freeze subsequent labeling thresholds before new training/validation data.

## Run (PowerShell, Python 3.11+, existing N002 environment)

First run pure tests:
```powershell
$D = "research/engine/experiments/N003"
python -m unittest discover -s "$D" -p "test_metrics.py"
```

Use actual existing source paths from N002 (do not assume filenames). Pass
additional --exclude JSONL for other known prior roots where available.
```powershell
python "$D/freeze_roots.py" --twic $TWIC --puzzles $PUZZLES --out research/engine/results/n003-corpus
```

With existing N002 study and frozen native/small binaries:
```powershell
$R = "research/engine"
python "$D/calibrate.py" --corpus "$R/results/n003-corpus" --out "$R/results/n003-study" --full "../LOBE-Arena/stockfish-e000.exe" --small "../LOBE-Arena/stockfish-smallnet.exe" --full-net "$R/upstream/stockfish/src/nn-1a298aa575a0.nnue" --small-net "app/engine/nn-61e7af4bb97d.nnue" --n002-study "$R/results/n002-study" --plan-only
```

Use actual small binary/net paths from completed N002 if different. Plan-only
validates inputs without launching engines. Remove --plan-only to execute
one new root (default). Use --max-new-groups 4 only after functional validation.
Atomic group files, exact manifest, lock; no automatic expansion/training.
Deep audit can be expensive (up to 9 searches x 50M nodes), not a five-minute
guarantee. Stop other benchmarks first. After forced termination clear lock
only after confirming no process remains. No automatic archive launcher yet.
Local engine execution and Python tests require validation.

## V2 training-ready calibration and launcher

Child records include FEN, parent move, material bucket, raw and adjusted
smallnet evaluation (child side to move), parity-checked static eligibility,
cheap CP estimates and qualified D30 CP when available. Audit-only children
have missing cheap scores. Original weighting unchanged. Report total recorded
search nodes, static and group elapsed time, tier-specific raw/static-compatible
yields, audited stable pairs and common-qualified accuracy, and exploratory
score drift/ranking agreement/PV prefix/bucket strata. No automatic acceptance
threshold. Actual production reliable label yield is unknown until calibration.

Use RUN_RESEARCH.bat option L, or RUN_N003.bat. First preview freezes the corpus
using existing source ZIP/CSV paths (prompts only when needed); existing corpus
is reused. Option 2 runs one root; option 3 up to four. Cumulative ZIP on each
invocation, including errors after lock acquisition. Uses exact N002 binary and
cached network without rebuild/download. Schema v2 uses n003-study-v2 to avoid
mixing v1 groups. Keep deep audit budget unchanged; a root can take substantial
time. No training or production changes. The old direct CLI instructions remain
valid with a fresh output directory. N004 optimizer foundation is separate.

### Asset discovery repair

N003 now checks existing cache, app engine, Arena and known research build locations for the exact original smallnet SHA-256 and the N002 manifest binary SHA-256. If neither is found, interactive use prompts for the missing path. Direct CLI supports --small-net and --small; explicit paths must match, and cannot silently fall back. No download or rebuild. Original NNUE and binary remain unchanged.

### Python compatibility repair

The Windows launcher prefers `py -3` (as N002 does) if it can import chess and numpy, otherwise checks `python`. N003 supports Python 3.10+ with those dependencies. Hashing in N003 source/asset discovery and the shared N001 network helper now streams SHA-256 in 1 MiB blocks without Python 3.11-only hashlib.file_digest. The digest still starts at the stream's current offset for NNUE payload checks. No hash checks relaxed. The selected interpreter is printed at startup. The older direct-run Python 3.11 recommendation is superseded for N003 only.

### TWIC archive input repair

Accept the original TWIC1600 PGN ZIP with case-insensitive and nested PGN member names (including twic1600g.pgn), or an unambiguous sole PGN. Reject non-PGN or ambiguous archives with member diagnostics. Verify all 20 original N002 TWIC game prefixes and recorded next moves at their original ordinals before freezing, so a different issue or ordering cannot silently corrupt game exclusions. Record the selected member and verification count in the manifest. The launcher checks the existing Arena twic1600g.zip / twic1600.zip and sibling visual-why/puzzles.csv locations before prompting. Explicit paths remain supported. Validate puzzle CSV headers (UTF-8 BOM accepted). Hashing and parsing progress is printed. No source download, change to quotas or engine work in preview. Synthetic asset-test warnings are captured instead of printed.

## Unattended operation

See ../../BATCH_RUNNER.md. The dedicated runner can finish all remaining roots in one session, using the same checkpoints and scientific manifest. The optional STOP file is checked between roots. No calibration rules or training targets changed.
