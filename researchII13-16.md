# LOBE Research II — The Mathematics, Information Theory and Computational Architecture of Competitive Chess Intelligence

## Scientific synthesis and competitive foundations

**1. Executive scientific findings**

The strongest conclusion from this investigation is that LOBE is unlikely to beat a current Stockfish simply by making its evaluator larger, adding a policy head, or selectively extending more moves. The more promising research program is to make **search, representation, and computation jointly decision-aware**: spend additional cycles only where they have measurable probability of changing the root decision; train representations against consequential errors rather than average centipawn error; and aggressively preserve NNUE’s incremental, integer, cache-local character. Current Stockfish development reinforces that lesson: its 2026 architecture is not static. Stockfish 19 was released on September 5, 2026 at commit `edb0d9d`, while master continued to change through late November; its documented SFNNv20 architecture dates from November 9, 2026, and master subsequently received search, history, attack-table, WASM and NNUE-network updates. citeturn373070search1turn392070search3turn540122search0turn540122search1

The current Stockfish NNUE is already materially more relational than earlier HalfKP-era descriptions suggest. Current source uses `K32H3` piece-square features, `FullThreats`, `PP_3Wide`, a 1024-wide transformed representation, 32-unit later layers, squared and ordinary clipped-ReLU paths, sparse-input affine transforms, integer arithmetic, multiple layer stacks, and incrementally maintained accumulators with per-king-square refresh caches. Therefore proposals such as “add threats,” “add pairwise pawn features,” “cache accumulators,” or “use a quadratic nonlinearity” are **not novel in the abstract**; LOBE must compare against the exact current implementation. citeturn392070search1turn540122search3

The best near-term LOBE opportunity is **search-aware training without a heavier deployed net**. Auxiliary training objectives for sibling ranking, root regret, tactical severity, deep-search disagreement and “verification needed” prediction can shape the same shared NNUE representation while being discarded after training. Knowledge distillation provides a published precedent for training a smaller deployed model from richer teachers, while quantization-aware training provides a mature framework for maintaining integer-only inference. Neither result proves chess strength, but both support the engineering premise that training-time complexity need not equal runtime complexity. citeturn983773academia8turn983773academia9

The second strongest opportunity is **learned computational allocation**, but only as a constrained residual around proven alpha-beta machinery. Current Stockfish search already adapts reductions using PV status, TT information, histories, cut-node characteristics, static evaluation, move count, checks/captures, SEE, singular searches and post-LMR re-search. A learned controller therefore should not replace LMR or pruning wholesale. It should predict the residual cases in which the existing selectivity regime is likely to be wrong, with explicit caps on extra depth/nodes and a mandatory fallback to conventional search. citeturn392070search4

The third opportunity is **relational compression that remains incrementally updatable**. A factorized interaction model such as

\[
f(x)=b+w^\top x+\sum_{k=1}^{r}\lambda_k (u_k^\top x)^2
\]

is mathematically close to factorization-machine ideas, where pair interactions can be represented by low-rank latent vectors and evaluated in linear rather than quadratic time in the number of active features. The crucial LOBE-specific question is not whether low-rank quadratic models exist—they do—but whether their projections can be updated on chess move deltas cheaply enough to beat current sparse NNUE representations in **decision quality per cycle and byte**. citeturn286815search5

The “harmonic” program survives this review, but in a narrower and more rigorous form. Graph spectra, low-rank bilinear features, Walsh–Hadamard-like structured transforms and symmetry-aware weight sharing are legitimate mathematical tools; “quantum-inspired phase” is not itself evidence of an advantage. Spectral graph networks and group-equivariant networks demonstrate useful representation-sharing principles in other domains, but chess’s pawn direction, castling state, en-passant state, side-to-move and history-dependent draw rules break many naive board symmetries. citeturn286815academia6turn286815academia7turn286815academia8

The fourth opportunity is **architecture-specific speed**, particularly for LOBE’s short-budget mobile target. Stockfish itself supports architecture-specific optimized builds, while Intel exposes AVX-512/VNNI integer dot products, Arm exposes 8-bit Advanced-SIMD dot-product instructions, Apple documents SIMD/cache/microarchitectural optimization on Apple Silicon, and WebAssembly 3.0 standardized relaxed SIMD in 2025. Faster inference matters only when wall-clock strength improves; NPS gains that worsen evaluation quality or search behavior are not competitive gains. citeturn373070search2turn585938search1turn585938search2turn585938search3turn585938search6

The fifth conclusion is negative but important: **do not build LOBE-NX as one monolithic multi-head runtime network first**. Policy, risk, value-of-computation and evaluation targets have different conditional distributions. Some depend only on the board and can share incremental board representations; others depend on search state—depth, alpha/beta bounds, TT state, candidate rank, node type, remaining time—and therefore cannot be safely cached inside a purely positional accumulator. Training-only auxiliary heads are the appropriate zero-runtime-cost baseline.

The repository-specific findings in this report require one qualification. I do **not** have fresh authenticated access to the private LOBE repository in this research environment. The descriptions of `research1.md`, `quantum.md`, `quantumideas2.md`, `quantumideas3`, `e18.md`, branch `research/stockfish-e000`, E017/E018/E020/E025/E047/E048 and N002–N004 below therefore use the prior audit context supplied for this investigation, not a fresh repository inspection. Current upstream Stockfish claims, by contrast, were independently checked against public current sources. No LOBE files, runs, training jobs or tournament workloads were modified or launched.

**2. Current competitive-engine landscape**

The public CPU alpha-beta baseline has moved significantly since the pinned LOBE SF19 baseline. Stockfish 19’s released commit remains `edb0d9d`, but current master in late November 2026 includes post-release search and low-level improvements. The November commit history includes changes to history updates, capture-history subdivision, sliding attack tables, repetition caching, null-move reduction, WASM SIMD slider attacks and NNUE data handling. Consequently every LOBE claim must be tested twice: once against the frozen SF19 research baseline for continuity and once against a dated current-master baseline for competitive relevance. citeturn373070search1turn540122search0

The network baseline also changed after SF19. Stockfish’s architecture history records SFNNv16 adding `PP_3Wide`, SFNNv17 removing the direct PSQT-like connection, SFNNv18 moving to `K32Q2` with expanded layer stacks and 8-bit feature weights, SFNNv19 switching to `K32H3`, and SFNNv20 expanding stack selection based on pawn layout and material conditions. The current architecture source exposes threat, pawn-pair and piece-square feature families together with a 1024→32→32 structure and sparse-input first hidden transform. citeturn392070search3turn392070search1

