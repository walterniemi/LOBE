# ACQ-002B — prospective restart-aware teacher allocation

Eight fresh roots (two per category) selected using frozen SHA-256 rank
from the 72 unused roots of the N003-C pool after excluding N003-C/D and
ACQ-002A. Both historical ZIPs are pinned by SHA-256. Development only;
same source pool does not establish opening-family independence.

Shared evidence: full 1t/32 MiB free 50K, restricted 10K excluding free
winner, 1M forced per candidate. No selection by margins. No-pair roots
are not replaced. Deep search: frozen full engine 4t/512 MiB, D30,
fresh UCI game per action. Require exact aligned D26/D28/D30, same
direction and >=25 cp at every checkpoint. No mate/bound/missing credit.

A fixed: both siblings cold 30M.
B escalate: both siblings cold 10M; restart incomplete siblings at
30M only if 1M intervals separated >=25 cp or at least one 10M sibling
complete at all three checkpoints. Charge every restart in full.
C hard-first: shallower 1M reported depth first (missing before known,
UCI tie-break). If complete at D26/28/30, search second at 30M;
otherwise defer second. This rule is frozen, not calibrated.
D hard-audit: nested extension of C; two of eight roots preassigned
by a separate seeded hash rank. Restore a deferred sibling on those
roots. Audit assignment is independent of search scores, nominal
inclusion 2/8; may restore zero, one or two. No population CI claimed.
C/D share actual searches; D standalone cost includes C work.
A/B/C independently cold, rotation/reversal of arm order by root index.

Report actual experiment nodes (shared once, C/D overlap once), per-arm
standalone nodes, qualified pairs, small-margin pairs, exact D30 value
labels, board-eligible value labels (not in check/nonterminal), distinct
normalized child boards, missed/extra/opposite directions relative to A,
and deferrals. No claim that fixed A is truth or that board-eligible
labels are ready for N004. No correctability estimate or training.

From original LOBE research checkout, no concurrent engine jobs:

    py -3 -m unittest discover -s research/engine/experiments/ACQ002B -p test_policy.py
    py -3 -u research/engine/experiments/ACQ002B/run_acq002b.py
    py -3 -u research/engine/experiments/ACQ002B/run_acq002b.py --run

Default eight NEW roots; optional --roots 1..8, --archive/--prior for
exact same archives at alternate paths, --stop-file checked between
roots. Preview no writes/searches. Nominal maximum 202.06M/root =
60M fixed + 80M escalation + 60M combined hard-first/audit + 2.06M
shared. Full pilot <=1.61648B nominal, actual overshoots charged.
Interrupted partial root work may be repeated; report counts completed
roots only. Atomic root records and cumulative ZIP in Arena/runs.
No downloads, builds, native patches, training or match games.
