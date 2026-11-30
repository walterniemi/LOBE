# E010 native discovery screen · 2026-11-30

**Disposition: keep both patches experimental.** In the original Black-to-move position, both patches chose the deep referee's 28...Re2 at 100K nodes. All three builds played 28...Qg6 in both 200 ms runs. After forcing Qg6 on the board, the interaction preserved White's 29.d7 at both budgets; the additive build switched to 29.Rd3. The additive terms account for the parent-position change at 100K. The interaction term made a difference in the child position. These two roots come from one game.

| Position | Stockfish 19 | Additive | Interaction |
| --- | --- | --- | --- |
| Before Black's 28th, 100K | Qg6 | Re2 | Re2 |
| Before Black's 28th, 200 ms × 2 | Qg6 both | Qg6 both | Qg6 both |
| After 28...Qg6, 100K and both timed runs | d7 | Rd3 | d7 |
| Constructed back-rank control, all runs | h4 | f4 | g4 |

All three avoided 1.d7? Re1# in the back-rank control. In the Black overlapping-feature example from round 1, all three chose 30...Bd4 at both budgets. The [complete position-level results](screen.jsonl) contain every short choice, budget, elapsed time, NPS, common reference move, forced score and bound. The [diagnostic excerpt](../../case_files/CF001/04-full-history-trace.json) records why a single visit to d7 cannot establish excessive reduction as the cause.

## Referee checks

The common 2M-node unrestricted referee itself picked Qg6 in CF001. In fresh forced searches, several root scores ended on bounds. Only two or three positions per build yielded a numeric signed CP loss at 100K; the overlap is too small for a general mean-loss claim. Repeated 200 ms searches use the same ten roots. A separate 10M-node unrestricted check on the original position switched to Re2. From Black's perspective the 10M forced score for Re2 was −97 cp (lower bound) and Qg6 was −453 cp (unbounded UCI report). The exact difference remains open.

In the White-to-move child position, a separate 10M-node frozen-referee run gave 29.d7 +448 cp and 29.Rd3 +97 cp in matched forced searches. Both reported scores are unbounded, a 351 cp difference for White. The unrestricted referee selected d7. The candidate and referee binary hashes differed as expected.

## Cost and verification

| Native build | Median NPS, 100K nodes (10 searches) | Median elapsed, 200 ms (20 searches) | P95 elapsed, 200 ms |
| --- | ---: | ---: | ---: |
| Stockfish 19 | 968,144 | 205.1 ms | 218.3 ms |
| Additive | 962,192 | 205.1 ms | 206.8 ms |
| Interaction | 1,016,986 | 205.4 ms | 210.6 ms |

Elapsed includes UCI handling and reset. P95 uses nearest rank. These single-host measurements describe this run. Every build passed starting-position perft depths 1–4 and Kiwipete depth 3. Three runner regression tests cover move/score alignment, independent forced searches and bound handling.

- Pinned Stockfish: `edb0d9db6731067ec50ce619ff372b463bc4dd5d`. Linux x86-64, AMD EPYC 9V74, GCC 14.2.0, `make -j4 build ARCH=native` (x86-64-avx512icl), no PGO. Searches were serial; one engine thread, 32 MiB hash, MultiPV 1, pondering off. OS CPU affinity was unrestricted within the workspace allocation.
- NNUE SHA-256: `1a298aa575a085434d29027978dc36867fe9c5bcea9376654b7a8eba1e52dfc2`.
- Discovery JSONL SHA-256: `9c382f74438f2c2608b2b229c5a415c2821578be4a25620f9ea73961a1ac6185`. Corpus order is fixed. Per-position build order rotates and the second timed pass reverses it.
- Baseline/referee binary: `1f374c34efcc48326ee5b2d611803cedfd1a10fa253c046daec7a11c5e01a63e`.
- Additive binary: `970d2a5e2ae71c45494dc9c334faf08c20a5add291fd6238ccadd27987284670`.
- Interaction binary: `13125be5954db2096251a813a36eca4e4045c6ef6d001b898b7710cffb15890b`.
- F003 diagnostic binary: `1e38a612b4cc8ae94dc94b65bded9a3b0ba2777ec79e5e41b1eb98cc183f514d`.

See the [reproduction commands](SPEC.md). No Elo or iPhone performance estimate follows from this screen.
