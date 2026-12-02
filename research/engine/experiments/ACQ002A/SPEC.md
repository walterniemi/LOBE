# ACQ-002A: prospective paired 30M / 50M cap calibration

Use the exact completed N003-C ZIP, already in Arena/runs. Hash pinned.
From its 80 unused roots, deterministically select two per stratum using
SHA-256 seed ACQ-002A-v1. Selection uses only game IDs and FEN, not search
scores. No overlap with N003-C/D pilot game IDs or normalized root boards.
Same source pool, so not opening-family independent; development pilot only.

On each root, full frozen engine 1t32MiB nominates a free 50K winner and
a 10K alternative excluding that winner (not the entire N003-C candidate
union). This deliberately simpler two-candidate design isolates cap effects.
No filtering based on observed margins, check or outcome. If no alternative,
record no_pair, no replacement. Force both at 1M nodes, record as shared
development evidence for future ACQ-002B. It does not affect cap assignment.
Force each move independently at both 30M and 50M, depth 30, 4t512MiB,
fresh UCI game per search. Counterbalance cap order by root and move index.
Same exact qualification rule: aligned unbounded CP at D26/D28/D30,
consistent direction and absolute separation at least 25 at all three.
Mate/bounded/missing/unstable abstain. Keep both-only, one-only, opposite,
and unresolved outcomes; 50M is not ground truth. Report margin <100 cp
counts without interpreting them as difficulty or correctability.

Run from original research checkout with no concurrent jobs:
    
    py -3 -m unittest discover -s research/engine/experiments/ACQ002A -p test_protocol.py
    py -3 -u research/engine/experiments/ACQ002A/run_acq002a.py
    py -3 -u research/engine/experiments/ACQ002A/run_acq002a.py --run

Default eight NEW roots. Optional --roots 1..8, --stop-file checked
between roots. Completed root results saved atomically. If interrupted
mid-root, its unfinished/uncommitted work is repeated; actual reported
cost is for completed roots, not abandoned work. No strict wall-time
limit; nominal maximum for full pilot 1,296,480,000 nodes, UCI overshoot
may increase actual expenditure. Both cap arms are real separate searches,
not historical truncation or continuation. Shared acquisition cost charged
once to actual experiment, once to each hypothetical standalone arm.
No engine modifications, downloads, training or game matches. Cumulative
acq002a ZIP in Arena/runs. No automatic follow-on study. ACQ-002B
restart-aware adaptive escalation remains separate.
