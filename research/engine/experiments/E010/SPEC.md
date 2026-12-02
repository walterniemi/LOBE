# E010 — Short-budget ordering of quiet pawn pushes

The first interaction tests a quiet passed-pawn push to the seventh rank that also attacks an enemy rook or queen. In CF001, 29.d7 attacks the rook on e8 and White's queen on d4 supports d7. Support is descriptive and does not enter this experiment.

| Build | Ordering bonus |
| --- | --- |
| E000 | Original pinned Stockfish 19 |
| Additive | +256 for a passed pawn advancing to the relative seventh rank, +256 for a pawn push attacking a rook or queen from its destination |
| Interaction | Identical additive terms plus 256 when both are true |

Units are move-ordering points. All three constants were chosen before the screen. Both patches are complete alternatives against the same pin. They touch only normal pawn moves in the quiet move scorer. A pawn on the sixth rank qualifies as passed before moving if no opposing pawn blocks the push or occupies either adjacent square on the forward seventh rank. A normal quiet push already requires an empty destination. The definition applies to both colors. The single interaction coefficient implements the two-feature fixed-phase cross term.

## Reproduce

From the LOBE repository root, initialize the pinned submodule and use the same compiler and architecture for all builds. The baseline executable must come from the clean submodule. The following commands use POSIX shell syntax.

```sh
git submodule update --init -- research/engine/upstream/stockfish
R=$(pwd)/research/engine
SF=$R/upstream/stockfish
PIN=edb0d9db6731067ec50ce619ff372b463bc4dd5d
test "$(git -C "$SF" rev-parse HEAD)" = "$PIN" || exit 1
test -z "$(git -C "$SF" status --porcelain --untracked-files=no)" || exit 1
mkdir -p "$R/results"
make -C "$SF/src" -j4 build ARCH=native
for variant in additive interaction; do
    work="$R/results/e010-$variant"
    git -C "$SF" worktree add --detach "$work" "$PIN" || exit 1
    git -C "$work" apply "$R/patches/E010-$variant.patch" || exit 1
    make -C "$work/src" -j4 build ARCH=native || exit 1
done
python -m pip install -r "$R/forensics/requirements.txt"
python "$R/benchmarks/compare_e010.py" --baseline "$SF/src/stockfish" \
    --additive "$R/results/e010-additive/src/stockfish" \
    --interaction "$R/results/e010-interaction/src/stockfish" \
    --out "$R/results/e010-screen.jsonl"
```

The runner replays ten positions from [discovery.jsonl](discovery.jsonl). Nine records come from the archived control PGN, including two consecutive CF001 positions. One constructed control has 1.d7? Re1#. The extra game positions were selected by feature, side, opening pair and history length before scoring. The four ordinary positions have neither target feature available to the mover at the root. These are discovery positions. Independent validation requires fresh openings and positions.

For each position the runner rotates build order, searches at 100K nodes, then runs two 200 ms searches in opposite orders. Searches are serial, single-threaded, with 32 MiB hash and fresh game state. The stock baseline judges all distinct choices once per position at equal forced-root limits (default 2M nodes). Inspect score bounds, CP loss, chosen move, throughput and elapsed time by group. Agreement produces ties; positions from one game and repeated timings do not add independent evidence. See the [screen results](RESULTS.md).