Lc0 represents the complementary GPU-oriented paradigm. Its engine separates search and neural backends, commonly uses policy/value output and also supports a moves-left head; its current documentation states that Lc0 moved from residual networks toward transformer-based networks and supports several search implementations. This makes Lc0 useful as a *teacher with different inductive biases*, not as an inference architecture to transplant blindly into a one-thread, short-budget mobile alpha-beta engine. citeturn479537search0turn479537search4turn479537search6

AlphaZero established the general policy/value self-play paradigm in chess, shogi and Go, and its result remains important evidence that value and policy can be learned jointly and used to focus search. It does **not** establish that the same architecture is optimal under Stockfish-style CPU latency constraints; AlphaZero’s search/computation regime is fundamentally different. citeturn155161academia7turn155161search1

Open alpha-beta competitors remain useful diversity baselines. Ethereal explicitly describes itself as alpha-beta plus a neural evaluator and uses OpenBench-style statistical development. Reckless is a current competitive open engine and appeared in the Season 29 TCEC ecosystem. TCEC’s current Season 30 archive shows a field containing Stockfish development, Integral, Reckless, Torch, PlentyChess, Lc0, Halogen and Pawnocchio, underscoring that “beat Stockfish” and “beat other engines” are distinct validation problems. citeturn479537search8turn373070search25turn142234search0turn142234search1

For LOBE, this yields three competitive classes: **mobile short-budget CPU/WASM**, where latency, cache behavior and accumulator cost dominate; **desktop matched-resource CPU**, where search innovations can be tested directly against Stockfish-derived and independent alpha-beta engines; and **elite heterogeneous competition**, where GPU engines and organizer-specific hardware make equal-resource comparison more complicated. TCEC’s rules allocate substantial hash, permit tablebases, disable pondering under its stated setup and impose engine-specific participation rules; therefore tournament eligibility and laboratory strength must be reported separately. citeturn649617search0turn142234search6

**3. Literature review**

The relevant literature falls into four interacting families. First, efficient incremental evaluation: NNUE explicitly exploits the fact that only a few binary input features change after a chess move, so the first affine layer can be maintained by adding and subtracting weight columns rather than recomputing the layer. Stockfish documentation also stresses integer quantization and accumulator-overflow constraints. citeturn392070search2

Second, compression: Shannon’s rate-distortion formulation formalizes minimum coding rate under an allowed distortion measure; Tishby, Pereira and Bialek’s information bottleneck asks for a compressed representation retaining information relevant to a target; deep-compression work showed that pruning, quantization and entropy coding can drastically reduce storage in conventional networks; tensor-train methods showed large parameter reductions in dense layers. These are transferable concepts, not directly transferable performance numbers. citeturn983773search6turn983773search3turn968281search0turn968281academia6

Third, relational structure: Rendle’s factorization machines show how pair interactions can be factorized for sparse data; Bruna et al. and Defferrard et al. provide graph-spectral constructions; Cohen and Welling provide a rigorous group-equivariance framework for exploiting exact symmetries. These provide better baselines for LOBE’s “harmonic” ideas than informal phase analogies. citeturn286815search5turn286815academia6turn286815academia7turn286815academia8

Fourth, computational allocation: rational metareasoning treats computations themselves as actions with value and cost. Lieder et al. formulate algorithm selection through value of computation and demonstrate learned selection in another domain; bounded-rationality research formally incorporates computation costs into decisions. Adaptive-computation work likewise shows that models can allocate different computation amounts to different inputs, while multi-exit-network literature formalizes accuracy/cost tradeoffs. None of those establishes strength in alpha-beta chess, but together they provide a defensible mathematical foundation for LOBE’s E017/E018 direction. citeturn155161search4turn155161search6turn155161academia8turn155161search9

**4. Mathematical foundations**

For this report, each proposal should be classified as **[T] established theorem**, **[E] published empirical result**, **[D] derived mathematical consequence**, or **[H] engineering hypothesis**.

The basic competitive objective is not NPS and not evaluator accuracy in isolation. Define action \(a\) as a root move, \(D\) as currently available search information and \(L(a)\) as downstream decision loss relative to a deeper reference. For a proposed computation \(c\),

\[
\operatorname{VOC}(c\mid D)
=
\mathbb E\!\left[\min_a L(a)\mid D\right]
-
\mathbb E\!\left[\min_a L(a)\mid D,c\right].
\]

This is a decision-theoretic value-of-computation construction **[D]**, inspired by rational metareasoning **[E]**. It must not be confused with observed intervention benefit. An actual extension can be harmful; its signed measured benefit should therefore be recorded as

\[
B_c=L_{\text{before}}-L_{\text{after}},
\]

with \(B_c<0\) explicitly allowed.

A useful controller should optimize **net utility**,

\[
U(c)=\mathbb E[B_c]-\lambda\,\mathbb E[C_c]-\rho\,\mathbb E[O_c],
\]

rather than only the ratio \(\mathbb E[B_c]/\mathbb E[C_c]\). Here \(C_c\) is direct compute cost and \(O_c\) is opportunity cost—the search that could have been performed elsewhere. Ratio objectives can favor tiny low-impact actions; net utility better captures a finite move-time budget. **[D/H]**

For decision-aware compression, ordinary reconstruction distortion is insufficient. Let \(W\) be original weights, \(\hat W\) compressed weights and \(A(x;W)\) the move selected after search. Define

\[
D_{\rm decision}
=
\mathbb E_x
\left[
R\!\left(A(x;\hat W),x\right)
-
R\!\left(A(x;W),x\right)
\right].
\]

A chess-specific rate-distortion objective is then

\[
\min_{\hat W}
R_{\rm bits}(\hat W)
+\beta D_{\rm decision}
+\gamma T_{\rm eval}
+\eta M_{\rm traffic}.
\]

The use of rate-distortion theory is **[T]**; using root regret, latency and memory traffic as the distortion/cost terms is a **[H]**. citeturn983773search6

For an incremental relational model, let active sparse features be \(x\in\{0,1\}^n\), \(U\in\mathbb R^{n\times r}\), and \(z=U^\top x\). For a move changing \(k\) features,

\[
z' = z + U^\top \Delta x.
\]

If \(\Delta x\) has \(k\) nonzeros, updating \(z\) requires \(kr\) coefficient additions/multiplications, and evaluating a diagonal quadratic readout \(\sum_j \lambda_jz_j^2\) costs \(O(r)\). This complexity is **[D]**. Whether it is faster than Stockfish’s present sparse NNUE is **[H]**, because constants, cache behavior and feature refreshes dominate in practice.

For complex “phase” features,

