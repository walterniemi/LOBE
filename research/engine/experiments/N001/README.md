# N001 · Evaluation foresight

Use `preflight.py` to inventory the training machine and verify an unchanged network through its serializer. Use `atlas.py` to compare the raw network, adjusted static evaluation and searched scores on the same position. Both scripts require Python 3.11+. The atlas also uses the repository's python-chess dependency.

## Two frozen baselines

| N0 | Inputs | Hidden widths | Trainer checkout |
| --- | --- | --- | --- |
| Native SF19, `nn-1a298aa575a0` | Full threats, PP_3Wide, HalfKAv2_hm | 1024 / 32 / 32, eight layer stacks and eight PSQT buckets | [official trainer at 9f72946](https://github.com/official-stockfish/nnue-pytorch/tree/9f72946529c4187d3679014036cd22c3be419716) |
| LOBE browser smallnet, `nn-61e7af4bb97d` | P_hm, 768 mirrored piece-square inputs | 1024 / 32 / 32, eight layer stacks and eight PSQT buckets | [smallnet trainer at 1a81735](https://github.com/sscg13/nnue-pytorch/tree/1a81735b332898ad0ffc73021b1842a729fc2973) |

Both engine targets are based on SF19 commit `edb0d9db6731067ec50ce619ff372b463bc4dd5d`. Lichess applies its smallnet patches for the browser. The trainer pins match the source features and dimensions. The round-trip command establishes weight preservation with the actual installed checkout and engine. [Native architecture](https://github.com/official-stockfish/Stockfish/blob/edb0d9db6731067ec50ce619ff372b463bc4dd5d/src/nnue/nnue_architecture.h) · [Browser build and patches](https://github.com/lichess-org/stockfish-web/tree/v0.5.0/patches/sf_19_smallnet)

## Local preflight

Run from the LOBE root in PowerShell. Use an existing directory on the intended training drive for `--storage`. Repeat `--data` for each location containing training binpacks.

```powershell
$R = "research/engine"
$N = "$R/experiments/N001"
$Full = "$R/upstream/stockfish/src/nn-1a298aa575a0.nnue"
$Small = "app/engine/nn-61e7af4bb97d.nnue"
$A = "../LOBE-Arena/stockfish-e000.exe"
python "$N/preflight.py" inventory --native $Full --smallnet $Small --storage . --data "$R"
```

Inventory reports verified network headers, host RAM, GPU information when available, free disk space, and binpack paths and sizes under the supplied locations. Omit `--smallnet` if the browser assets have not been fetched. The counts cover only the directories named.

Use the pinned trainer's own Python environment and dependencies for the round trip. For example, after checking out the native trainer at the revision above, run:

```powershell
python "$N/preflight.py" roundtrip --profile native --trainer ../nnue-pytorch --net $Full --engine $A
```

This imports N0 into PyTorch, exports its weights, loads each file into the same engine and compares canonical serialized parameter payloads. The outer file description can change. The process exits unsuccessfully on a mismatch. For the browser net, supply `--profile smallnet`, the smallnet trainer checkout, `--net $Small` and a native UCI executable built with the matching P_hm architecture and SF19 debug commands. The WASM module itself runs through LOBE's browser adapter.

## First case · CF001

```powershell
python "$N/atlas.py" --engine $A --nnue $Full --referee $A --ref-net $Full --positions "$R/experiments/E010/discovery.jsonl" --id CF001 --after h6g6 --after e8e2 --out "$R/results/n001-cf001.jsonl"
```

This selects Black's original position and its two legal children after **28…Qg6** and **28…Re2**. Each nonterminal board gets five independent cold searches at depths 4, 8, 12, 16 and 20 (one thread, 32 MiB). A separate four-thread, 512 MiB frozen native referee searches to a maximum nominal depth of 30 and records 26, 28 and 30 from that search. The default safeguard is 50 million nodes per search. The stock Windows referee digest is built in. Use `--referee-sha256` for another independently verified stock binary. A four-thread referee can vary between runs.

The raw trace records the PSQT plus positional network output in internal units and its engine-normalized centipawns. The adjusted static value is the SF19 debug evaluation with zero optimism. Search can also apply history-dependent corrections. Every discrepancy is qualified D30 minus the corresponding score, in centipawns from the evaluated board's side to move. For the two children, `original_mover_pov` also supplies the static scores and D30 from Black's perspective. These are searches from child positions. Earlier CF001 forced-move searches began one ply earlier.

Checked positions retain searched values and omit static values. Mate, bound, missing-depth and node-cap-unconfirmed reports retain their statuses. Only qualified numeric endpoints enter the distributions. Optional `--syzygy DIRECTORY` adds a separate five-valued WDL label when the matching local tables are available. WDL assumes a zeroed halfmove clock and is never converted to centipawns.

For larger runs supply full-history JSONL (`id`, `root_fen`, legal UCI `history`, matching `fen`), plus optional string `tags` such as `quiet-defense` or `advanced-pawn`. The corpus `group` serves as the default category. Choose roots with repeated `--id` or `--limit N`. The final summary gives counts, signed bias and absolute errors per category. Position rows retain moves, PVs and node counts for investigating when the preference changed. A completed run ends with a summary and requires a new output filename.

For N1/N2/N3, keep independent games out of training and position selection. Compare broad fine-tuning, extra difficult positions, and short-search discrepancies within the **same** N0 architecture. Score these atlas results alongside matched-node and matched-time move quality, independent competitive games, and browser latency before attributing a strength improvement to learned weights.
