# LOBE Research II — Rational Computation, Adaptive Evaluation, High-Performance Search, Exact Endgames, Computational Memory, and Competitive Risk

## Executive synthesis

This installment covers Parts 7–12 of **LOBE Research II** and is designed to join, not replace, Parts 1–6. The private LOBE repository was **not directly accessible through an authorized GitHub connector in this research session**, so I have not independently re-read `research1.md`, `e18.md`, `quantum.md`, `quantumideas2.md`, `quantumideas3`, or `research/stockfish-e000`. Consequently, the reported LOBE statuses supplied in the research brief—E017/E018, E020, E025, F003–F006, N002–N004, the pinned Stockfish 19 commit, and the mobile WASM configuration—are treated below as **project context to be verified**, not as newly established findings.

The public baseline has changed materially since some earlier LOBE work. Stockfish 19 was released on September 5, 2026 at commit `edb0d9d`; its release introduced the SFNNv16 architecture, pawn-pair features, quantization-aware training, universal CPU-feature-dispatched binaries, native WebAssembly targets, and—importantly for Part 8—**removed the secondary neural network that had existed since Stockfish 16.1**. The official release says this removal improved strength because the small network had underperformed in some positions. citeturn927799search0turn927799search1 The separate Lichess `sf_19_smallnet` WebAssembly build is therefore not equivalent to the official Stockfish 19 evaluator: it is a size-optimized patched build based on the same release commit and uses a different NNUE file. citeturn927799search5

That fact sharpens the central conclusion of this report:

\[
\boxed{\text{LOBE should not optimize for fewer computations in isolation.}}
\]

It should optimize for **signed decision improvement per displaced resource**.

A computation that saves nodes but changes a move for the worse is harmful. A computation that improves an evaluation but consumes nodes that would have discovered a stronger tactical reply may also be harmful. A larger evaluator with better static accuracy can lose playing strength if its latency shifts search depth unfavorably. Conversely, a slower computation can be beneficial if it is applied very rarely and prevents high-regret failures. This is exactly the domain addressed by rational metareasoning: Russell and Wefald formalized computation selection as a decision problem under uncertainty, while Horvitz developed related models of bounded rationality, flexible computation, and optimal stopping. citeturn615942search0turn615942search5turn615942search12 Hay, Russell, Tolpin and Shimony later emphasized that computation selection is better represented in many settings as a Bayesian **selection problem** than as an ordinary reward-collecting bandit, because the reward often arrives only through the eventual external decision. citeturn615942academia32

The most promising unifying architecture emerging from Parts 7–12 is therefore not a replacement search algorithm. It is a thin **computational-allocation layer** that observes inexpensive search state and selectively invokes existing mechanisms—extra verification, reduced reduction, richer evaluation, additional root effort, or no intervention at all. This would connect directly with Parts 1–6: E017/E018-style search-trajectory prediction supplies failure-risk features; decision-aware NNUE supplies calibrated uncertainty; compression and ISA research supplies inexpensive relational signals; and Part 7 supplies the decision rule governing whether any of them are worth using.

The proposed objective should be written as a **net utility**, not merely an EVC ratio:

\[
G(a\mid s,B)
=
\underbrace{
\mathbb E\!\left[
R(D_0)-R(D_a)
\mid s
\right]
}_{\text{expected regret reduction}}
-
\lambda_B
\underbrace{
\mathbb E[C_a\mid s]
}_{\text{direct cost}}
-
\underbrace{
O_a(s,B)
}_{\text{opportunity cost}}
-
\underbrace{
H_a(s)
}_{\text{expected harmful-intervention cost}}.
\]

Here \(a\) is a computational action, \(s\) the current search state, \(B\) the remaining resource budget, \(R\) decision regret, \(C_a\) direct computation, \(O_a\) the value of displaced search, and \(H_a\) the expected cost of interventions that actually make the final decision worse. The action should be taken only when estimated \(G>0\), preferably with a safety margin. A ratio such as

\[
\frac{\mathbb E[\Delta R]}{\mathbb E[C]}
\]

is useful for ranking candidates under a constrained budget, but it does **not** by itself solve finite-budget allocation, correlated actions, nonstationary search costs, or stopping. Russell and Wefald's framework already motivates the distinction between computation utility and raw information gain, and Hay et al. make clear why myopic computation selection can differ from the globally optimal metalevel policy. citeturn615942search6turn615942academia32

The highest-value immediate research direction is therefore:

> **Train and test a tiny signed computational-gain predictor using counterfactual forced-search interventions on existing LOBE failure cases, without yet changing the live search policy.**

This is preferable to immediately implementing a new cascade, memory system, or opponent model because it tests the foundational proposition behind several of them: whether cheap observable signals can actually predict when extra computation has positive *net* value.

