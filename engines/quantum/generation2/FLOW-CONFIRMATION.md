# FLOW confirmation and mechanistic research

Discovery evidence: QREL-FLOW 13/19/8, 56.25%, descriptive +43.66 Elo, opening-pair bootstrap [-17.39,+107.54]. QREL-1 was absent from the discovery tournament. No superiority or causal claim is established. The endgame signal and blunder counts are exploratory; one game contributes heavily. The mechanism only relieves existing LMR on eligible quiet knights and cannot recover already-pruned moves.

## Confirm first (fixed horizon)

100 new shared roots, two colors, 200 games each for unchanged QREL-FLOW and unchanged QREL-1 versus clean SF19, 400 total. No head-to-head variant games. Reuse exact three archived binaries, pinned NNUE, 10+0.1, 1 thread and 32 MiB, same four game and four reviewer slots, D15/D20 production-style review. Existing Generation I and II roots and other recorded roots excluded. No coefficient changes or diagnostic overhead in competitive builds. Fixed horizon; no optional stopping on favorable scores. Primary gate: full cohort and positive lower 95% paired bootstrap bounds for FLOW vs stock and FLOW minus QREL-1 score on the same roots. Report both effects even if unresolved. Root selection is a raw-line reservoir, not uniform over unique openings. This is a proposed resource-conscious follow-up, not guaranteed statistical power.

Console shows game starts, game outcomes and live W/D/L/estimated Elo after every accepted game. No position-by-position review spam. Review admission stops at last accepted game and active reviews checkpoint; no backlog drain. Optional explicit review-only mode requires removing reviews/STOP first. Same hardware/probe as discovery; if changed, run a separate probe and freeze a new study profile. Same CLI flags and source commit on resume. No changes to historical studies. Do not rebuild existing binaries. No automatic match launches.

```powershell
cd C:\Users\walte\chessprogram\LOBE-OCTET
git fetch origin refs/heads/research/qrel-flow-confirmation:refs/remotes/origin/research/qrel-flow-confirmation
git worktree add --detach ../LOBE-FLOW origin/research/qrel-flow-confirmation
cd ../LOBE-FLOW
$gameCPUs = "0,1,2,3"
$reviewCPUs = "4,5,6,7"
py -3 -u engines/quantum/generation2/run_flow_confirmation.py --game-cpus $gameCPUs --review-cpus $reviewCPUs
# Explicitly start after preview passes:
py -3 -u engines/quantum/generation2/run_flow_confirmation.py --game-cpus $gameCPUs --review-cpus $reviewCPUs --run --batch-seconds 3600
```

Existing probe uses these exact masks (32 logical CPUs available in discovery). 3600 seconds is soft admission limit, not duration prediction. Repeat same command if games remain. ZIP at end. Do not switch commit mid-study.

## Mechanism experiment

Separate offline matched-board fixed-node and fixed-time searches of stock, QREL-1 and FLOW, fresh hash and full history. Stratify by material phase and knight presence. Compare actual candidates from identical positions using existing F004 constrained D30, exact-depth and convergence qualification. Non-differing choices stay in denominator; unresolved never counted as inferior. Discovery positions are not holdout evidence. No intervention counterfactual from root-only observation; need separate diagnostic build logging relation, history, phase, nominal and original depth, actual relief, subtree nodes and result. Node expenditure of relieved subtree is not incremental cost without matched control. Future FLOW adaptive, guardian, budget, oracle, memory and phase are isolated ablations, not part of this confirmation. Do not tune against confirmation roots; further held-out tests required.

Native winners already ran on user's Windows host. New runner source has not been executed locally. No native engine runs authorized by this commit.

## Runnable matched-board pilot

Separate offline diagnostic, 24 discovery boards, 8 in each of three predefined material/knight strata. One board per opening root within each stratum. 3 frozen engines x 3 budgets (200k nodes, 1M nodes, 250ms) x 24 = 216 individual searches. No D30 runs. Fresh hash per search, full history, rotated sequential engine order. Exports matched choices and only differing candidates for later F004. Compare disagreements with denominators including agreements. This measures choice changes, not strength, and does not include internal intervention telemetry. Run only after timed competition stops.

```powershell
py -3 -m unittest discover -s engines/quantum/generation2 -p "test_flow_confirmation.py"
py -3 -u engines/quantum/generation2/flow_matched_diagnostics.py
# Explicit offline pilot; no competitive matches or D30
py -3 -u engines/quantum/generation2/flow_matched_diagnostics.py --run
```
