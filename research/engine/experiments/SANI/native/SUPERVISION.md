# N004 / POL historical supervision intake

Read-only, Python standard library. No python-chess, engine, fitting or
native parity invoked. Run with five original archives:

    python prepare_supervision.py --c N003C.zip --d N003D.zip --a ACQ002A.zip --b ACQ002B.zip --three ACQ003.zip --out development.json

Retain original identities/history, raw archived child FEN, exact root-side
checkpoints, child-side D30 score, within-search drift, and distinct alternate
report D30 values. Compare the primary N003D report or the designated fixed
30M arm only; never pick the best score across arms. Reused identical reports
are counted once in repeat diagnostics. Duplicate normalized boards are
flagged rather than averaged. All rows are development-only; qualification
at D26/28/30 does not qualify a static neural training target. Native ordering
scores and consequence weights remain unknown. Never treat these data as
a fresh holdout. Report hashes are canonical JSON fingerprints, not source
file hashes; the ZIP hashes identify the original archives.

Actual run against the five uploaded 2026-12-01 archives:
43 roots, 91 candidates, 50 selected pairs, 47 exact unique board-eligible
value targets, 16 qualified ranking pairs across 15 roots (14 both boards
eligible), zero known inferior final selections among qualified pairs.
Zero production-accepted labels. The result is a development inventory,
not a training or playing-strength result. Existing N004 optimizer and
neural branch are untouched.

Kernel benchmark (g++ 14.2.0, AMD EPYC 9V74, -O3 -Wall -Wextra -Werror,
three runs, ns per operation):
scalar 21.7491 / 21.2294 / 21.5909;
dual 40.1242 / 40.9959 / 40.3969;
pair recompute 1644.58 / 1589.68 / 1635.64;
POL feature/readout 65.5853 / 67.9516 / 72.9274.
ASan/UBSan run passed. Same kernel bytes verified by Git blob ID.
These measurements exclude full chess search and legal move extraction.
