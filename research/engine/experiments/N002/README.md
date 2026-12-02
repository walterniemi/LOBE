# N002 · Recovering a decision at mobile budgets

This offline native experiment compares the stock SF19 full network with the P_hm smallnet and produces two experimental networks by fine-tuning their final layer. Neither candidate is selected for deployment.

## Frozen design

* Forty games and one root per game. Ten ordinary middlegames (ply 32, no advanced pawn), ten positions with a friendly or opposing pawn on its sixth or seventh rank, ten quiet non-capturing defensive puzzle solutions, and ten tactical puzzles. The quiet-defense filter also excludes checks. Ordinary and advanced-pawn roots come from the first 400 TWIC 1600 games. Puzzle roots are drawn from the first 8,000 Lichess CC0 puzzles in the downloaded snapshot. Selection is engine-blind, deterministic and excludes matching prior supplied roots. The archived roots are authoritative even if the public puzzle database changes.
* Seven games per category are assigned to development and three to holdout before scoring. The study measures this deliberately mixed corpus. The category rates do not estimate the frequency of such positions in normal games. Puzzle themes and recorded moves can select especially tactical situations. Puzzle FENs retain the setup move and counters but have no earlier repetition history.
* Each build gets fresh single-thread, 32 MiB searches at 25K/50K/100K/200K nodes and 200 ms. The engine order alternates. The time point is a single trial per build per root. The browser-relevant smallnet runs natively here. Both engine builds use the same source pin, native compiler target and network from N001, with the smallnet feature patch on its build.
* Siblings are the union of played moves, the recorded human move or puzzle solution, and the unrestricted referee move. If both builds return the recorded move at every budget, the full build supplies an alternative from a 100K search excluding that move. Every distinct sibling gets an independent forced **root** search with four referee threads, 512 MiB, nominal D30 ceiling, 50M nodes per search, and checkpoints at 26, 28 and 30.
* A move is supported if its qualified D30 score is within 25 cp of or above the qualified forced score for the free referee's choice. The free search must also have qualified. Missing checkpoints, unresolved node caps, bounds and mate-valued endpoints stay unknown for this CP criterion. Recovery is the first **sampled** supported budget. We also count later losses. A root can return the same choice under both builds and still have unknown quality.
* For training, each complete `group-XX.json` preserves the game, split, root and history, child FENs, both static evaluations, played choices, teacher PVs, bound status and checkpoints. Static scores are from child side to move. Forced teacher labels are from the original mover. Each eligible sibling needs an exact D30 value and an evaluable nonterminal child. A reliable pair additionally needs the same direction and at least 25 cp separation at all three checkpoints. Scores from related siblings stay in the same split.

## Two matched candidates

The first pilot trains the 128 final integer weights in each of eight layer stacks (1,024 trainable weights). Everything else, including biases, the feature transformer, skip path and architecture, is frozen. This restriction makes a reproducible CPU experiment possible with a small research dataset.

Both arms use the same quantized N0, eligible examples, batches, optimizer, 64 updates, seed-free full-batch order and maximum four integer steps of movement per weight. Both compute the value and pair gradients. Only the rank-loss coefficient changes (zero or one). The value loss is Huber on errors scaled by 50 cp. The additional loss is mean logistic sibling-ranking loss at a temperature of 50 cp. Updates use the continuous local sensitivity of the final weights; export rounds to int8. All reported static metrics use the engine-loaded exported weights. The Python forward pass must reproduce the native engine's raw internal score exactly on every scored child.

The teacher is the full engine at deeper search. A residual could reflect training data, restricted trainable layers, search tactics, score normalization, or input representation. A static holdout improvement still needs independent games, fixed-clock replication and a mobile measurement.

## Reproduce from the LOBE root

