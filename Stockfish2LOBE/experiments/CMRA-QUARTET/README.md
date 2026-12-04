# CMRA-QUARTET — LOBE 13–16
Four independent hypotheses, not a combined engine. Parent research archive: 6ad8c418998f2e1058944a59f19cdbcefe3f8948. Each patch applies independently to pristine S000 99cbdc174bba11581872255d325dc29d6fdb663b with the original full NNUE. No DEFER, DISSENT, SCP or other intervention is inherited. Single thread, SinglePV, fixed nodes or fixed movetime.

| Engine | Frozen mechanism |
|---|---|
| CREDIT | Modify only the positive main-history bonus for qualifying completed non-PV quiet cutoffs. Cost references bucket final requested child depth 4–10, move ordinal, cutNode, and native re-search. Eight observations; integer EMA 1/16; 224/240/256/272/288 over 256. Actual cost includes native re-search and move make. Final requested depth is not proof that all leaves reached that depth. Other history updates and maluses remain native. |
| MIRROR | Inverse of DISSENT: general history >0, recent sum <=-2048, native weighted aggregate >=0; 512–1024 reduction units. Cancel no pruning, reduce at most one existing LMR ply further, only on a real integer boundary with d>=3 and d<newDepth. Native recovery preserved. |
| REBOUND | Non-PV normal late quiet marginal fail-low within 64 native value units. Verify one ply deeper in same null window, under 2% soft admission allowance; original reduced subtree cost <= half remaining allowance. Stop admitting at 85% budget, fixed time additionally needs 10ms remaining; no nested verification. At most one per parent. Native global stop authoritative. No external probes. |
| ANCHOR | Completed first TT-move fail-low, valid nondecisive shallower TT value, requested first-move depth >= nominal minus one. First qualified quiet ordinal 2–5 with positive native statScore receives at most one existing LMR ply of relief. No forced move selection or extra pruning bypass. |

CREDIT intentionally requires a finite, nondecisive previous bestValue and excludes TT move and TT-PV nodes. Cost references include qualifying completed cutoffs even if their later main-history bonus is neutral/nonpositive; only positive actual rewards are modified. MIRROR/ANCHOR/REBOUND retain standard guards on check, decisive values, excluded move, singular extension, mate and TT-PV. REBOUND is supported for explicit fixed nodes or movetime, not ordinary clock allocation. Its charged_nodes covers explicit verification only; subsequent native re-searches may also change. For fixed time the admission estimate is based on current mean node rate; actual time is charged in nanoseconds. Soft allowance is not a hard subtree limit. All depth thresholds are native requested depths; search results may be bounds.

## Verified so far

- Four independently committed native patches; 36 search.cpp hunk contexts and counts independently checked against the exact pinned S000 source and applied in memory. Each embedded header matches the standalone header.
- Standalone C++17 arithmetic/reference tests actually compiled and ran with GCC 14.2.0, -O2 -Wall -Wextra -Werror -fsanitize=undefined, both normal and LOBE_CMRA_DIAG. Blob IDs: header 4c21dd03f9a95c12c8c76f6a292e0bb0ab47080e, tests 21303e7ebd220e8b343084936fde49eefb7b6a54.
- Full engine compilation, native smoke/parity gates, position activation and Windows Arena execution **not yet performed**. No playing-strength claim.

## Build (PowerShell, separate checkout)

From the existing LOBE repository, with all other chess jobs stopped:
```powershell
git fetch origin research/lobe-cmra-quartet
git worktree add --detach ../LOBE-CMRA origin/research/lobe-cmra-quartet
cd ../LOBE-CMRA
$D = "Stockfish2LOBE/experiments/CMRA-QUARTET"
$Arena = "$HOME\chessprogram\LOBE-Arena"
$Build = "$Arena\cmra-quartet-build-v1"
$Net = "$Arena\nexus-quartet-build-v2\CONTROL\Stockfish2LOBE\engine\src\nn-1a298aa575a0.nnue"
$env:Path = "C:\msys64\ucrt64\bin;C:\msys64\usr\bin;$env:Path"
py -3 -u "$D/build.py" --net "$Net" --out "$Build" --make "C:\msys64\usr\bin\make.exe" --cxx "C:\msys64\ucrt64\bin\g++.exe" --arch native --jobs 8
```
Adjust paths to installed assets; use a fresh output directory. Build compiles five competitive binaries and eight separate DIAG/OFF twins; applies the established isolated Git byte-roundtrip verification; checks NNUE fingerprint, perft4 splits, distinct competitive executable hashes, and fixed-node bench parity of each OFF twin vs control and each DIAG twin vs corresponding competitive binary. No automatic games. If any gate fails, retain logs and report the failure; do not bypass it. Diagnostic counters use stderr and never influence competitive choices. Time-mode parity is not guaranteed due to timing variation.