## Rational metareasoning and computational allocation

Russell and Wefald's key conceptual move was to treat a reasoning operation itself as an action whose value derives from its influence on the eventual real-world decision. Their game-tree work applies that idea directly to selective search. citeturn615942search0turn615942search13 Horvitz independently developed decision-theoretic control of flexible computation, including reasoning under uncertain resource limits and stopping when further computation no longer has sufficient expected utility. citeturn615942search4turn615942search19 These are unusually relevant to modern chess because Stockfish already implements an enormous collection of manually evolved computation-allocation rules—LMR, futility pruning, null-move pruning, history-based pruning, TT cutoffs, aspiration windows, singular-style mechanisms, and depth- and move-dependent reductions—rather than searching all legal moves uniformly. Current Stockfish's `search.cpp` still explicitly constructs move-number/depth reduction tables and computes context-dependent reductions. citeturn588826search1

### Bayes risk, actual policy gain, and counterfactual regret

Suppose root actions are chess moves \(m\in M\), and after current evidence \(D\) the engine has posterior beliefs over their true utilities \(U_m\). The current Bayes action is

\[
m_0=\arg\max_m \mathbb E[U_m\mid D].
\]

An ideal, costless information source \(Y\) has expected value

\[
\operatorname{VOI}(Y)
=
\mathbb E_Y\!
\left[
\max_m \mathbb E[U_m\mid D,Y]
\right]
-
\max_m \mathbb E[U_m\mid D].
\]

Under coherent Bayesian assumptions this quantity cannot be negative because the agent may always ignore \(Y\). But a **real computation policy** can absolutely have negative value. It consumes time, changes the search state, uses approximations, may trigger an erroneous search heuristic, and can displace other valuable computation.

For a real intervention \(a\), define final chosen moves under baseline and treatment as \(m_0\) and \(m_a\), evaluated by an independent deep referee \(V^\star\):

\[
\Delta_a
=
V^\star(m_a)-V^\star(m_0).
\]

For side-to-move normalized values, \(\Delta_a>0\) means the intervention improved the decision and \(\Delta_a<0\) means it hurt it. The **signed net gain** is then

\[
G_a
=
\Delta_a
-
\lambda_N(N_a-N_0)
-
\lambda_t(t_a-t_0)
-
\lambda_E(E_a-E_0).
\]

Node, time, and energy terms should not normally be mixed blindly; choose the cost dimension matching the competition constraint. Fixed-node and fixed-time experiments answer different questions. A method that wins at equal nodes but loses at equal time has demonstrated improved search selectivity but insufficient implementation efficiency.

This construction solves an important methodological problem for E018-style experiments. A triggered extra visit is not automatically useful because the counterfactual question is not “did the search change?” but:

\[
\text{Would the final decision have been better had this computation occurred, compared with what the displaced computation would have achieved?}
\]

That requires paired counterfactual interventions.

### Censoring, selection bias, and randomized interventions

If training data includes only positions where an existing trigger fired, the learned policy inherits the trigger's selection bias. Similarly, if a deeper referee is only run on positions whose root move changed, unchanged cases become censored and the estimated intervention effect is inflated.

The clean experimental unit is therefore:

\[
(position,\ seed,\ budget,\ action)
\]

with `action ∈ {baseline, intervention}` randomized among eligible positions. Both arms receive identical initial state, TT policy, thread count, network, opening, compiler, and resource budget. For a fixed-node test, an intervention's nodes must come from the same total budget rather than being added free. For wall-clock tests, treatment gets the same elapsed budget.

Mate and bound scores need their own representation. Do not regress raw mate values together with centipawns. Store a target tuple such as

\[
y=(\text{class},\text{distance},\text{bound}),
\]

where class distinguishes ordinary evaluation, winning mate, losing mate and tablebase-class values; bound distinguishes exact/lower/upper. Training examples whose independent reference remains bounded or unresolved should either use interval losses or be excluded from exact-regret fitting.

### Finite-budget control

The globally correct formulation is a finite-horizon metalevel MDP:

