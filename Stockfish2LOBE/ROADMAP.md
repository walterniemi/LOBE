# Roadmap

1. S000: source import and tree/blob verification complete; next build pinned upstream and editable mirror, compare benchmark and UCI parity.
2. S001: preserve original E048-M448 patch and confirm under frozen settings.
3. S002: MVS search trace and equal-budget decision verification.
4. S003: history update mathematics; isolate a bounded update alternative.
5. S004: correction history residual learning with held-out positions.
6. S005: NNUE feature-transformer/accumulator profiling.
7. S006: ARM64 latency, cache and memory baseline.
8. S007–S015: independent experiments per registry, then interaction testing.
9. Native: rewrite only verified mechanisms with differential tests; C/C++ and SIMD decisions follow profiles.

No milestones are marked experimentally passed. Existing research artifacts remain where they are; reuse by exact reference.

## Dual-axis development

See [architecture](DUAL_AXIS.md). S016 begins with an opt-in observation build; its isolated C++ multiset test passed locally, but the native Stockfish build and profile are pending. S017–S021 are registered specifications. Keep the original S000 source at commit 99cbdc174bba11581872255d325dc29d6fdb663b; no app integration or strength promotion.

S016 Increment II: LIVE/FAST and exact VERIFY paths prepared; native compilation and parity pending. User-reported Increment I totals 788212 refreshes, 7027919 original vectors and 3484050 shadow minimum; raw archive not independently audited. Do not infer NPS gain from those counts.

S016 Increment II archived at 5d1f9e81436012399c8b08b9fa299bb2d5a57967: native arithmetic parity and vector savings reported, throughput screen negative. Increment III tests persistent bypass E0/E4/E8 and exact-match MEMO before considering FLA. No promotion unless independently repeatable throughput gain.

S016 Increment III frozen at 87e00a855688a6cdd4ba08bfc277c00f47a29137: all four economic candidates passed reported parity but median throughput below OFF in both workloads. RFC archived, no promotion. S017 Increment I opt-in observer and standalone signed-delta/checkpoint model prepared; native profiling pending. Do not combine RFC with FLA.

S017 Increment I native observation complete on supplied workloads; endpoint-only shadow penalizes future traversal and hybrid updates. Increment II T2S/T2A/T23 tile-major variants preserve all intermediate checkpoints. Standalone schedule tests passed; full native compilation, coordinate parity and timings pending. RFC stays disabled.

S017-II frozen at abe8c620182cb8686022bd140613fdc822e48385: supplied native results showed checkpoint parity and negative throughput for all three tile candidates. Archive current RFC/FLA-T; FLA-P conditional on measured runtime share. Prioritize decision quality per unit compute: S019-A/B observation, S019-C controlled recovery, then geometry/VOC, S020 predictive ordering, S018 TT-U and S021 learning. No experimental recovery policy enabled yet.

S019-I native observation complete (source 806d9d0478e1f7c005b915cbb66f348c82d41e47): archived development root traces passed reported parity, 46436 visits, 12437 genuine reduced fail-lows and 242 previously supported rejections. S019-II four R1 policies prepared with one recovery per root and equal node caps; no promotion or automatic referee/competitive runs. S016/S017 disabled. Prioritize signed referee-relative decision gain rather than crossing alpha alone.

S019-III: matched same-depth R0 / deeper R1 / observational P0, 108 frozen cases. Scoped return/TT/history/stack/stop provenance. Strict reproduction before interpretation. R1 referee evidence mixed; no promotion. N1, typed mutation identities and suppression conditional after native results.

S019-III replay observed 61 zero-descendant R0 TT-cutoff cases, nine changed final choices. S019-H prepared a five-arm history/cadence factorial on all 61; 53 had actual history mutations. H1 and N1 deferred. No promotion or claims of strength.

S019-H native archive completed: 61 cases, all nine final-choice changes eliminated by history suppression and preserved by cadence restoration; combined HB reproduced P0. H1 frozen direct native updates and conditional H2 mask tests prepared. H1 exact equivalence remains a hypothesis; no production policy or strength promotion.

S019-H1/H2 native archive verified (732 root requests, 61/61 ALL-B and ZERO-P0 equivalence, 610 direct transactions); no production promotion. H2B completes six pair masks and reports exact factorial contrasts. Optional H3 freezes C and L+C dose sweep. Native kernel unchanged at a43b4ce. H4 live plan derivation and independent holdout remain future work.

S019-H2B/H3 native archive completed; nonmonotonic strength response and continuation/low-ply mechanisms, one outstanding black-overlap f7f5 grade. H4-A1 cached certificate and live derivation implemented, no external mutation plan, 48 cached targets and 13 explicit non-TT abstentions. A2 fresh-TT pathway and independent admission/policy deferred. No promotion or native-equivalence claim.

S019-H4A1 native results complete: 375/375 reference trajectories, 48 cached cases reconstructed, 13 normal-return cases abstained, 960 plans' constituent operations checked. H4A2 adds one-ply Full-source fresh TT verification (two probes, one reversible position-level move at most) without recursive replay. Unified validation prepared; independent opportunities and predictive policy still deferred.

H4-A2 native validation complete (427/427, all 61 historical cases). H4-B pilot adds outcome-blind corpus freeze, live observation, matched action schedule and blind referee queue. Native pilot validation pending; no holdout search or policy fitting.

H4B pilot: 24 families, 104 active trials, two changed moves. Newer pinned referee gave +54 cp C100 and 0 cp LC50 (different binary from S019-F). H4B5 frozen bounded development experiment: remaining 48 roots, GAP/RANDOM/MemoryGap, C100, preregistered utility/risk/selection gates. Native source unchanged. No further expansion until graded results.