## Activation gate

Prepare a separate diagnostic file with at least 500 unique valid nonterminal EPD or FEN positions (one per line), spanning phases and tactical/quiet positions. These must not be competitive holdout roots. Install python-chess if absent. The audit runs both 100K and 1M nodes, fresh hash/history each position, and saves per-position counters. A short smoke audit with --count 20 intentionally cannot pass the admission gate. Full audit requires >=100 actual interventions and >=5% of sampled positions activating per mechanism. The aggregate thresholds are engineering screening criteria, not tuned optima.
```powershell
$Audit = "$Build\activation-audit.json"
py -3 -u "$D/activation_audit.py" --build "$Build" --positions "C:\path\diagnostic-positions.epd" --out "$Audit" --count 500
```
Use a separate output path for smoke runs. If a mechanism fails, inspect its counters before changing coefficients. Audit report binds exact competitive and diagnostic binaries to the verified build manifest.

## Competition

The historical Windows run_nexus_v2.py is not present on the archived branch, so this experiment has a self-contained python-chess UCI runner rather than relying on an unavailable adapter. It is not identical to Fastchess; it starts from EPD/FEN (no pre-root history), claims legal draws automatically and counts a 300-played-ply cap as a separately reported draw. Use the same opening source and runner conditions for all arms. No forced alternative searches or MultiPV. Six independent game workers, one engine thread per process, 32 MB hash, absolute executable paths, verified binary and NNUE fingerprints. Exact archived RAE/SCP/NEXUS roots and diagnostic roots excluded. This does not prove opening-lineage independence.
```powershell
$Openings = "C:\path\fresh-openings.epd"
$Out = "$Arena\cmra-quartet-100k-v1"
py -3 -u "$D/arena.py" --build "$Build" --audit "$Audit" --openings "$Openings" --out "$Out" --mode nodes
py -3 -u "$D/arena.py" --build "$Build" --audit "$Audit" --openings "$Openings" --out "$Out" --mode nodes --pilot --run
py -3 -u "$D/arena.py" --build "$Build" --audit "$Audit" --openings "$Openings" --out "$Out" --mode nodes --run
```
Pilot is one opening, both colors, all four arms (8 games); included in frozen 320-game plan. No tuning on pilot outcomes. To resume, repeat identical command; accepted receipts and PGN/JSONL hashes are checked. STOP file prevents new admissions; remove after processes exit to resume intentionally. RUNNING lock prevents two cooperating runners sharing output; never delete while active. Fresh game attempts are retained after failures. There is no global lock against unrelated programs. Avoid concurrent heavy workloads. Equal-time run: use new output and --mode time --ms 200. Use separate holdout roots when testing generalization. Summary includes per-arm WDL, paired pentanomial/CI, depth, NPS, nodes, quiet-complex played-move proxy (not candidate allocation). Native timing does not account for host Python overhead; per-move wall time also archived. The runner is newly written and requires local functional pilot.

## Scientific interpretation

CREDIT: reward efficiency without degrading later move quality. MIRROR: test whether local negative evidence justifies extra reduction. REBOUND: confirmed reversals per charged nodes. ANCHOR: investigate alternatives after insufficient TT recommendation. Eligibility is not intervention and intervention is not improvement. Direct per-search counters are emitted by DIAG; full internal candidate-to-final-PV lineage attribution and causal counterfactual instrumentation are not yet implemented. No claim of final-PV survival from aggregate counters. Referee comparisons are separate from match play. Freeze thresholds before competition. Fixed-node and time screens are discovery, not confirmation. Any later DEFER/DISSENT combination belongs to a separate factorial experiment.

See DESIGN.md and telemetry_schema.json for the exact diagnostic semantics.