Use Python 3.11+ with python-chess and NumPy. Build a clean SF19 executable at the N001 pin and a separate executable from the same source and compiler settings with [the Lichess smallnet patch](https://github.com/lichess-org/stockfish-web/blob/v0.5.0/patches/sf_19_smallnet/0001-simple-mirrored-piece-square-features.patch). The native build uses this first feature patch. Lichess's second patch supplies the WASM integration. Fetch the two baseline networks using the pinned N001 digests.

```powershell
$D = "research/engine/experiments/N002"
$W = "research/engine/results/n002-study"
$M = "research/engine/results/n002-networks"
$A = "../LOBE-Arena/stockfish-e000.exe"
$S = "../LOBE-Arena/stockfish-smallnet.exe"
$F = "research/engine/upstream/stockfish/src/nn-1a298aa575a0.nnue"
$N = "app/engine/nn-61e7af4bb97d.nnue"
python "$D/recover.py" --roots "$D/roots.jsonl" --out $W --full $A --small $S --full-net $F --small-net $N --full-sha256 5fac99764189fc29f795e0bfd442c2f4854a0652e0127884d34aba7bb3707746
python "$D/report.py" $W "$W/recovery.json"
python "$D/fit.py" --study $W --small-net $N --small $S --out $M
python "$D/search_candidates.py" --study $W --models $M --full $A --small $S --full-net $F --small-net $N --out "$W/candidate-search.json"
```

Run the screen on an idle machine. A restart reuses completed roots with the same manifest and keeps complete sibling groups together. If the machine lost power, clear the stale `.running` file only after verifying the earlier process is gone. New randomly scheduled multithreaded referee runs and fixed-time searches can differ. The two training arms are deterministic for the same archive.

Provenance: [TWIC 1600](https://theweekinchess.com/zips/twic1600g.zip), [Lichess open puzzle database](https://database.lichess.org/#puzzles), [native Stockfish source](https://github.com/official-stockfish/Stockfish/tree/edb0d9db6731067ec50ce619ff372b463bc4dd5d), [smallnet trainer and feature specification](https://github.com/sscg13/nnue-pytorch/tree/1a81735b332898ad0ffc73021b1842a729fc2973).


## Windows launcher and optional guarded pair

From the repository root, double-click `research/engine/RUN_RESEARCH.bat` and select **N**. Or run `research/engine/experiments/N002/RUN_N002.bat`.

1. **Prepare**: downloads only the hash-pinned smallnet and Lichess source patch to ignored results, builds in a detached Stockfish worktree using UCRT64 and the recorded E000 x86-64-avxvnni target, checks both engines' perft4, and checks Python/native raw equality on the frozen roots and eligible recorded children. An exact zero-update export is required. This is a source/build compatibility gate, not an official trainer round trip or proof of equivalent compiler versions.
2. **Batch**: screens all 40 roots, then adds up to four new complete teacher groups. Repeat to resume. After group 40, trains and validates the original matched pair. The first batch includes the 400 baseline searches; teacher grading can dominate runtime.
3. **All**: explicit opt-in to finish remaining teacher groups, fit both candidates, generate correction maps and run held-out searches. At most 50M nominal nodes per teacher search; not a wall-clock cap.
4. **Guarded**: optional separate matched pair, using a straight-through integer-weight forward proxy and an L2 drift penalty (coefficient .01, normalized by 1024). Neither hyperparameter has been tuned. Both arms share this regime; only ranking coefficient differs. Do not compare it as an isolated quantization ablation.

Requires Python 3.11+ with numpy and python-chess (install into your existing research environment if absent), the existing frozen full binary and net, and MSYS2 UCRT64 compiler tools. Direct CLI accepts `--small PATH` for a compatible existing native smallnet build. A different compiler version may confound the full/small build comparison. No application asset writes or replacement of frozen binaries. Run on an idle machine; do not launch other benchmarks during N002. The N002 lock guards its own launcher; other legacy launchers may not recognize it.

The study is resumable under `research/engine/results/n002-study`. Each invocation after setup emits a timestamped ZIP containing available screen, teacher, fit, candidate-search, correction and preflight records and any error report. The two model pairs have separate output directories. If a partial model folder exists, preserve/rename it before retrying. Clear a stale lock only after checking processes. No automatic selection, deployment or training-data expansion.

The correction report gives individual parent-perspective raw/adjusted values, teacher scores, bucket coverage (including empty buckets), ranking corrections and regressions by train/holdout split. Fit also records actual changed int8 weights and drift. The integer-forward proxy still linearizes output scaling; exact parity is tested on exported networks, not during every optimizer step. No generalization claim from this small corpus; broader representative replay and fresh independent games remain future experiments.

### Separate independent evaluation (manual, optional)

Do not train on a second cohort used to confirm the original candidate. Use `select_roots.py` with the original `roots.jsonl` in `--exclude` (now excludes both game IDs and board keys), plus any other prior cohorts. Use a new output directory and pass the new roots to `recover.py` using the same frozen binaries and networks. Then invoke `search_candidates.py` with the new study, original model folder, and `--independent-from PATH_TO_ORIGINAL_STUDY`. This evaluates all 40 new roots and rejects overlap with the original game IDs or exact board keys. It does not guarantee opening-family independence or a representative game distribution. This additional expensive run is not launched automatically. Use independent games and matched-clock replication before promotion.

The launcher runs four synthetic regression tests (optimizer direction/determinism/bounds, reliable ranking pairs, correction counters and integer truncation) before the engine parity gate. Broader representative training replay requires a separately sourced, training-only corpus and is intentionally not included in this first controlled pilot.