\[
h(x)=\left|\sum_i a_i e^{i\theta_i}x_i\right|^2.
\]

Write \(u_i=a_i\cos\theta_i\) and \(v_i=a_i\sin\theta_i\). Then

\[
h(x)
=
(u^\top x)^2+(v^\top x)^2
=
x^\top(uu^\top+vv^\top)x.
\]

Thus one complex channel is exactly a real positive-semidefinite quadratic form of rank at most two **[D]**. It cannot represent a general indefinite interaction matrix without signed combinations,

\[
Q=\sum_j s_j(u_ju_j^\top+v_jv_j^\top),
\qquad s_j\in\{-1,+1\}.
\]

There is therefore no intrinsic “quantum” computational advantage in this formulation; any advantage must come from a useful low-rank parameterization or inductive bias.

The chess symmetry group also requires care. Horizontal reflection can preserve many board relations if king/piece buckets and castling state are transformed consistently; color/vertical transformations are conditional because pawn direction, side to move and castling semantics change. En passant, rule-50 counters, repetition state and castling rights are state variables, not merely board occupancy. Symmetry sharing must therefore be proven feature-family by feature-family, not assumed globally.

## Neural representation, compression and search intelligence

**5. NNUE architecture recommendations**

The first recommendation is a **training-only decision-aware NNUE**. Keep the deployed Stockfish-compatible evaluator unchanged initially, but during training attach auxiliary heads to the shared representation for sibling ranking, error severity, uncertainty proxy and verification need. Use a joint loss such as

\[
\mathcal L
=
\mathcal L_{\rm value}
+\lambda_r\mathcal L_{\rm rank}
+\lambda_g\mathcal L_{\rm regret}
+\lambda_u\mathcal L_{\rm uncertainty}
+\lambda_v\mathcal L_{\rm verify}.
\]

For sibling moves \(i,j\), a practical ranking term is

\[
\mathcal L_{\rm rank}
=
\log\!\left[
1+
\exp\left(
-y_{ij}\frac{s_i-s_j}{\tau}
\right)
\right],
\]

with \(y_{ij}\in\{-1,+1\}\) derived only from accepted deeper references. This is an **[H]** architecture grounded in published multi-task/distillation concepts, but it must be tested for negative transfer. citeturn983773academia8

A second recommendation is **teacher diversity**. Deep Stockfish provides a high-quality alpha-beta teacher but shares biases with the student. Lc0’s policy/WDL predictions provide architecturally different supervision, and Syzygy provides exact labels in covered endings. Distillation should therefore use teacher acceptance rules rather than blindly average outputs. Lc0’s documented policy/value/moves-left architecture makes it a natural source of complementary labels. citeturn479537search2turn479537search4

A third recommendation is **quantization-aware rather than post-hoc compression**. Stockfish already depends on quantized integer inference, and general quantization-aware training literature shows how training can incorporate the eventual integer representation. Any LOBE network change should establish exact accumulator ranges and multiplication/accumulation widths before long training. citeturn392070search2turn983773academia9

Rejection criteria should be harsh: reject a decision-aware net if it fails to improve held-out root regret at equal inference architecture; reject if quantized performance loses the training-time gain; reject if equal-wall-clock games erase fixed-node improvements; and reject auxiliary heads whose gradients materially damage the primary value task.

**6. Neural compression analysis**

Compression should be separated into four classes.

**Archival compression** reduces model-file bytes but may add decompression or random-access cost. Huffman/entropy coding belongs primarily here. Deep Compression reported large storage reductions, but such figures cannot be imported into NNUE because NNUE repeatedly performs random indexed reads into first-layer feature weights. citeturn968281search0

**Inference compression** reduces actual memory traffic. Weight sharing, low-bit quantization, structured sparsity and packing are valuable only if the execution unit can consume them directly. An 8-bit dense vector aligned for VNNI or Arm dot-product instructions may outperform a nominally smaller irregular sparse representation because the latter incurs index, branch and cache costs. Intel and Arm explicitly provide low-precision dot-product paths suitable for this style of inference. citeturn585938search1turn585938search2

**Structural compression** replaces a matrix by factored/tensor operators. Tensor-train and low-rank methods can dramatically reduce parameter counts in dense models, but NNUE’s first-layer cost is unusual because sparse feature updates already avoid dense matrix multiplication. Therefore compression ratios measured on dense image networks are not evidence of speedup here. citeturn968281academia6

**Knowledge compression** trains a compact model from richer teachers. This is especially attractive for LOBE because additional supervision is free at inference. citeturn983773academia8

The appropriate LOBE metric is a Pareto surface over at least:

\[
(\text{root regret},\;
\text{bytes},\;
\text{cycles/eval},\;
\text{bytes read/eval},\;
\text{refresh cost},\;
\text{match strength}).
\]

A compressed network should be compared with a conventionally trained *smaller* network at the same bytes and latency, not only with the uncompressed parent.

**7. Harmonic and relational mathematics**

Graph-based chess models should treat pieces, squares or tactical relations as nodes, with attack, defend, pin, occupancy, pawn-support and king-zone relations as typed edges. A graph Laplacian

\[
L=D-A
\]

supports spectral decomposition \(L=U\Lambda U^\top\), but a position-dependent attack graph changes after almost every move. Recomputing eigenvectors online would be prohibitive. The plausible chess use is therefore one of three bounded variants: precomputed spectra on fixed board geometry; polynomial filters in a fixed operator; or low-rank learned relation channels that are updated incrementally. Graph-spectral research explicitly motivates polynomial/localized approximations because direct spectral transforms can be costly. citeturn286815academia6turn286815academia7

Walsh–Hadamard transforms are worth testing only when their structured \(O(n\log n)\) mixing replaces a denser operation that costs more. They are not naturally superior to sparse NNUE accumulation, whose update cost scales with changed active features rather than full feature dimension.

The proposed ISA model can be interpreted as a sparse factorization machine with an incrementally cached latent sum. Factorization machines are specifically designed to model interactions in high-dimensional sparse data and admit linear-time evaluation in the feature count, making them a strong classical baseline. citeturn286815search5

A useful ISA experiment should therefore test four matched models:

\[
\begin{array}{ll}
M_0:&\text{current NNUE baseline}\\
M_1:&\text{extra ordinary hidden capacity}\\
M_2:&\text{factorization-machine interaction channel}\\
M_3:&\text{incremental spectral/ISA channel}
\end{array}
\]

at matched deployed bytes and matched measured latency. If \(M_3\) cannot beat \(M_1\) or \(M_2\), the spectral language is not buying useful structure.

**8. Search intelligence and metareasoning**

