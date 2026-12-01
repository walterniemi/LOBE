# N003-C — independent candidate-discovery pilot

Purpose: address the 66 singleton candidate sets in N003, without spending
another billion teacher nodes. This is a fresh development cohort, not a
confirmatory holdout or N004 training set. Reuse the N003 selector and freeze
a separate 100-root pool after excluding original N003, N002, and all
original N003 exclusions. Verify source hashes, game IDs and normalized
root boards. Select the existing selector's predetermined five members per
stratum (20 total); interleave strata. The original deep-audit flag is just
a membership marker here, not an instruction to launch D30.

From the original research checkout (NOT SANI validation worktree):
    
    py -3 -m unittest discover -s research/engine/experiments/N003C -p test_candidate_metrics.py
    py -3 -u research/engine/experiments/N003C/run_n003c.py
    py -3 -u research/engine/experiments/N003C/run_n003c.py --run --roots 4

Repeat --run --roots 16 only after inspecting the four-root result. --roots
counts NEW roots, not a total target. No prompts, downloads, builds, native
patches, or training. Requires the original N003 corpus and original
source/exclusion files; exact cached N002 small/full binary and NNUE hashes.
Explicit asset/source paths supported. No run concurrently with other engine
jobs. Optional --stop-file is checked between roots; Ctrl+C can interrupt a
root, which must be repeated. Completed root records are saved atomically;
ZIP includes available cumulative results even on errors.

Baseline = source move, small cold 25/50/100/200K and 200ms final choices,
and full cold 50K choice. Restrict the same root-move pool (all legal moves
minus baseline union) separately at 10/25/50K with the full engine. No
search inherits previous TT state. No alternative when pool is empty.
Grade distinct union candidates that are nonterminal and not in check with
cold forced 50K and 200K searches. Native static-evaluation parity is NOT
tested here; static_candidate only means board eligibility. Record legal
candidate sets, raw UCI reports, exact/bounded scores, and actual nodes.

One provisional sibling preference requires interval separation >=25cp,
same direction at both forced tiers. Mate/missing/ambiguous scores abstain.
No D30 labels or training acceptance. Distinct normalized child-board pairs
and occurrence counts are both reported. Transpositions and opening-family
independence require more work before training.

Each arm is evaluated as baseline plus only its own nomination. Standalone
cost includes baseline screen/discovery and its candidate grading, with
actual restricted-search nodes; incremental cost includes its added search
and grading. Shared forced grades are cached across arms, but costs are
charged to every arm that would require them. Report actual experimental
search nodes separately; never sum standalone arm costs as actual spend.

Four-root screen first, then freeze 20-root policy selection before N003-D
deep audits. The nominal upper bound per root is 3,010,000 fixed nodes plus
one 200ms search (7 baseline moves + 3 alternatives, at most 10 eligible
candidates, 250K forced each, 375K small fixed, 50K full, 85K restricted).
Actual UCI overshoots are recorded, not silently capped. No chess-strength
claim; prioritize new stable sibling evidence per incremental node and
coverage across strata. N003-D will independently audit precision and
compare acquisition schedules before N004 training.
