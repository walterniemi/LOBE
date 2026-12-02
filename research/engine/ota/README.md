# OTA Stage 2A — D30 MultiPV1

Approved protocol: 8 historical games, 8 independent review workers, one game per worker, frozen Stockfish19 with pinned full NNUE, D30 MultiPV1, Threads=1, Hash=512 MiB, no node cap, no new tournament. All 1,200 positions (1,194 nonterminal according to Stage 1 and 6 terminal). Terminal states are recorded without an engine search.

Base: research/m448-ablation-v1 at 80713b33b683535267e05b507fbfc763ec030e7f. Source ZIP SHA256 cfa85417a554c7c8d74fe13b4d987f44b2acc7143d51457afe2d66e26af3b226. Original D15 MultiPV2 / D20 Great evidence is immutable. Stage 2A uses isolated FENs and fresh engine game tokens like the existing production review. Phase 2B (not run here) will use full histories and independent same-root forced D30 searches. Phase 2C (not run here) will use six engine builds at 50K/100K/250K/500K budgets.

## Run locally (PowerShell)

From the LOBE checkout on your Arena machine, stop other research workloads first. Preserve any local changes before switching branches. Use the original python-chess environment, original validated Stockfish19 executable and full NNUE, and pinned LobbyChess-Review-Source checkout with Node.js. Copy the uploaded Stage 1 ZIP to the sibling LOBE-Arena folder or pass its actual absolute path. Either byte-identical uploaded ZIP is accepted.

```powershell
git fetch origin research/ota-stage2
git switch --track origin/research/ota-stage2
$archive = "../LOBE-Arena/ota-stage1-v1-20261202T205255977700Z.zip"
py -3 -u research/engine/ota/run_ota.py --archive $archive --plan-only
py -3 -u research/engine/ota/run_ota.py --archive $archive --run
```

If the branch already exists locally, use `git switch research/ota-stage2` and `git pull --ff-only` instead. If paths moved, pass `--referee`, `--nnue` and `--chess-js` with the exact matching assets. Preview validates the full PGN replay, accepted sequence and checkpoint hashes, executable/network/book/source identities, and resource availability. It does not start native chess engines. Eight logical CPUs and at least 6 GiB currently available memory are required when measurable; four GiB is the aggregate hash alone. OS schedules cores; no physical isolation claim. Do not run other workloads.

The `--run` command resumes the same frozen plan. It admits exactly these eight games, no replacement game when a worker finishes. Each search starts at a fresh FEN and is uncapped; there is no hard completion-time guarantee. Ctrl+C or an empty STOP file in the output folder stops new positions; in-flight searches drain. Remove STOP and repeat the same run command. Failed searches are not fabricated. Unqualified completed search records remain for inspection; use `--retry-unqualified` with `--run` only to retry them, preserving the old records. A hard process kill can leave a stale Arena lock and unsaved in-flight positions; inspect active processes before removing any stale lock. To export checkpoints without searches:

```powershell
py -3 -u research/engine/ota/run_ota.py --archive $archive --export-only
```

## Output

New directory: sibling LOBE-Arena/ota-stage2a-d30-multipv1-v1.
Automatic timestamped ZIP: ota-stage2a-d30-mpv1-v1-*.zip. Upload the ZIP printed by the launcher; partial archives are valid evidence but not a completed experiment.

* plan.json: frozen selection, settings, source and asset identities, original Stage 1 plan.
* pgn/ and stage1/: unchanged accepted game PGNs, archived reviews, original status and job records.
* reviews/<game>/position-*.json: qualified state, rank-1 score and mate, PV UCI/SAN, bounds, achieved depth, nodes, seldepth, time, NPS, hashfull, WDL if reported, all scored iterative updates, unscored telemetry, depth checkpoints D15/18/20/22/24/26/28/30, discovery and final observed preference stability.
* reviews/<game>/review_d30.json: original LobbyChess classifier run on single-PV inputs. Special annotations provisional, not Great-verified. The rank-2 gap is not available and must not be imputed.
* move_report.csv/json: historical move/comment, available depth/node/time fields, D15 and D30 evaluations and best choices, grade changes, uncapped before/after CP changes, RDD/RDN.
* outcome_diagnostics.json per game: largest before/after deterioration/improvement estimates, referee reversals; screening rather than proof.
* first_divergences.json, stage2b_candidates.json: first sequence divergences with matching control roots, nine original CORE roots with full histories and 21 legal candidate moves, root/successor D15 and D30, additional D30 reference if outside shortlist.
* summary.json and REPORT.md: coverage, errors, original outcome, nodes, elapsed search time, accuracy, phase accuracy, move statistics, descriptive Game Rating (not Elo), limitations.
* last_resource_check.json: measured CPU/memory availability.

D30 is an operational search reference, not game-theoretic truth. The changes relative to D15 also include MultiPV and hash settings. No forced-candidate regret, second-best gap, causal claim or new engine-strength inference is justified from the full-game pass alone. This selected cohort is not an unbiased strength sample.

## Verification

Run `py -3 -m unittest discover -s research/engine/ota -p "test_ota.py"` before preview. The supplied archive was independently cross-checked for eight unique move-sequence hashes, 1,200 matching qualified D15 checkpoint records and correct accepted PGN hashes. No native Windows engine execution was performed during implementation. The local preview and tests are required before the real run.