LOBE’s strongest differentiated research path is a **failure predictor**, not a second chess engine hidden inside the first.

Define a feature vector at a candidate/root search state,

\[
\phi =
[
d,\;
m,\;
\Delta v,\;
\Delta^2v,\;
r_{\rm rank},\;
h_{\rm PV},\;
n_{\rm aspiration},\;
n_{\rm cutoff},\;
{\rm boundtype},\;
{\rm TTdepth},\;
{\rm history},\;
{\rm SEE},\ldots
].
\]

Train a small classifier

\[
p_{\rm fail}=\sigma(w^\top\phi)
\]

against a deep-reference label saying whether the current selectivity regime misses a materially better decision. This can be quantized into an integer dot product or tiny lookup table. The controller then acts only when

\[
p_{\rm fail}\,\widehat{\Delta R}
>
\lambda \widehat C.
\]

This is the practical low-overhead version of rational metareasoning **[H]**. Rational strategy selection based on estimated value of computation has published precedent, but chess-specific effectiveness remains to be shown. citeturn155161search4

Search entropy can be included as a feature, but should not be treated as probability unless calibrated. For candidate values \(v_i\), a softmax-derived

\[
p_i=\frac{\exp(v_i/\tau)}{\sum_j\exp(v_j/\tau)}
\]

is only a normalized scoring transform. Bounds, mates and incomplete searches violate the interpretation of \(p_i\) as an objective move probability. Entropy is therefore a trajectory descriptor, not a probability theorem.

E018 is especially informative as a design lesson from the supplied prior audit: a targeted root-LMR relief reportedly recovered CF001’s Re2 in the motivating case, yet on a fresh 24-root/48-pair holdout it produced zero changed final choices. That pattern argues for **failure-atlas learning** rather than additional hand-coded trigger complexity. The experiment showed the mechanism can act; the holdout did not establish broad utility.

Persistent search memory should similarly be treated as a value-of-information problem. Stockfish already maintains transposition information and accumulator caches; its current `AccumulatorCaches` uses entries by king square, commonly described as Finny tables. A LOBE persistent-memory proposal must therefore add information not already captured by TT/history/correction/accumulator infrastructure. citeturn540122search3

Cross-move memory must include validity keys for side to move, castling rights, en-passant status, rule-50 state where relevant, network version, search-bound semantics and any history-sensitive repetition information. A board hash alone is insufficient for every derived quantity.

Adaptive evaluation cascades should be tested conservatively. Stockfish previously used a secondary network, and Stockfish 19’s release notes state that the secondary net introduced in 16.1 was retired, which is useful negative prior evidence against assuming “small net first” is automatically advantageous. citeturn373070search2

The right cascade question is therefore:

\[
j^*(x)=
\arg\min_j
\left[
\mathbb E(R_j\mid x)+\lambda C_j(x)
\right].
\]

Level-0 search features can be nearly free; level-1 can be current NNUE; higher levels should be activated only where measured regret reduction exceeds overhead. Early-exit and adaptive-computation research demonstrates the general feasibility of cost-aware dynamic computation, but chess requires separate validation. citeturn155161academia8turn155161search9

Opponent-aware play belongs **at the root**. Objective evaluation and safe search bounds should remain opponent independent. A tournament utility can instead re-rank near-equal root options using outcome distributions:

\[
U(m\mid o)
=
P_W(m)u_W(o)+P_D(m)u_D(o)+P_L(m)u_L(o),
\]

where \(o\) describes tournament/opponent context. This prevents opponent modeling from corrupting alpha-beta’s internal value semantics.

## Hardware, endgames and integrated architecture

**9. Hardware optimization**

The performance program should be measurement-first. For each target—x86 AVX2, x86 VNNI/AVX-512, ARM64 dot-product/NEON, Apple Silicon and WASM—record cycles/node, instructions/node, branch misses/node, L1/L2/LLC misses, bytes read per NNUE evaluation, accumulator-update frequency, refresh frequency, TT misses and wall-clock NPS.

Current x86 hardware can fuse low-precision dot-product operations with VNNI, while Arm’s dot-product extension operates on 8-bit lanes and accumulates into wider elements. Apple’s optimization documentation explicitly discusses Advanced SIMD, cache topology, instruction latency/bandwidth and performance counters. WebAssembly 3.0 includes relaxed SIMD intended to map more efficiently onto heterogeneous hardware. citeturn585938search1turn585938search2turn585938search3turn585938search6

LOBE should distinguish **bit-exact** optimizations from approximate ones. Layout changes, prefetching, vector packing, redundant-operation elimination and algebraically exact bitboard transformations belong in the first category. Lower-bit weights, altered activation scales or approximate ISA channels belong in the second and require chess-strength validation.

The November 2026 Stockfish history itself contains relevant optimization warnings: changes include WASM SIMD slider attacks and shrinking/reusing sliding-attack tables, demonstrating that the upstream baseline is still actively optimized at this level. citeturn540122search0

For mobile, thermal behavior matters. A 30-second microbenchmark can overstate sustained strength if the device throttles over a game. Record cold-start and sustained 1-, 5- and 15-minute throughput, energy where accessible, and worker/thread behavior.

**10. Endgame learning**

Syzygy provides exact WDL-family and DTZ information for positions in its covered cardinalities; current Stockfish source supports up to seven pieces and distinguishes unconditional win/loss from cursed-win/blessed-loss cases under the fifty-move rule. citeturn663063search0turn663063search1turn663063search2

The key rule is absolute:

\[
\text{valid exact TB result}
\;\succ\;
\text{learned approximation}.
\]

A neural endgame model should never override exact tablebase output.

Tablebase distillation remains valuable in three other roles: training value calibration near exact boundaries; training policy/ranking among preserving moves; and testing generalization from covered \(n\)-piece positions to strategically related \(n+1\)-piece positions. Syzygy’s DTZ metric is distance to a zeroing move, not distance to mate, so target semantics must remain separate. citeturn663063search2turn663063search6

The most interesting compression experiment is not memorizing every exact state. It is asking whether a compact net extracts transferable structures—fortress-like geometry, zugzwang signatures, pawn races, conversion constraints—without degrading rare exact distinctions. The dramatic growth of endgame-table storage with cardinality illustrates why representation compression is interesting, but approximate neural knowledge cannot replace exact proofs where the table is available. citeturn663063search7

**11. Integrated LOBE-NX architecture**

Three architectures are justified.

**Architecture A — Conservative LOBE-NX/A**

