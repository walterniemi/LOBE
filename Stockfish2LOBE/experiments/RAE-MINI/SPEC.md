# RAE-MINI v0.1 — Exchange admission by one-ply LMR

Status: experimental, uncompiled native integration at submission. No Elo claim.
Parent: 153b4f05fc3c49d34a55e558fe216901e452010f. Isolated from S019/CFA and from the RAE evidence branch.

## Policy
OFF: macro absent (parent binary). OBS: LOBE_RAE_MINI=1, record only.
MINI: LOBE_RAE_MINI=2, one extra ply in the *existing* late-move reduced
probe, never below depth 2. Preserve native adaptive fail-high re-search
and its existing history updates. No hard move exclusion, no change to
evaluation, qsearch, ProbCut, root/PV searches or normal time management.
Normal native history and TT updates can differ downstream in MINI.

Only full-strength single-thread MultiPV1 unrestricted fixed-node or
movetime searches, no root tablebase, no depth/mate/ponder/infinite or
clock-managed search. Initial screen: non-PV, not TT-PV/followPV, later
move, depth >=4, no check/evasion, no preceding capture, normal same-type
N/B/R capture, equal non-pawn material and pawn count, nonnegative
nondecisive static and search eval, nondecisive alpha/bestValue, no
king blocker, no TT move, no excluded search, no extension, no seekMate.
Native reduced depth must be >=3 and < nominal.
After the existing do_move, require exactly one geometric opponent
attacker on destination, no current friendly attacker on destination,
non-king legal forward recapture, no promotion and no checking reply.
This is a deliberately narrow proxy, not proof that the exchange is
forced, materially balanced over a full line, or strategically safe.
A non-recapture reply can be stronger; x-rays or tactics can remain.
Nonnegative evaluation and king-blocker guard are NOT a comprehensive
defensive pressure detector. No new SEE, NNUE, TT probe, move generation,
extra make/undo, recursion, allocation or per-event logging. One
attackers_to plus legality/check checks only after cheap preconditions.
No direct resource saving claim: actual tree, CPU and depth may change.

## Evidence
Counters: screened (passed preconditions and native depth), eligible
(passed post-move geometry/legality), applied (depth changed), failhigh
(eligible initial probe completed with value>alpha), research (eligible
native deeper re-search initiated before stop). Counts are nested events,
NOT additive saved nodes. Emit one summary before bestmove. OBS must
match OFF normalized full scored UCI trace including nodes and bestmove.
MINI may differ; native fail-high re-search is not proof against false
fail-lows. No selection on active outcomes. No coefficient sweeps.
This is a mechanism smoke test, not independent validation.

## Run
Use run_mini.py with the original H4B5 development results ZIP (full hash
pinned), exact network and new output directory. First 3 IDs in each
ply group 040/041/060/061: 12 already-exposed development roots.
OBS-only default: 24 x 100K nominal nodes; --active adds 12, total
3.6M nominal nodes (plus perft correctness). Fresh processes, Threads=1,
Hash=32, MultiPV=1, tablebases off, full position histories. Serial runs.
Build OFF from parent and OBS/MINI from committed source. All perft splits
must match, all OFF/OBS traces must match before active searches start.
Record executable and net hashes, source, raw logs and changed decisions;
no automatic deep grading. No sealed holdout read. If no eligible events,
stop and report low coverage; don't relax the rule post hoc.
Changed move counts are not gains; independent referee required.
Future: independent families, same-node referee gain and downside,
equal-time 200ms and only then paired match. No current promotion.
