# F001 — PGN mining
Use python-chess (pip install -r research/engine/forensics/requirements.txt). pgn_analyzer.py parses the actual PGN, verifies legal replay, records full root FEN plus UCI history, and ranks changes in consecutive mover-relative annotations. Scores use Fastchess signed pawn units converted to cp. Mate annotations are preserved but not subtracted. Candidate ranking is exploratory, not causal. Records include winner/draw/loser; subsequent own evaluations may reflect multiple causes. JSONL is generated locally. See benchmark README. search_tomography.py and counterfactual_analyzer.py share F002 runner for repeated budgets and forced searches. Native replay and trace results are recorded in the E010 report.

## F003 focused reply trace

Use a clean, separate worktree at the research pin. From the LOBE root, after setting `R`, `SF` and `PIN` as in [the E010 build procedure](../experiments/E010/SPEC.md):

```sh
git -C "$SF" worktree add --detach "$R/results/f003" "$PIN"
git -C "$R/results/f003" apply "$R/patches/F003-reply-trace.patch"
make -C "$R/results/f003/src" -j4 build ARCH=native
python "$R/forensics/search_tomography.py" --engine "$R/results/f003/src/stockfish" \
    --positions "$R/experiments/E010/discovery.jsonl" --limit 1 --nodes 100000 \
    --trace-line h6g6 d6d7 --iterations --out "$R/results/cf001-trace.jsonl"
```

The two UCI moves select a root move and the reply to watch. The trace covers the child main search, TT hits/cutoffs, legal move rank, quiet pruning, budgeted depth, re-search, return bounds and beta cutoffs. Entry at depth zero hands off to quiescence. Bulk quiet skipping or an earlier cutoff can leave a move unvisited. A missing event by itself does not identify a pruning cause. Internal values use Stockfish search units; UCI CP scores are recorded separately. Use clean release builds for timing. Replay from the PGN root retains board history; search hash and history tables start cold.

## F004 depth-controlled referee

See [the deep referee](F004-deep-referee.md) for the depth-30 ceiling, frozen-referee pilot command, convergence criteria and scored output format.