```mermaid
flowchart LR
    P[Position] --> F[Sparse board/threat/pair features]
    F --> A[Existing incremental NNUE accumulator]
    A --> V[Value evaluation]
    S[Search-state telemetry] --> C[Tiny integer risk classifier]
    C --> G{Override justified?}
    V --> AB[Existing alpha-beta]
    G --> AB
    TB[Syzygy] --> X{Exact probe valid?}
    X -->|yes| AB
```

Textually, A leaves positional inference almost untouched. Training-only auxiliary heads improve the existing representation; at runtime a separate tiny controller consumes search-state telemetry and may reduce an LMR reduction, request verification or inhibit one pruning decision. Exact tablebase information retains precedence.

Illustrative assumptions, **not measurements**: existing \(L_1=1024\) i16 accumulator per perspective implies roughly \(2\times1024\times2=4096\) bytes of principal accumulator values before ancillary fields; this follows current source dimensions. A 24-feature int8 telemetry vector and 24 int8 classifier weights would add only tens of bytes plus integer accumulation, but real alignment/state overhead must be benchmarked. citeturn392070search1turn540122search3

Per feature update: baseline NNUE cost.  
Per evaluation: baseline cost.  
Per candidate: optional ~24 small integer products/additions.  
Per node: zero controller cost unless eligibility predicate fires.

This is the recommended first architecture.

**Architecture B — Shared multi-objective LOBE-NX/B**

```mermaid
flowchart LR
    P[Position] --> F[Sparse features]
    F --> A[Shared incremental accumulator 1024]
    A --> T[Compact shared trunk]
    T --> V[Value]
    T --> PH[Policy embedding]
    T --> R[Board-risk embedding]
    SS[Search state] --> RC[Search-risk combiner]
    R --> RC
    PH --> MR[Candidate ranker]
    RC --> AB[Adaptive alpha-beta]
    MR --> AB
    TB[Exact Syzygy] --> AB
```

Here board-only features are shared, but search-dependent features enter **after** the board accumulator. Policy should be candidate factorized rather than a 4,672/1,858-style dense move head: for candidate \(m\),

\[
s(m)=q(P)^\top e(m),
\]

where \(q(P)\in\mathbb Z^d\) is a small position embedding and \(e(m)\) is a move-feature embedding. With \(d=16\) as an illustrative assumption, candidate scoring is \(16\) MACs plus feature lookup rather than computing logits for every theoretical move.

The risk head should similarly split into

\[
r(P,S)=
w^\top
[
h_{\rm board}(P);
\phi_{\rm search}(S)
],
\]

because TT depth, bound type, current depth and remaining time cannot be stored safely in a purely positional accumulator.

Gradient interference is a major failure mode. Use separate loss-scale sweeps, gradient cosine diagnostics and training-only-head baselines. Reject B if shared training weakens the value-only holdout or if runtime heads fail to move the latency/strength Pareto frontier.

**Architecture C — Experimental LOBE-NX/C**

```mermaid
flowchart LR
    P[Position] --> F[Sparse NNUE features]
    F --> A[NNUE accumulator]
    F --> D[Delta feature updates]
    D --> ISA[Incremental spectral accumulator z]
    A --> SH[Shared compact trunk]
    ISA --> SH
    SH --> V[Value]
    SH --> Q[Candidate embedding]
    ST[Search trajectory] --> EVC[EVC controller]
    Q --> EVC
    EVC --> SEL[Budget allocator]
    SEL --> AB[Adaptive alpha-beta]
    TB[Syzygy exact] --> AB
```

Let spectral rank be \(r=16\) or \(32\) initially. If \(k\) sparse features change, ISA update cost is \(kr\), while readout costs \(r\) squares/multiplies if diagonal. Weights for an \(n\times r\) projection can dominate memory unless projection rows are shared, hashed, structured or reused from an existing feature transformer. Therefore a naive standalone ISA matrix should be treated as a likely failure mode rather than the default design.

A stronger C variant projects **existing accumulator coordinates** rather than raw chess features, reducing extra random first-layer traffic. But then the incremental update is only cheaper if the projection can itself be fused with existing accumulator updates. This is precisely what a microbenchmark must establish.

Across all three architectures, safe alpha-beta bounds must remain separate from learned “probabilities.” A policy score may order moves; a risk score may decide verification; neither may be treated as a proof that a move can be pruned unless correctness is already provided by the conventional search condition.

**12. Prioritized experimental specifications**

The ranked experiments are:

| Rank | Experiment | Reason to run | Advance criterion | Reject criterion |
|---|---|---|---|---|
| 1 | Decision-aware NNUE, training-only heads | Zero deployed architecture overhead | Better locked root-regret/ranking at unchanged quantized latency | No holdout gain or value degradation |
| 2 | E017/E018 telemetry → tiny failure classifier | Directly attacks selective-search misses | Better regret at ≤preset node overhead | Trigger cost exceeds recovered regret |
| 3 | Current-master replay of E020/E048/E049 | Existing signal needs modern baseline | Gain survives equal-time + current master | Node-only effect disappears |
| 4 | N003/N004 consequence-weighted training | Existing LOBE pipeline fit | Holdout root decisions improve | Training improvement fails deep reference |
| 5 | Controller residual on LMR only | Narrow, interpretable learned control | Fewer high-regret failures at fixed time | Search explosion / no time gain |
| 6 | ISA rank 8/16/32 microprototype | Tests relational hypothesis cheaply | Pareto improvement over matched FM | Slower or equal decision quality |
| 7 | NNUE packing/quantization microbench | Direct mobile benefit | Bit-exact or noninferior strength with lower cycles | NPS gain without wall-strength gain |
| 8 | Syzygy-distilled ranking auxiliary loss | Exact supervision | Better held-out endgame ranking/generalization | Leakage or no uncovered-position benefit |
| 9 | Adaptive evaluation cascade | Potential compute savings | Wall-clock gain at noninferior regret | Selector overhead cancels savings |
| 10 | Persistent-search utility cache | Potential cross-iteration reuse | Warm-cache improvement survives correctness tests | Staleness or negligible hit utility |

Each starts with the existing short-batch discipline: one tightly scoped smoke batch of roughly five minutes, no parallel competing jobs, and at most the available four offline workers only after authorization. No unchanged-engine repeat matches should be run merely to accumulate games.

## Implementation and computational analysis

**13. Python and C++ implementation examples**

A training-only ranking/regret objective can be written conceptually as:

```python
def decision_aware_loss(value, target_value,
                        sibling_scores, sibling_targets,
                        regret_pred, regret_target,
                        lam_rank=0.10, lam_regret=0.05):
    value_loss = huber(value, target_value)

    diff_pred = sibling_scores[:, :, None] - sibling_scores[:, None, :]
    diff_true = sibling_targets[:, :, None] - sibling_targets[:, None, :]
    y = diff_true.sign()

    rank_loss = softplus(-y * diff_pred).mean()
    regret_loss = huber(regret_pred, regret_target)

    return value_loss + lam_rank * rank_loss + lam_regret * regret_loss
```

