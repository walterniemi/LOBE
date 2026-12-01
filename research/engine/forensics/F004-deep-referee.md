# F004 deep referee

Grade candidate moves with frozen Stockfish 19 at a **maximum nominal depth of 30**. This is an offline native referee for F003/E017 research. Both the unrestricted search and every forced search receive the same depth and node limits. Defaults are depth 30, 50 million nodes per search, one thread, 512 MiB hash, MultiPV 1, pondering off and Syzygy probing disabled. A smaller depth or node cap can be requested. Stockfish's selective depth (`seldepth`) can exceed 30 on particular lines.

## Run the six-candidate pilot

From the LOBE root in the existing python-chess environment, use the original holdout corpus. The following PowerShell invocation uses the archived Windows Stockfish A hash. Adjust the paths for your checkout.

```powershell
$engineDir = "research/engine"
python "$engineDir/forensics/deep_referee.py" `
  --referee "../LOBE-Arena/stockfish-e000.exe" `
  --nnue "$engineDir/upstream/stockfish/src/nn-1a298aa575a0.nnue" `
  --positions "$engineDir/results/f003-holdout20.jsonl" `
  --candidate holdout-006 h4f4 --candidate holdout-006 b8a7 `
  --candidate holdout-014 d3e4 --candidate holdout-014 f3e4 `
  --candidate holdout-020 b5a4 --candidate holdout-020 c3c2 `
  --depth 30 --max-nodes 50000000 --hash-mib 512 `
  --out "$engineDir/results/f004-deep-pilot.jsonl"
```

Use a new output filename on each run. Supply another previously verified stock build with `--expected-engine-sha256`. The runner checks the binary and the complete pinned NNUE digest and explicitly loads that network. Linux and Windows analyses retain distinct referee identities. The run replays the complete move history from each corpus root FEN, verifies the reconstructed final board and candidate legality, and starts every search with fresh engine game state. A separate unrestricted search selects a reference move. If that move is new, it gets its own forced search. Repeated candidates at the same root are graded once.

## Read the archive

The first JSONL record identifies the candidates, corpus, engine, network and hashed configuration. Each completed position contributes one flushed record with the unrestricted search, all forced searches and their pairwise comparisons. Each search preserves its reported PVs, depth, selective depth, centipawn or mate value, bound flags, actual nodes, engine time and elapsed time. A final summary marks a complete run. Use these archives separately from the earlier 2M-node grades.

- **Qualified target CP** uses the last scored UCI line at the requested depth for the returned move. It needs a numeric CP score, both bound flags clear and evidence the node safeguard did not interrupt that iteration. `target_status` identifies missing depth, a bound, a different reported move, a possible node stop or a mate. A Stockfish UCI score is a search estimate.
- **Earlier checkpoints** at depths 26 and 28 come from the same trajectory. When the node cap is reached, the final observed iteration is treated conservatively even if its report has no bound flags. Earlier qualified checkpoints remain available. The runner records actual nodes, including small UCI overshoots.
- **Forced pair** uses the original side-to-move perspective. Positive `delta_cp` favors the first named move. A bound may support a one-sided interval. Missing or non-CP evidence leaves the numeric gap null. Mate reports remain separate and tablebase scores are outside this protocol.
- **Convergence** requires the same strict preference at 26, 28 and 30, with both consecutive changes in the gap at most 15 cp. The report includes the raw gaps and drift, and independently flags a target gap of at least 25 cp or 75 cp in absolute value. These thresholds are provisional. A smaller requested depth cannot qualify for three-checkpoint stability.
- **Reference loss** uses matched forced scores for the unrestricted referee's choice and the candidate, conditional on all three searches having qualified target CP reports. A negative difference is retained. A capped unrestricted search can leave this field null even when the two forced moves have a clear ordering.

Run the regression tests with `python -m unittest discover -s research/engine/forensics -p "test_*referee*.py"`. The existing 2M-node graders and trajectory pipeline remain available for earlier datasets.

## First pilot on the archived TWIC holdout

Frozen native Linux A (`1f374c34efcc48326ee5b2d611803cedfd1a10fa253c046daec7a11c5e01a63e`) used the same SF19 source and full net as the protocol above. Corpus SHA-256 was `1c20bc1f7d67905287d34c4b0ade69fdc5c3fbb0481a7c5c12a10061e468439a`. This is a new run with a different executable identity and hash-table size from the original Windows 2M grades.

| Holdout | Forced moves, first minus second | D26 gap | D28 gap | D30 gap | D30 scores, mover's CP |
| --- | --- | ---: | ---: | ---: | ---: |
| 006, Black | Qxf4+ versus Ba7 | +129 | +109 | +114 | 0, −114 |
| 014, White | dxe4 versus fxe4 | +422 | +565 | +614 | +668, +54 |
| 020, Black | bxa4 versus c2 | +157 | +182 | +120 | +648, +528 |

All six forced searches produced qualified CP at depth 30. The ordering agreed across all three checkpoints for each pair. Each pair exceeded the provisional 15 cp drift threshold on at least one step. In 006, the deeper referee supports the move preference used in the earlier recovery example; the earlier trajectory supplies the timing observation.

The unrestricted searches selected Qxf4+, dxe4 and bxa4 respectively. The 014 unrestricted search ended at 50,000,236 nodes with a nominal depth-30 score. Its last iteration is marked unconfirmed, so reference loss is null for 014. Both separate forced searches there qualified. The pilot used 195,911,839 actual nodes across nine searches in approximately 177 seconds of cumulative elapsed search time on this host.