\[
V(s,B)
=
\max
\left\{
U_{\text{stop}}(s),
\max_{a:C_a\le B}
\mathbb E[
V(s',B-C_a)\mid s,a
]
\right\}.
\]

Exact solution is unrealistic inside a chess search. A practical approximation is a compiled policy:

\[
\hat G_a(s)
=
b_a+\sum_i w_{ai}\phi_i(s),
\]

with integer features \(\phi_i\), integer weights \(w_{ai}\), and a conservative gate

\[
a^\star =
\begin{cases}
\arg\max_a \hat G_a(s), & \max_a \hat G_a(s)>\theta(B),\\
\text{baseline}, & \text{otherwise}.
\end{cases}
\]

Useful cheap features include depth, move ordinal, root/PV status, static-eval/search-score difference, change in root best move, score velocity, aspiration failure count, TT-hit state, TT-bound type, history values, reduction magnitude, remaining nodes or normalized time, and a compact measure of sibling score separation. These signals already exist or are close to data current search code maintains, minimizing instrumentation cost. Current Stockfish additionally maintains continuation histories and correction histories, showing that persistent low-cost search-context statistics are already central to modern search. citeturn551479search0turn448787search0

A minimal implementation should remain fail-safe:

```cpp
int gain =
      W0
    + W_DEPTH * depth
    + W_REDUCTION * reduction
    + W_INSTABILITY * pvInstability
    + W_SCORE_ACCEL * scoreAcceleration
    + W_TT_BOUND * ttBoundFeature
    + W_MARGIN * rootMargin
    + W_BUDGET * remainingBudgetBucket;

if (gain > threshold
    && depth >= MIN_DEPTH
    && remainingNodes >= reserve
    && !isMateScore(score))
    search_with_one_ply_relief();
else
    search_baseline();
```

No probability interpretation is warranted until the model is calibrated. If probabilistic output is desired, fit calibration on an independent set and report reliability curves, Brier score/log loss, and expected calibration error.

### What would constitute progress over E017/E018

LOBE's earlier trajectory work, as supplied in the project context, appears to have tested specific trigger families. The next advance is conceptual: move from **trigger prediction** to **causal intervention-value prediction**.

The preregistered screening criteria I recommend are:

| Outcome | Criterion |
|---|---|
| Advance | Positive mean signed referee gain on unseen opening families **and** no material wall-time regression after intervention cost |
| Revise | Predictive AUC/ranking signal exists, but equal-time gain disappears |
| Reject | No out-of-sample separation between predicted-high-value and predicted-low-value interventions, or harmful interventions offset benefits |

The first experiment should be offline and small: collect perhaps tens rather than thousands of eligible roots from existing failure-atlas positions, randomize a small set of search interventions, use the existing independent deep-referee procedure, and ask only whether **ranking of intervention value is learnable**. No Elo claim should be made from that phase.

## Adaptive evaluation cascades

Adaptive computation has substantial precedent outside chess. BranchyNet showed that samples can exit a deep network early when an inexpensive branch is sufficiently confident; Graves' Adaptive Computation Time formalized input-dependent computational depth; sparsely gated mixture-of-experts architectures demonstrated conditional activation of model capacity; and cost-sensitive classifier cascades explicitly optimize feature-acquisition cost. citeturn860131search0turn860131search3turn860131search4turn860131search10 None establishes that a chess cascade will outperform a single NNUE, because chess has unusual constraints: extremely high evaluation frequency, incremental accumulators, tight cache budgets, and a search process that magnifies small latency changes.

This is especially important because Stockfish itself has already run a real natural experiment. Stockfish 16.1 introduced a secondary neural network for inexpensive evaluation of easily decided positions; Stockfish 19 retired that secondary network, with the release notes explicitly saying the small net underperformed in some positions and that removing it improved strength. citeturn551479search7turn927799search0 Consequently, “use a tiny net for easy positions” is **not** novel and should not be LOBE's default hypothesis.

Current official Stockfish master exposes a single `network.evaluate(...)` path in `evaluate.cpp`. citeturn551479search5 Its accumulator implementation is already sophisticated: per-thread refresh caches (“Finny Tables”), incremental updates, a hybrid king-move update path, active threat and pair features, and logic that chooses between forward update, backward update, hybrid refresh and cached refresh. citeturn551479search3turn551479search4 Any LOBE cascade that ignores this existing conditional computation is likely to underestimate the true baseline.

### A defensible cascade

A better design is not necessarily four independent networks. It is:

\[
L_0 \rightarrow L_1 \rightarrow L_2 \rightarrow \text{search verification}
\]

where escalation reuses previous work whenever possible.

Let \(C_j(x)\) be incremental cost of escalating from level \(j-1\) to level \(j\), and \(R_j(x)\) expected decision regret after using level \(j\). The optimal level is

\[
j^\star(x)=
\arg\min_j
\left[
\mathbb E R_j(x)+\lambda C_{\le j}(x)
\right].
\]

The key subtlety is **pre-escalation features**. “Disagreement between cheap and expensive evaluator” is useful only after the expensive evaluator has already been computed; it cannot justify whether to compute it in the first place unless its result is cached from another path. The first-stage gate must therefore depend on features already available cheaply: search volatility, material/phase, current static-to-search disagreement, bound type, history/correction magnitude, PV status, score margin, tactical flags, and accumulator refresh state.

A second post-escalation gate may then use evaluator disagreement to decide whether Level 3 verification is justified.

A prototype could look like:

```cpp
EvalResult evaluate_adaptive(Position& pos, SearchState& s) {
    CheapFeatures f = cheap_features(pos, s);

    if (!gate1(f))
        return level1_nnue(pos);

    EvalResult v1 = level1_nnue(pos);
    EvalResult v2 = level2_extra_head_or_features(pos, v1);

    if (gate2(f, v1, v2))
        s.request_targeted_verification = true;

    return combine(v1, v2);
}
```

The strongest architecture would probably share an accumulator and make Level 2 a small extra projection, relational head, or extra feature block rather than maintaining a wholly separate large feature transformer. That links naturally to Parts 2–5.

### Hysteresis and cascade pathologies

Adaptive systems can thrash when decisions oscillate near a threshold. Introduce hysteresis:

\[
\theta_{\uparrow}>\theta_{\downarrow},
\]

so once an expensive level becomes active within a local search context, it is not immediately deactivated because the score moves slightly.

The major failure modes are:

- gate latency costs more than it saves;
- two accumulators double memory traffic;
- “easy” positions are exactly those where a cheap net confidently makes rare catastrophic errors;
- gate training sees expensive labels for all examples, while deployment only sees them for selected examples;
- network escalation disrupts cache locality;
- fixed-node strength rises while equal-time strength falls.

That last failure is particularly important. Every cascade experiment should produce three results: evaluator accuracy, fixed-node search quality, and fixed-wall-clock playing quality.

The baseline set should include official SF19 single-net evaluation, any LOBE pinned evaluator, and—only as an informative historical/engineering comparator—a dual-net or smallnet configuration. The Lichess Stockfish 19 smallnet WASM build is explicitly a patched size-optimized variant, so it should not be confused with official Stockfish 19. citeturn927799search5

## High-performance computing and faster calculations

Stockfish 19 now ships universal binaries that automatically select appropriate CPU features and officially supports x86-64, ARM64, RISC-V, LoongArch and WebAssembly targets. citeturn927799search0turn927799search2 That makes architecture-specific performance a moving target: LOBE should maintain a **portable scalar semantic reference** and derive optimized kernels from it rather than making one SIMD implementation the specification.

### Arithmetic correctness first

For an integer neural dot product,

\[
y=\sum_{i=1}^n w_i x_i,
\]

a vector implementation is only semantically equivalent to scalar code if signedness, widening, multiplication width, accumulation width, saturation behavior, shift semantics and final rounding match.

For \(w_i,x_i\in[-128,127]\),

\[
|w_i x_i|\le 16129.
\]

A length-\(n\) worst-case signed accumulation can therefore reach

\[
|y|\le 16129n.
\]

This bound must be evaluated for each kernel before choosing 16-, 32- or 64-bit partial sums. Intermediate saturation is not interchangeable with final clamping.

Intel's documented VNNI families provide fused integer dot-product accumulation operations; AVX-512 provides 512-bit packed-vector operations, while newer processors may also expose AVX2-width VNNI functionality. Actual instruction availability must be detected rather than inferred from “x86-64.” citeturn813208search0turn813208search1turn813208search2

Arm provides signed and unsigned dot-product instructions such as `SDOT` and `UDOT`, which multiply groups of 8-bit elements and accumulate widened results into 32-bit lanes. Crucially, Arm documentation notes that dot-product capability is architecture/version dependent and, for some earlier architecture revisions, optional. Therefore Apple Silicon support should be determined from compiler target/runtime feature evidence or device-specific documentation, **not inferred merely from AArch64**. citeturn813208search6turn813208search7

### WASM is a separate platform

WebAssembly fixed-width SIMD uses 128-bit `v128` vectors. Relaxed SIMD became part of WebAssembly 3.0, but relaxed instructions explicitly permit implementation-dependent results for certain operations. citeturn267027search2turn267027search8 For NNUE integer kernels, operations chosen for speed must therefore be audited for deterministic equivalence. If a relaxed instruction permits semantics that can vary across hardware, it should not be used in a path advertised as bit-exact unless the relevant operands and instruction semantics make the variation irrelevant.

Multithreaded WASM also has deployment requirements. Browser `SharedArrayBuffer` availability is tied to cross-origin isolation; MDN documents the required COOP/COEP conditions and the `crossOriginIsolated` check. citeturn267027search5 This means native and browser benchmarks must remain separate. A native ARM result says almost nothing about browser scheduling, JIT code generation, timer precision, thermal behavior or cross-origin deployment overhead.

### Profiling protocol

No LOBE runtime claims are made here because no benchmark was run. The recommended protocol is:

```text
Freeze:
  source commit
  NNUE hash
  compiler + exact version
  compiler flags
  OS build
  CPU model
  thread affinity
  hash size
  thread count
  governor/power mode
  browser + version for WASM

Measure:
  wall time
  nodes
  NPS
  cycles/node
  instructions/node
  branches/node
  branch misses/node
  L1/L2/LLC misses/node
  bytes read/written if available
  NNUE evaluations
  accumulator incremental updates
  accumulator refreshes
  average evaluation latency
  p50/p95/p99 evaluation latency
  energy if platform counters permit
  temperature/frequency over long run

Repeat:
  cold process
  warm process
  fixed FEN suite
  fixed-node search
  fixed-time search
  single thread first
  multi-thread separately
```

Performance counters are platform specific. Linux `perf` can expose many hardware events where permitted; browser JavaScript generally cannot. Browser testing should therefore use high-level latency/NPS and external power/thermal instrumentation where appropriate rather than pretending browser counters equal native PMU data.

Stockfish's transposition table code illustrates the importance of cache-aware layout: current master packs three entries plus packed key bits into a **32-byte cluster**, explicitly with cache-line considerations, and prefetches clusters where useful. citeturn349397search2 This is a useful model for LOBE additions: every new metadata field has a cache cost. Adding four bytes of theoretically useful “search intelligence” can be detrimental if it expands a structure across a cache-line boundary.

### Bit-exact optimization checklist

A proposed optimization should pass exhaustive/random differential tests:

\[
f_{\text{scalar}}(x)=f_{\text{SIMD}}(x)
\]

for legal inputs and stress values around overflow/saturation boundaries. Tests should cover negative values, extreme int8/int16 inputs, misalignment if supported, odd dimensions, tail loops, endianness assumptions and make/unmake cycles.

The sequence is:

**semantic parity → microbenchmark → engine benchmark → fixed-node chess test → equal-time chess test.**

An NPS increase is only an intermediate metric. Search behavior is nonlinear: a layout change can increase throughput while changing timing, TT contention or thread interaction in ways that harm strength. Multithreaded search may also be nondeterministic even if the evaluator itself is bit-exact.

## Tablebase knowledge, exact endgames, and distillation

Stockfish's current Syzygy interface explicitly represents five WDL classes:

\[
\{-2,-1,0,+1,+2\}
\]

corresponding to loss, blessed loss, draw, cursed win and win. citeturn588826search6 A cursed win is theoretically winning absent the fifty-move constraint but becomes drawn under the relevant rule-50 interpretation; blessed loss is the corresponding losing position rescued by that rule. Python-chess's Syzygy documentation provides the same five-way semantics and explains DTZ ranges. citeturn349397search0

**DTZ is not DTM.** DTZ measures distance to a zeroing move under Syzygy's conventions, not distance to checkmate. Current Stockfish separately probes WDL and DTZ and contains explicit rule-50-aware root ranking logic. citeturn588826search6turn349397search1 A learned model must never override a valid exact probe.

### Distillation target

For position \(x\), define five-class WDL target \(y_W\), DTZ target \(y_D\), and optimal move set \(M^\star(x)\). A multi-task loss could be

\[
\mathcal L =
\lambda_W \operatorname{CE}(p_W,y_W)
+
\lambda_D\,w_D(x)\,\rho(\hat d-d)
+
\lambda_M
\left[
-\log\sum_{m\in M^\star(x)}p(m\mid x)
\right].
\]

\(\rho\) should be robust, such as Huber loss, because raw DTZ magnitude can contain long tails. The move-set loss is preferable to arbitrarily choosing one “best” move when multiple moves preserve exact optimality.

Rare errors should be explicitly weighted. A false classification between unconditional win and draw can matter far more than a small DTZ error:

\[
w(x)=
1+\alpha\,
\mathbf 1[
\text{critical WDL boundary}
].
\]

But rare-error weighting creates calibration tradeoffs, so report both weighted decision loss and unweighted calibration.

### Leakage-resistant split

Random position splitting is inadequate because adjacent tablebase states are highly correlated. A proper hierarchy should include:

1. **position-lineage split** — successors/predecessors from the same sampled trajectory stay in one partition;
2. **canonical/transposition split** — canonicalized equivalent states do not cross train/test;
3. **material-family split** — hold out complete material classes where feasible;
4. **unseen larger-class test** — evaluate generalization from covered lower-cardinality motifs into positions outside exact training coverage.

Canonicalization must preserve the semantics of pawn direction, side to move, castling where relevant, en passant legality, and rule-50 state. Not every board reflection is a valid label-preserving symmetry.

For covered positions with a legal exact probe:

```cpp
if (tablebase_available(pos) && probe_is_valid(pos))
    return exact_tablebase_result(pos);

auto pred = endgame_model(pos);     // heuristic only
use_for_ordering_or_eval(pred);
```

The strongest use case may not be “replace tablebases with a compressed net.” Exact tablebases are too valuable. A better hypothesis is **learn tablebase geometry and use it outside probeable states**, for example in 8+ piece positions, move ordering before reaching coverage, or fortress/conversion recognition.

Rejection should be severe: if a tablebase-trained feature improves in-domain classification but does not improve unseen-material or matched-time engine outcomes, it is not a competitive advance.

## Computational memory, search reuse, and persistent knowledge

Modern Stockfish already implements multiple forms of computational memory. The transposition table stores move, value, static evaluation, depth, bound type, PV flag and generation; current master packs entries into 32-byte clusters and combines depth and age in replacement decisions. citeturn349397search2 Search also maintains main, capture, pawn, continuation and correction histories. citeturn551479search0 NNUE uses accumulator stacks plus per-king-square refresh caches so that expensive accumulator states can be reconstructed from cached state rather than rebuilt. citeturn551479search3turn551479search4

Therefore LOBE's E025-style “warm memory” should be evaluated against an already memory-rich baseline.

### Four levels of reuse

These must not be conflated:

| Reuse class | Permitted semantic use |
|---|---|
| Exact identity with valid state | Exact value/bound subject to normal TT conditions |
| Same position, weaker search context | Possibly admissible bound or ordering information |
| Related position | Heuristic ordering/evaluation hint only |
| Similar motif | Learned heuristic only; never a proof-quality bound |

A similarity embedding does not turn two different chess states into transpositions.

### State validity

A reusable record's validity can depend on more than piece placement:

\[
K =
(
\text{board},
\text{side},
\text{castling},
\text{en-passant},
\text{rule50},
\ldots
).
\]

Search reuse additionally depends on depth, bound semantics, mate-score normalization, search window, and possibly engine/network version. Repetition is especially path dependent: two visually identical boards may have different repetition histories. Warm memory must therefore never manufacture an exact repetition-sensitive bound from approximate similarity.

Mate values stored in transposition tables normally need ply-relative normalization when written/read. Any persistent scheme must preserve the baseline engine's mate-distance conventions exactly.

### Value-based replacement

A theoretical replacement score is

\[
S(e)
=
\frac{
P_{\text{reuse}}(e)\cdot V_{\text{reuse}}(e)
}{
B_e+\eta L_e
},
\]

where \(B_e\) is bytes occupied and \(L_e\) estimated bandwidth/cache cost. But implementing a full predictor per entry would defeat the purpose.

A practical approximation could reuse already stored fields:

\[
\hat S(e)
=
a\,\text{depth}
+b\,\text{exactBound}
+c\,\text{PV}
-d\,\text{age}
+e\,\text{reuseCountBucket}.
\]

The current Stockfish TT already uses depth, PV/exactness and age concepts in overwrite decisions. citeturn349397search2 LOBE should first determine whether one or two additional bits can produce measurable benefit before enlarging entries.

Because Stockfish's current cluster is exactly 32 bytes, adding metadata can change layout and cache behavior. citeturn349397search2 A four-byte per-entry research feature could therefore be far more expensive than its arithmetic count suggests.

### Persistent cross-move memory

Across moves in a game, warm reuse can be valuable because the next root is often a child of the previous tree. But testing must distinguish:

- baseline TT naturally retained across searches;
- LOBE-specific extra memory;
- history heuristics already retained;
- engine restart/cold state;
- network accumulator caches.

Recommended conditions are `cold`, `normal baseline warm`, and `experimental warm`, all with equal **total memory**.

Stress tests should include repetition-heavy positions, en-passant edge cases, castling-right changes, near-50-move states, hash collisions, deep mate scores, network replacement, and deliberately stale entries.

Persistence across *games* is a separate competition-rule issue. It should default off unless the event explicitly permits it. No private or opponent-derived information should be persisted beyond the authorized competition context.

## Opponent-aware strategy, competitive risk, and integrated roadmap

Objective chess evaluation and practical tournament utility are not identical. If a position's calibrated result probabilities are

\[
p=(p_W,p_D,p_L),
\]

then under ordinary game scoring,

\[
U_{\text{game}}=p_W+\tfrac12p_D.
\]

For a match where only a win advances, or where standings produce asymmetric utility, the correct objective is instead

\[
U(m)=
p_W(m)u_W+
p_D(m)u_D+
p_L(m)u_L,
\]

with utilities determined by the actual competition state. Centipawn score must not be substituted directly for \(p_W\); it is not itself a calibrated result probability.

Opponent conditioning can be formulated as

\[
m^\star=
\arg\max_m
\mathbb E_{\pi\sim P(\pi)}
[
U(m,\pi)
],
\]

where \(P(\pi)\) represents uncertainty about an opponent's response policy.

A robust version is

\[
m^\star=
\arg\max_m
\min_{\pi\in\Pi}
U(m,\pi),
\]

or a distributionally robust interpolation between expected exploitation and worst-case protection.

The safest architectural location is **root-level selection**, not NNUE. Keep objective position evaluation intact and adjust only the utility assigned to root outcomes. That avoids contaminating TT semantics with opponent-specific values and greatly simplifies testing.

A root-only policy can impose a bounded exploitability constraint:

\[
U_{\text{obj}}(m)
\ge
U_{\text{obj}}(m_{\text{best}})
-\epsilon
\]

before considering opponent-conditioned utility. In other words, LOBE may select a practically awkward move only among moves whose objective loss is within a preregistered tolerance.

This is particularly important against elite engines. Against an opponent close to objective play, exploitable stylistic deviations may be extremely small, and opponent modeling can easily overfit. The hypothesis is more plausible against heterogeneous or weaker populations than as a primary route to defeating Stockfish.

Only legitimate information should enter the model: public past games, declared time control, current legal clock state, tournament scoring rules, and permitted pregame knowledge. It should never rely on hidden telemetry, unauthorized profiling, external assistance during a game, or exploitation of software vulnerabilities.

### Integrated dependency map

Parts 1–12 now suggest the following architecture:

\[
\text{position}
\rightarrow
\text{incremental NNUE / relational representation}
\rightarrow
\text{search}
\]

with a parallel cheap state vector

\[
\phi(s)
=
[
\text{instability},
\text{bounds},
\text{depth},
\text{margin},
\text{history},
\text{TT},
\text{budget},
\text{risk}
]
\]

feeding a metareasoning controller:

\[
\phi(s)\rightarrow
\hat G(a)
\rightarrow
\begin{cases}
\text{ordinary search}\\
\text{less reduction}\\
\text{candidate verification}\\
\text{richer evaluator}\\
\text{extra root effort}
\end{cases}
\]

while exact Syzygy knowledge remains outside the approximation hierarchy and overrides it whenever a valid exact probe applies. Current Stockfish exposes five-valued WDL and DTZ through its Syzygy interface, so this override boundary can be explicit. citeturn588826search6

### Top research experiments

The ten experiments I would prioritize, in order, are:

1. **Counterfactual EVC dataset.** Randomize baseline versus one-ply-relief/verification interventions on existing failure-atlas roots and measure signed deep-referee gain at identical total nodes.
2. **Tiny integer EVC gate.** Train a linear or very small tree model on search-state features; evaluate calibration and out-of-family ranking of intervention value.
3. **Equal-time EVC integration.** Only if experiments 1–2 succeed, integrate the conservative gated intervention and measure wall-clock effects.
4. **Search-state feature ablation.** Compare PV instability, score acceleration, reductions, TT state, history and score-margin features to identify whether E017-style trajectory information adds signal beyond ordinary search features.
5. **Single-net conditional head.** Test a small optional head sharing the existing accumulator against a second full evaluator; this directly addresses the failure mode that led Stockfish 19 to retire its secondary network. citeturn927799search0
6. **NNUE kernel parity/performance.** Build scalar, AVX2/VNNI, Arm NEON/dot-product and WASM SIMD microbenchmarks with exact differential testing before any chess-strength experiment. citeturn813208search0turn813208search6turn267027search4
7. **Tablebase-distilled unseen-material test.** Train WDL/DTZ/move-set auxiliary targets on carefully partitioned Syzygy data and evaluate only on held-out lineages plus larger uncovered endgames.
8. **TT metadata budget test.** Add at most a few bits of reuse-value metadata while preserving or explicitly accounting for cluster size; compare equal-byte memory configurations.
9. **Warm-memory validity stress test.** Cold versus baseline-warm versus experimental-warm search across rule-50, repetition, castling, en-passant and mate-distance adversarial suites.
10. **Root-only risk utility.** Compare objective versus bounded opponent-conditioned root selection on frozen, held-out opponent populations; do not modify NNUE or interior TT values.

### Three strongest falsifiable hypotheses

**Metareasoning hypothesis.** Cheap search-state features can identify a subset of candidate computational interventions whose expected *signed counterfactual decision gain after opportunity cost* is positive on unseen opening families.

Reject it if out-of-family intervention ranking is no better than baseline heuristics or if equal-time gains disappear consistently.

**Shared adaptive-evaluation hypothesis.** Conditional extra computation can improve decision quality when it reuses the primary NNUE representation, whereas maintaining a substantially separate small/large evaluator pair is likely too expensive or inaccurate.

This is intentionally stricter than the original cascade concept because Stockfish 19's removal of its secondary net is direct evidence that dual-network conditional evaluation can fail competitively. citeturn927799search0

**Computational-memory hypothesis.** A tiny amount of validity-safe, value-aware metadata can improve reuse under a fixed byte budget without degrading cache behavior.

Reject it if gains exist only when extra memory is granted, or if equivalent additional baseline TT capacity performs as well.

### The single best next experiment

The best next experiment is **not a match**. It is a short, randomized, offline counterfactual study of computational interventions.

Take a frozen set of eligible roots independent of the earlier trigger-tuning set. At each root, execute baseline Stockfish-derived search and a small menu of permitted interventions—e.g. one-ply reduction relief, one candidate verification, or extra root effort—under the **same total node budget**. Record all cheap pre-intervention search features. Grade both final choices using the existing independent deep-reference protocol. Then fit a tiny model to predict signed intervention gain and evaluate it on a completely separate opening-family holdout.

The key quantity is:

\[
\boxed{
G_i
=
V^\star(m_i^{\text{intervention}})
-
V^\star(m_i^{\text{baseline}})
}
\]

with cost handled separately in the fixed-node phase and then explicitly in a later fixed-time phase.

Advance only if predicted high-value interventions produce positive signed gain on the holdout, harmful intervention rates are acceptably low, and the signal survives simple baselines such as depth, root score gap and existing trigger state.

This is the most informative next experiment because a positive result supports **three** later directions simultaneously: search-control metareasoning, adaptive evaluation, and computational memory allocation. A negative result is equally useful because it would tell LOBE not to build a complex architecture around a signal that does not generalize.

### Scientific counterarguments

The strongest argument against the whole metareasoning program is that Stockfish's search heuristics are already a highly optimized, implicitly learned allocation policy produced by years of distributed empirical testing. Current Stockfish continues to refine LMR, correction history, pruning, TT use and search interaction, and Fishtest validates engine modifications at massive scale. citeturn588826search1turn448787search5 A learned meta-controller may therefore rediscover weaker versions of existing heuristics while adding branches, state and latency.

The strongest argument against evaluation cascades is even more concrete: Stockfish tried a secondary network and later removed it. citeturn927799search0 LOBE should interpret that not as proof cascades cannot work, but as a requirement that any new cascade exploit **shared representations and extremely cheap gating** rather than merely reinstating a small-net/big-net design.

The strongest argument against tablebase distillation is information-theoretic: rare exact distinctions can require extremely high representational precision, and a compressed neural approximation need not retain them. Exact probes should therefore remain exact; learned representations should be judged on generalization outside the exact-covered domain.

The strongest argument against persistent computational memory is that additional metadata competes with TT capacity and cache locality. Current Stockfish's 32-byte TT cluster demonstrates how aggressively optimized this space is. citeturn349397search2 “More information per entry” can mean fewer useful entries per cache and lower throughput.

The strongest argument against opponent modeling is strategic: against a near-optimal engine, deviations worth exploiting may be smaller than the estimation error of the opponent model. Objective strength remains the primary target.

### Bibliographic anchors

The principal theoretical sources for Part 7 are Russell & Wefald's *On Optimal Game-Tree Search Using Rational Meta-Reasoning* (IJCAI, 1989) and *Principles of Metareasoning* (Artificial Intelligence, 1991, DOI `10.1016/0004-3702(91)90015-C`), plus Hay, Russell, Tolpin & Shimony's *Selecting Computations: Theory and Applications* (UAI, 2012). citeturn615942search0turn615942search6turn615942academia32 Horvitz's work on computation and action under bounded resources provides the complementary optimal-stopping/resource-control perspective. citeturn615942search4turn615942search12

For adaptive computation, the relevant anchors are Teerapittayanon, McDanel & Kung's BranchyNet (ICPR 2016, DOI `10.1109/ICPR.2016.7900006`), Graves' *Adaptive Computation Time* (`arXiv:1603.08983`), Shazeer et al.'s sparsely gated mixture-of-experts work (`arXiv:1701.06538`), and Xu et al.'s cost-sensitive classifier cascades. citeturn860131search0turn860131search3turn860131academia8turn860131search10

For the current chess baseline, Stockfish 19's official September 2026 release and current source are authoritative: SFNNv16, pawn-pair inputs, QAT, secondary-net retirement, universal binaries, WebAssembly support, modern correction-history search, incremental NNUE accumulator caches, 32-byte TT clusters and five-state Syzygy WDL are all directly documented there. citeturn927799search0turn588826search1turn551479search4turn349397search2turn588826search6

For hardware semantics, use Intel's Intrinsics Guide and ISA documentation, Arm's official `SDOT`/`UDOT` documentation, and the WebAssembly 3.0 specification rather than generic optimization claims. citeturn813208search0turn813208search6turn267027search8

The result of Parts 7–12 is therefore a narrower and more testable thesis than “add more intelligence.” **LOBE's differentiated opportunity is to learn the marginal value of computation while preserving the highly optimized deterministic machinery underneath it.** Parts 1–6 provide candidate representations and predictive signals; Parts 7–12 supply the economic rule governing when they deserve CPU time, memory bandwidth and search budget.