This is illustrative pseudocode; the critical implementation detail is masking pairs whose teacher ordering is unresolved or only bounded.

A tiny runtime failure classifier can remain integer-only:

```cpp
struct SearchRiskFeatures {
    std::array<int8_t, 24> x;
};

int32_t risk_logit(const SearchRiskFeatures& f,
                   const std::array<int8_t, 24>& w,
                   int32_t bias) {
    int32_t s = bias;
    for (size_t i = 0; i < f.x.size(); ++i)
        s += int32_t(f.x[i]) * int32_t(w[i]);
    return s;
}
```

The classifier should drive a bounded action, for example at most one ply of restored depth or a capped verification node allowance.

An ISA accumulator update could look like:

```cpp
template<int R>
struct SpectralAcc {
    std::array<int32_t, R> z{};
};

template<int R>
inline void apply_delta(
    SpectralAcc<R>& acc,
    const int16_t* projection_row,
    int sign)
{
    for (int j = 0; j < R; ++j)
        acc.z[j] += sign * int32_t(projection_row[j]);
}
```

Before production use, derive the worst-case bound

\[
|z_j|
\le
N_{\max}\max_i |U_{ij}|
\]

and choose integer widths so no legal feature combination can overflow. Stockfish’s own NNUE documentation explicitly warns that quantized accumulators need a safe global bound. citeturn392070search2

**14. Computational cost analysis**

For conventional NNUE first-layer updates, if \(k\) feature columns change and accumulator width is \(H\), arithmetic work is approximately \(kH\) additions/subtractions per affected perspective, with vectorized contiguous column access. Current Stockfish uses \(H=1024\). citeturn392070search1turn392070search2

For ISA over raw features with rank \(r\), updates cost approximately \(kr\), apparently smaller when \(r\ll H\). But this comparison is incomplete because ISA is **additional** unless it replaces equivalent NNUE capacity. If it adds a separate projection table, extra memory reads can dominate.

For a dense quadratic \(x^\top Qx\), cost is \(O(n^2)\); with \(s\) active sparse features, direct pair evaluation is \(O(s^2)\); rank-\(r\) factorization is \(O(sr)\) from scratch and \(O(kr+r)\) with a maintained latent accumulator. These are exact asymptotic consequences, not performance measurements.

For the complex rank-two form, each channel needs two real latent projections. Therefore a fair latency/parameter comparison must compare one complex channel with **two real channels**, not one.

For a candidate-specific policy embedding of dimension \(d\), per-position board embedding cost can be amortized across candidates; each candidate then costs roughly \(d\) MACs plus move-feature construction. This is preferable to a large dense move head when only a subset of legal moves needs ranking, but it requires empirical calibration against current move ordering.

Memory bandwidth should be measured directly. A model with fewer arithmetic operations may be slower if its projection rows scatter across cache lines. Conversely, a somewhat larger model that stays in a favorable cache level may win.

**15. Statistical validation protocols**

For logistic Elo,

\[
p(E)=\frac{1}{1+10^{-E/400}},
\]

where \(p\) is expected score and \(E\) is logistic Elo difference. Near \(E=0\),

\[
p(E)-\tfrac12
\approx
\frac{\ln 10}{1600}E
\approx 0.0014391E.
\]

Thus one Elo corresponds to only about 0.144 percentage points of expected score around equality.

Paired reversed-color games should be analyzed as **pairs**, because the two games using the same opening are dependent. Fishtest therefore records a five-category pentanomial distribution for pair scores \(0,\frac12,1,\frac32,2\), and its tooling exposes pentanomial Elo/SPRT analysis. citeturn622150search2turn622150search6

An illustrative power calculation can be derived using the example LTC-like pentanomial probabilities published with the pentanomial methodology:

\[
[0.0159,\;0.2189,\;0.5303,\;0.2189,\;0.0159].
\]

Those probabilities imply pair-score variance of approximately \(0.14125\). They are **illustrative**, not a universal LOBE variance; actual LOBE pair variance must be estimated from its own opening set/time control. citeturn622150search7

For two-sided \(\alpha=.05\) and 80% power, a simple normal approximation gives

\[
N_{\rm pairs}
\approx
\frac{(z_{.975}+z_{.80})^2\sigma^2}
{\Delta_{\rm pair}^2},
\]

where

\[
\Delta_{\rm pair}
=
2[p(E)-0.5].
\]

Using the illustrative variance above yields:

| True logistic gain | Expected score | Approx. pairs | Approx. games |
|---:|---:|---:|---:|
| 1 Elo | 0.501439 | 133,800 | 267,600 |
| 2 Elo | 0.502878 | 33,500 | 66,900 |
| 5 Elo | 0.507195 | 5,350 | 10,700 |
| 10 Elo | 0.514387 | 1,340 | 2,680 |

These are **not prescribed game counts**. They demonstrate why 20- or 40-game engine matches cannot establish small Elo differences and why actual paired variance and draw rate matter.

Sequential tests can terminate earlier when evidence is strong. Fishtest uses SPRT-style methods and pentanomial statistics precisely for this reason. A test must predefine \(H_0\), \(H_1\), type-I error \(\alpha\), type-II error \(\beta\), batch structure and stopping rule. Optional inspection outside the rule invalidates the nominal error guarantee. citeturn622150search0turn622150search4

For LOBE, validation should be four-stage:

**Smoke:** approximately five minutes, intended only to detect crashes, gross regressions and whether the mechanism fires.

**Screening:** short fixed-node and fixed-time paired suites. Results can select candidates but cannot be reported as definitive Elo; selection induces winner’s curse.

**Locked holdout:** openings/positions unseen during tuning. Once opened, it becomes spent for that model family.

**Definitive test:** preregistered paired match with appropriate SPRT or fixed-sample power, followed by an independent replication for consequential claims.

Multiple-hypothesis selection must be explicit. Screening 50 variants and reporting the best one at nominal 95% confidence is not a 5% familywise false-positive process. Either correct, use hierarchical testing, or treat screening as exploratory and require fresh replication.

Speed changes should support a **non-inferiority** question: is the faster engine no more than \(\delta\) Elo weaker while delivering at least \(x\%\) wall-clock improvement? Likewise, architecture changes may use practical-equivalence intervals rather than merely “not significant.”

Every LOBE experiment should record commit hash, NNUE hash, compiler/version/flags, CPU model, governor/power state, threads, hash size, tablebase configuration, opening hash, time control, node cap, warm/cold state and random seeds.

## Risks, roadmap and complete deliverables

**16. Risks, counterarguments and failed approaches**

The largest research risk is **upstream duplication**. Stockfish currently contains threat inputs, pawn-pair features, multiple stack conditioning, squared activations, correction/history mechanisms, highly adaptive LMR, Finny-style accumulator refresh caches and active architecture-specific optimization. Any LOBE proposal described at a high level can therefore sound novel while duplicating current implementation. citeturn392070search1turn392070search4turn540122search3

The second risk is **negative transfer**. A policy head trained to imitate strong moves can harm a value representation. A tactical-risk head can overfit hard positions and distort quiet evaluation. Separate training-only heads, gradient-conflict diagnostics and frozen-trunk ablations are necessary.

The third is **selection bias**. E018’s motivating CF001 recovery and E020’s previously reported small-match result are useful hypotheses but not strong evidence until reproduced on independent distributions under current equal-time baselines. Small-match Elo should not be propagated as a strength claim.

The fourth is **search explosion**. A controller that learns “interesting means search deeper” can trivially increase accuracy at fixed nodes by spending nodes unevenly while losing wall-clock efficiency or destabilizing pruning. Every learned override requires a hard budget.

The fifth is **compression illusion**. Smaller files do not imply faster inference. Entropy coding may actively harm random access; unstructured sparsity can increase indexing overhead; low-rank factorization can convert sparse updates into dense work.

The sixth is **harmonic overinterpretation**. Complex phases collapse to ordinary real rank-two PSD quadratics in the proposed magnitude formulation. If an equal-parameter real factorized baseline performs equally well, the phase language contributes no technical advantage.

The seventh is **tablebase leakage**. Exact covered endings can make evaluation metrics look excellent while teaching little about larger endings. Split by material family and transformation ancestry, not only random position.

The eighth is **stale persistent memory**. Search results are conditional on bounds, depth, state and engine version. Incorrect cache reuse can silently produce stronger-looking speed results with incorrect semantics.

The ninth is **hardware overfitting**. AVX-512, VNNI, Apple Silicon, ARM dot-product and WASM SIMD have different best layouts. A desktop speed optimization may regress the main mobile objective. citeturn585938search0turn585938search2turn585938search6

The tenth is **licensing/tournament mismatch**. Stockfish is GPLv3; the Stockfish project states that distributed modified binaries require corresponding source under GPL terms. Private modification without distribution is treated differently under the GPL FAQ. Stockfish also acknowledges Lc0-origin training data made available under ODbL, whose terms include attribution/share-alike conditions for covered database uses. The Lichess `stockfish-web` package currently identifies itself as AGPL-3.0-or-later in its package metadata, so the exact wrapper/version used by the mobile app requires separate review. This is engineering guidance, not legal advice. citeturn479537search11turn166819search0turn166819search2turn166819search5

Tournament participation must be checked against the current organizer rather than inferred from a generic “derivative engines are allowed” assumption. TCEC publishes uniqueness and neural-network eligibility rules, resource settings and engine-update rules that can vary by event/season. citeturn649617search0turn649617search1

**17. Short-, medium- and long-term research roadmap**

**Short term:** preserve pinned SF19 for historical continuity, add a dated current-master baseline, finish equal-time validation of the Magnitude family, instrument F003/F005/F006-style failure telemetry, complete N003/N004-style decision-aware offline ranking, and train the first **training-only auxiliary-head network**. No deployed architecture change is needed.

The first learned search experiment should be one residual intervention only: predict whether a conventional LMR reduction should be partially restored. Train on logged counterfactual/deep-reference outcomes; cap action at one extra ply or a strict node allowance; compare against the same total-node and wall-time budgets.

In parallel, create ISA/FM microbenchmarks without engine integration. Measure rank 8/16/32, cold/hot cache, feature delta sizes, quantization error and accumulator overflow. Kill the concept immediately if it cannot beat a matched ordinary factorization-machine or extra-NNUE-capacity baseline.

**Medium term:** if decision-aware training survives holdout, introduce LOBE-NX/A with a tiny search-risk classifier. Then test candidate embeddings for move ordering, Syzygy auxiliary supervision and adaptive evaluation only as separate feature-flagged components.

For mobile, establish architecture-specific native ARM and WASM profiles. Stockfish’s current source already has WASM-specific optimization work, so LOBE’s browser/mobile target should track upstream rather than compare only to the SF19 pinned code. citeturn540122search0

**Long term:** only if A produces reproducible gains should LOBE-NX/B combine shared board embeddings with candidate policy/risk. LOBE-NX/C—spectral relational accumulation plus learned expected-value-of-computation allocation—should remain experimental until the simpler baselines have failed or been surpassed.

The long-term scientific objective is not “a neural controller for everything.” It is a **unified budget model with separate correctness domains**:

\[
\boxed{
\text{board value}
\;\oplus\;
\text{search risk}
\;\oplus\;
\text{computation utility}
}
\]

with shared computation only where the conditioning variables genuinely overlap.

**18. Complete bibliography**

[1] Stockfish Developers, *Stockfish 19 release*, 2026, commit `edb0d9d`. [GitHub release](https://github.com/official-stockfish/Stockfish/releases/tag/sf_19). Current release status independently verified. citeturn373070search1

[2] Stockfish Developers, *NNUE Architecture History*, 2026. [Official documentation](https://official-stockfish.github.io/docs/nnue-pytorch-wiki/docs/nnue_architecture_history.html). citeturn392070search3

[3] Stockfish Developers, *NNUE Architecture Source*, current master, 2026. [Source](https://github.com/official-stockfish/Stockfish/blob/master/src/nnue/nnue_architecture.h). citeturn392070search1

[4] Stockfish Developers, *NNUE Technical Documentation*. [Official documentation](https://official-stockfish.github.io/docs/nnue-pytorch-wiki/docs/nnue.html). citeturn392070search2

[5] Stockfish Developers, *Search Source*, current master, 2026. [Source](https://github.com/official-stockfish/Stockfish/blob/master/src/search.cpp). citeturn392070search4

[6] Stockfish Developers, *NNUE Accumulator Source*, current master. [Source](https://github.com/official-stockfish/Stockfish/blob/master/src/nnue/nnue_accumulator.h). citeturn540122search3

[7] Silver, D. et al., *Mastering Chess and Shogi by Self-Play with a General Reinforcement Learning Algorithm*, 2017, arXiv:1712.01815; later Science version. [arXiv](https://arxiv.org/abs/1712.01815). citeturn155161academia7turn155161search1

[8] Leela Chess Zero, *Lc0 Architecture and Search Documentation*, current documentation. [Architecture](https://lczero.org/dev/lc0/architecture/) and [AlphaZero primer](https://lczero.org/dev/lc0/search/alphazero/). citeturn479537search1turn479537search4

[9] Rendle, S., *Factorization Machines*, IEEE ICDM, 2010. DOI: 10.1109/ICDM.2010.127. citeturn286815search2turn286815search5

[10] Bruna, J., Zaremba, W., Szlam, A., LeCun, Y., *Spectral Networks and Locally Connected Networks on Graphs*, 2013/2014, arXiv:1312.6203. [arXiv](https://arxiv.org/abs/1312.6203). citeturn286815academia6

[11] Defferrard, M., Bresson, X., Vandergheynst, P., *Convolutional Neural Networks on Graphs with Fast Localized Spectral Filtering*, 2016, arXiv:1606.09375. [arXiv](https://arxiv.org/abs/1606.09375). citeturn286815academia7

[12] Cohen, T. S., Welling, M., *Group Equivariant Convolutional Networks*, 2016, arXiv:1602.07576. [arXiv](https://arxiv.org/abs/1602.07576). citeturn286815academia8

[13] Shannon, C. E., *Coding Theorems for a Discrete Source With a Fidelity Criterion*, 1959. citeturn983773search6

[14] Tishby, N., Pereira, F. C., Bialek, W., *The Information Bottleneck Method*, Allerton 1999 / arXiv:physics/0004057. [arXiv](https://arxiv.org/abs/physics/0004057). citeturn983773search3

[15] Han, S., Mao, H., Dally, W. J., *Deep Compression: Compressing Deep Neural Networks with Pruning, Trained Quantization and Huffman Coding*, ICLR 2016, arXiv:1510.00149. [arXiv](https://arxiv.org/abs/1510.00149). citeturn968281search0

[16] Novikov, A., Podoprikhin, D., Osokin, A., Vetrov, D., *Tensorizing Neural Networks*, NeurIPS 2015, arXiv:1509.06569. [arXiv](https://arxiv.org/abs/1509.06569). citeturn968281academia6

[17] Hinton, G., Vinyals, O., Dean, J., *Distilling the Knowledge in a Neural Network*, 2015, arXiv:1503.02531. [arXiv](https://arxiv.org/abs/1503.02531). citeturn983773academia8

[18] Jacob, B. et al., *Quantization and Training of Neural Networks for Efficient Integer-Arithmetic-Only Inference*, 2017/2018, arXiv:1712.05877. [arXiv](https://arxiv.org/abs/1712.05877). citeturn983773academia9

[19] Graves, A., *Adaptive Computation Time for Recurrent Neural Networks*, 2016, arXiv:1603.08983. [arXiv](https://arxiv.org/abs/1603.08983). citeturn155161academia8

[20] Lieder, F., Plunkett, D., Hamrick, J. B., Russell, S. J., Hay, N. J., Griffiths, T. L., *Algorithm Selection by Rational Metareasoning as a Model of Human Strategy Selection*, NeurIPS 2014. [NeurIPS](https://proceedings.neurips.cc/paper/2014/hash/87b5e7e570f757a0b99f0a370ce2438c-Abstract.html). citeturn155161search4

[21] Ben-Sasson, E., Kalai, E., Kalai, A., *An Approach to Bounded Rationality*, NeurIPS 2006. citeturn155161search6

[22] Fishtest Developers, *Fishtest: Stockfish distributed testing framework*, current source/documentation. [GitHub](https://github.com/official-stockfish/fishtest). citeturn622150search0turn622150search1

[23] van den Bergh, M., *Pentanomial SPRT methodology and implementation*. [GitHub](https://github.com/vdbergh/pentanomial). citeturn622150search7

[24] Stockfish Developers, *Syzygy tablebase probing source*. [Source](https://github.com/official-stockfish/Stockfish/blob/master/src/syzygy/tbprobe.cpp). citeturn663063search0

[25] python-chess, *Syzygy Endgame Tablebase Documentation*. [Documentation](https://python-chess.readthedocs.io/en/latest/syzygy.html). citeturn663063search2

[26] Intel, *Intel AVX-512 / VNNI documentation*. [Intel Developer](https://www.intel.com/content/www/us/en/developer/articles/technical/intel-avx-512-instructions.html). citeturn585938search0turn585938search1

[27] Arm, *Advanced SIMD / Neon intrinsics and dot-product extension*. [Arm Developer](https://developer.arm.com/documentation/101028/0009/Advanced-SIMD--Neon--intrinsics). citeturn585938search2

[28] WebAssembly Community Group, *Wasm 3.0 Completed*, 2025. [WebAssembly](https://webassembly.org/news/2025-09-17-wasm-3.0/). citeturn585938search6

[29] Free Software Foundation, *GNU GPL FAQ*. [GNU](https://www.gnu.org/licenses/gpl-faq.html). citeturn166819search0

[30] Open Data Commons, *Open Database License v1.0*. [ODbL](https://opendatacommons.org/licenses/odbl/1-0/). citeturn166819search3

[31] Top Chess Engine Championship, *Current TCEC rules and archive*. [TCEC](https://tcec-chess.com/archive/). citeturn142234search0turn649617search0

The **three strongest falsifiable hypotheses** are: **H1**, decision-aware auxiliary training can improve root decisions without adding deployed NNUE inference cost; **H2**, a low-overhead search-failure classifier can selectively recover harmful reductions/prunes at lower cost than globally searching deeper; **H3**, incrementally maintained low-rank relational features can add useful evaluation information at a better bytes/cycles/regret Pareto point than simply enlarging ordinary NNUE capacity.

The **single best next experiment** is H1: take the existing N002–N004-style training pipeline, freeze the deployed architecture, add sibling-ranking and consequence/regret auxiliary losses using accepted deep references, quantize exactly as the baseline, and evaluate on a locked root-decision holdout before playing any engine matches. It is the cleanest experiment because runtime architecture and search remain unchanged: if root decision quality improves, the effect can be attributed primarily to training; if it does not, the idea can be rejected cheaply.

The ten-experiment ranking above therefore starts with a principle that should govern the entire LOBE Research II program:

\[
\boxed{
\text{Do not ask whether a mechanism is clever.}
\quad
\text{Ask whether it reduces consequential chess error per unit resource.}
}
\]

That principle is consistent with information theory, rational metareasoning, NNUE engineering and the empirical discipline required to compete with a current Stockfish.