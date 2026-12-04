# LOBE Research Program for a Stronger, Faster Chess Engine

## Research baseline and strategic conclusion

I could not directly inspect the private `walterniemi/LOBE` repository or the `research/stockfish-e000` branch from the tools available in this session, so I am treating the repository-specific facts in your brief—E020 Magnitude, E018 selective recovery, E017 trajectory prediction, E025 memory, N002–N004, the SF19 pin, the mobile/WASM profile, and the stated experimental outcomes—as supplied project context rather than independently verified repository findings.

The external baseline has already moved since Stockfish 19. Stockfish 19 was released on September 5, 2026; its release introduced the SFNNv16 evaluation architecture, `PP_3Wide` pawn-pair features, quantization-aware training, rescoring with a strong Leela network, universal binaries, and new WebAssembly support. [\[1\]](https://stockfishchess.org/blog/2026/stockfish-19/) Since then, current upstream Stockfish has advanced through SFNNv17–20. As of December 1, 2026, SFNNv20 has been current since November 9; SFNNv18 introduced K32Q2 features and i8 feature-transformer weights, SFNNv19 added a third king/major-piece feature block, and SFNNv20 expanded subnetwork selection using pawn layout and non-pawn material configuration. [\[2\]](https://official-stockfish.github.io/docs/nnue-pytorch-wiki/docs/nnue_architecture_history.html)

That changes the target. The best path for LOBE is not to imitate the September 2026 release. The promising research space is where upstream Stockfish is still making heuristic approximations: **where to spend search, which uncertain candidates deserve re-search, how to train the evaluator for downstream search decisions rather than pointwise evaluation error, and how to preserve evaluation quality under much tighter memory and latency budgets.** Stockfish itself remains a highly selective PVS/alpha-beta engine with transposition-table cutoffs, null-move pruning, ProbCut, singular extensions, continuation-history logic, internal iterative reductions, and complex LMR decisions conditioned on PV status, history, node type, evaluation and other search state. [\[3\]](https://github.com/official-stockfish/Stockfish/blob/master/src/search.cpp)

My central recommendation is therefore a three-layer research program:

\[
\boxed{
\text{strength}
=
\text{better evaluator}
+
\text{better allocation of search}
+
\text{more useful work per cycle}
}
\]

The third term is not synonymous with nodes per second. A 5% NPS gain is valuable only if the altered implementation does not degrade move ordering, evaluator quality, cache behavior elsewhere, or selective-search accuracy. Stockfish's own testing methodology explicitly treats speedups as competitive changes that must survive game testing rather than as sufficient evidence by themselves. [\[4\]](https://official-stockfish.github.io/docs/fishtest-wiki/Creating-my-first-test.html)

## Search intelligence and value of computation

The strongest theoretical match to E017/E018 is **rational metareasoning**. Russell and Wefald formalized search steps themselves as decisions: computation has value only insofar as its expected result can change the external decision enough to justify its cost. Their game-tree formulation estimates the expected utility of a search computation rather than mechanically expanding the apparently best branch, and their MGSS* prototype beat conventional alpha-beta in Othello while expanding fewer nodes under the same evaluation function. [\[5\]](https://ijcai.org/proceedings/1989/53) The broader metareasoning framework explicitly uses uncertainty about computation outcomes and decision theory to allocate bounded computational effort. [\[7\]](https://doi.org/10.1016/0004-3702(91)90015-C)

That is almost exactly the mathematical foundation LOBE needs for a principled generalization of E018.

Suppose the current root candidates have uncertain true utilities \(V_i\), with current posterior information \(D\). Let \(i^\star(D)\) be the move presently selected. For an extra computation \(c\)—for example, a one-ply LMR reduction rollback, a narrow-window verification, an extra candidate search, or a deeper evaluation—the appropriate quantity is

\[
\operatorname{VOC}(c\mid D)
=
\mathbb E\!\left[
U\!\left(i^\star(D\cup O_c)\right)
-
U\!\left(i^\star(D)\right)
\mid D
\right]
-
\lambda C(c),
\]

where \(O_c\) is the random observation produced by computation \(c\), \(C(c)\) is cost in nodes or time, and \(\lambda\) converts compute cost to decision utility. This is a direct decision-theoretic extension of Russell–Wefald rather than a new physical principle. [\[5\]](https://ijcai.org/proceedings/1989/53) [\[6\]](https://www2.eecs.berkeley.edu/Pubs/TechRpts/1988/5755.html)

For LOBE, exact Bayesian modeling would be too expensive inside search. The practical version should be a learned or fitted **low-cost VOC proxy**:

\[
\widehat{\operatorname{VOC}}
=
w^\top x
+
x^\top Qx,
\]

with features such as root score gap, score volatility across completed depths, PV turnover count, fail-high/fail-low history, LMR amount, move history, node type, tactical status, previous iteration rank, static-eval disagreement, and whether the candidate had prior PV support. Stockfish already bases LMR and pruning on many similarly cheap state variables, so the engineering requirement is not conceptual plausibility but incremental information beyond what current heuristics already encode. [\[3\]](https://github.com/official-stockfish/Stockfish/blob/master/src/search.cpp)

The strongest version of E018 is therefore not “restore one ply to previously supported PV moves.” It is **search-risk prediction**. Let \(Y=1\) when a reduced or discarded move would have changed the final root decision after a more expensive reference search. Train a small model

\[
p_\theta(Y=1\mid x)
\]

offline, then trigger verification only when

\[
p_\theta(Y=1\mid x)\cdot L(x) > \lambda C(x),
\]

where \(L(x)\) estimates expected decision loss if the miss is real. The classifier can be compressed to a shallow integer tree, lookup table, logistic score, or tiny linear interaction model. The output is not an evaluation score; it is a **computation-allocation score**.

This direction is more defensible than globally softening LMR. Stockfish's current search aggressively reduces later moves but modulates reductions using TT-PV status, move count, correction value, cut-node state, move history, current evaluation, and expected ALL-node behavior. [\[3\]](https://github.com/official-stockfish/Stockfish/blob/master/src/search.cpp) A universal “reduce less” patch will usually explode the tree. A sparse intervention should instead identify rare positions where the existing reduction estimator is miscalibrated.

The most informative training examples should be *counterfactual search failures*. For each node sampled from real games or self-play, record the normal search decision and a more expensive reference decision. Label separately:

\[
\text{discovery failure},
\quad
\text{ranking failure},
\quad
\text{reduction failure},
\quad
\text{pruning failure},
\quad
\text{evaluation failure}.
\]

That distinction matters because the remedies differ. A move absent from candidate ordering needs nomination or move ordering; a move seen but over-reduced needs selective recovery; a move fully searched but evaluated incorrectly needs NNUE work. Deep Blue's search-control research similarly emphasized selective extensions as a way of reducing vulnerability to evaluation errors rather than simply searching uniformly deeper. [\[8\]](https://aaai.org/papers/0004-ss99-07-004-search-control-methods-in-deep-blue/)

For E020 Magnitude, the correct next mathematical step is contextualization rather than multiplying feature count indiscriminately. If the current ordering bonus is

\[
B(m)=384x_1+384x_2,
\]

replace fixed coefficients with a small conditional model

\[
B(m,s)
=
\sum_i w_i x_i
+
\sum_{i<j}q_{ij}x_ix_j
+
u^\top z(s),
\]

where \(z(s)\) contains only cheap state: game phase, king safety proxy, pawn distance to promotion, capture status, whether the promoted square is controlled, static-eval band, previous move history and whether the branch is PV/cut/all. The quadratic term should be sparse. Search features are worthwhile only when their cost is far below the node work they save.

A good implementation target is below roughly a handful of integer operations plus already-computed bitboard tests per move. If the feature requires attack-map construction not already needed at that point, it is likely too expensive unless it produces a substantial pruning or ordering gain.

## NNUE improvement beyond ordinary value fitting

Stockfish's NNUE design is explicitly optimized around three constraints: sparse inputs, minimal feature changes between adjacent positions, and low-precision integer inference. The official documentation states that modern NNUE input sparsity is around 0.1%, that the first layer holds much of the model capacity, and that later layers are kept narrow because expensive dense layers rapidly dominate inference cost. [\[9\]](https://official-stockfish.github.io/docs/nnue-pytorch-wiki/docs/nnue.html) This makes many standard deep-learning ideas inappropriate even if they improve offline loss.

The current upstream direction is especially instructive. Stockfish has moved from HalfKA-style piece-square inputs to richer sparse features, including threats, pawn pairs, king/material-conditioned buckets and multiple layer stacks, while moving feature-transformer weights to i8 because accumulation increasingly became memory-bandwidth constrained. [\[2\]](https://official-stockfish.github.io/docs/nnue-pytorch-wiki/docs/nnue_architecture_history.html) [\[9\]](https://official-stockfish.github.io/docs/nnue-pytorch-wiki/docs/nnue.html) The lesson for LOBE is that **feature engineering is still highly relevant even in NNUE**, provided the feature is sparse, cheap to update and aligned with evaluation errors that search actually cares about.

Your N004 direction should therefore move from pointwise value loss to **decision-weighted representation learning**. Stockfish's trainer already supports blended evaluation/game-result targets in WDL space and quantization-aware training; the current configuration exposes fake activation and weight quantization during training. [\[10\]](https://github.com/official-stockfish/nnue-pytorch/blob/master/model/config.py) [\[9\]](https://official-stockfish.github.io/docs/nnue-pytorch-wiki/docs/nnue.html) This makes it natural to add ranking and consequence terms without changing inference cost.

A useful composite objective is

\[
\mathcal L
=
\mathcal L_{\text{value}}
+\alpha \mathcal L_{\text{sibling}}
+\beta \mathcal L_{\text{root-regret}}
+\gamma \mathcal L_{\text{calibration}}.
\]

The ordinary value component can remain close to Stockfish's WDL-space loss. [\[9\]](https://official-stockfish.github.io/docs/nnue-pytorch-wiki/docs/nnue.html) For siblings \(i,j\) generated from the same parent, a pairwise ranking term can be

\[
\mathcal L_{\text{sibling}}
=
\log\!\left(
1+
e^{-y_{ij}(\hat v_i-\hat v_j)/\tau}
\right),
\]

where \(y_{ij}\in\{-1,+1\}\) is derived from a stronger teacher search. This teaches *relative* ordering, which is directly useful to alpha-beta.

For consequence weighting, assign each training position a weight approximating the search damage caused by evaluator error:

\[
w_p
=
\operatorname{clip}
\left(
\frac{
|\Delta U_{\text{root}}|
}{
c+\operatorname{nodes}_{\text{extra}}
},
w_{\min},w_{\max}
\right).
\]

The numerator can be estimated from how much a deeper reference search changes the root decision or WDL estimate. This is not an established Stockfish training method; it is a proposed extension of your N004 concept, grounded in rational metareasoning and ranking-loss methodology. It should be tested against a plain WDL-trained NNUE because a lower search-aware loss does not guarantee stronger chess.

Teacher diversity is also worth testing, but carefully. Stockfish 19 explicitly used hundreds of billions of positions rescored by a strong Leela network, so “distill from Leela” by itself is no longer novel. [\[1\]](https://stockfishchess.org/blog/2026/stockfish-19/) Knowledge distillation is a well-established way to compress ensemble or teacher knowledge into a cheaper student. [\[11\]](https://arxiv.org/abs/1503.02531) The potentially novel LOBE contribution would be **disagreement-directed distillation**: oversample positions where Stockfish-depth-\(d\), deeper Stockfish, Leela, and perhaps another independent engine disagree materially.

Define teacher disagreement

\[
D(p)=
\operatorname{Var}_k
\left[
\operatorname{logit}
P_k(\text{WDL}\mid p)
\right].
\]

Then sample approximately proportional to

\[
P(p)\propto
\epsilon + D(p)^\eta,
\]

subject to caps preventing the dataset from becoming a collection of pathological tactics. This is a hard-negative curriculum. The experiment should compare uniform sampling, disagreement sampling, and root-regret sampling at identical training steps and identical network topology.

The strongest feature work is likely to be **incrementally computable relational features** rather than a larger dense network. Candidates include compact attack/defense relationship classes, pawn islands/connected passers encoded by local pair features, king-zone pressure classes, trapped-piece geometry and reduced tactical interaction features. But every feature must be measured for three quantities:

\[
\Delta \text{loss},\qquad
\Delta \text{NPS},\qquad
\Delta \text{playing strength}.
\]

Stockfish's recent architecture evolution shows that features can be added and later removed when redundant; for example, SFNNv11 and v12 removed some threat directions, while v14 and v16 changed pawn/threat structure, and v17 removed the direct PSQT-like connection. [\[2\]](https://official-stockfish.github.io/docs/nnue-pytorch-wiki/docs/nnue_architecture_history.html) This is a useful precedent: feature ablation must be continuous.

For mobile LOBE, a particularly promising research axis is **architecture specialization by hardware target**. A network optimal for AVX-VNNI desktop hardware is not necessarily optimal for Apple ARM or WASM. Stockfish's NNUE documentation notes that i8 feature-transformer quantization benefits ARM relatively strongly because of efficient SIMD conversions, while the Stockfish build system explicitly supports ARM NEON dot-product targets, AVX-VNNI, AVX-512 and relaxed-SIMD WebAssembly targets. [\[9\]](https://official-stockfish.github.io/docs/nnue-pytorch-wiki/docs/nnue.html) [\[12\]](https://github.com/official-stockfish/Stockfish/blob/master/src/Makefile)

That suggests training several nets under an explicit hardware cost term:

\[
\mathcal J(\theta)
=
\mathcal L_{\text{chess}}(\theta)
+
\lambda_{\text{lat}}
\hat T_{\text{device}}(\theta)
+
\lambda_{\text{mem}}
M(\theta).
\]

This is a rate–distortion–compute formulation: the “distortion” is chess decision loss, the rate is model memory, and compute is measured target latency.

## Faster calculation, memory hierarchy and compression

Stockfish already uses aggressively specialized hardware paths. Its build system supports AVX2, AVX-VNNI, AVX-512, ARM NEON and ARM dot-product instructions, and WASM SIMD/relaxed-SIMD builds; its optimized builds use `-O3`, link-time optimization and profile-guided build infrastructure. [\[12\]](https://github.com/official-stockfish/Stockfish/blob/master/src/Makefile) ARM's own architecture documentation confirms native 8-bit dot-product operations in the Armv8.2-A Advanced SIMD extensions, and Intel exposes dedicated VNNI instruction families for low-precision dot products. [\[13\]](https://documentation-service.arm.com/static/5f7b5205bcda971b14568107) [\[14\]](https://www.intel.com/content/www/us/en/docs/intrinsics-guide/index.html)

For LOBE, low-level optimization should start with **hardware-counter attribution**, not hand-written intrinsics. Measure cycles per node, instructions per node, branch misses, L1/L2/LLC misses, frontend stalls, backend memory stalls, NNUE calls per node, accumulator refresh frequency, and bytes loaded per evaluation. The purpose is to determine whether the mobile bottleneck is arithmetic, branch prediction, cache misses, memory bandwidth or browser/runtime overhead.

For native Apple Silicon, the first optimization target should be the accumulator and first dense layer, because NNUE explicitly concentrates most model capacity there. [\[9\]](https://official-stockfish.github.io/docs/nnue-pytorch-wiki/docs/nnue.html) For WASM, relaxed SIMD is relevant because WebAssembly 3.0 added relaxed vector operations specifically to allow more direct mapping onto hardware where exact portable SIMD semantics otherwise require extra instructions. [\[15\]](https://www.w3.org/TR/wasm-core/) Current Stockfish's `wasm32` target already enables `-msimd128`, and the relaxed target adds `-mrelaxed-simd`. [\[12\]](https://github.com/official-stockfish/Stockfish/blob/master/src/Makefile)

The fastest useful NNUE computation is often the computation avoided. Stockfish's accumulator caches retain transformed state by king location and allow updates rather than complete feature-transform rebuilds; the source calls these accumulator caches “Finny Tables.” [\[16\]](https://github.com/official-stockfish/Stockfish/blob/master/src/nnue/nnue_accumulator.h) For LOBE, measure the distribution of refresh causes. A new feature set that produces excellent loss but forces frequent rebuilds can be a competitive regression.

Memory layout deserves as much attention as instruction count. For each hot structure, benchmark AoS versus SoA, cache-line alignment, packed histories, TT entry width and replacement metadata. A transposition-table change must be judged by hit quality and cutoff value, not merely occupancy. Stockfish's current search checks TT bounds, TT depth, rule-50 state, legality and even next-position TT consistency in some cutoff paths, showing that a “TT hit” has varying informational value. [\[3\]](https://github.com/official-stockfish/Stockfish/blob/master/src/search.cpp)

Compression should likewise optimize runtime rather than archive size. Han et al.'s Deep Compression demonstrated that pruning, quantization and entropy coding can drastically reduce neural-network storage and improve energy efficiency when the compressed representation fits memory hierarchy better. [\[17\]](https://doi.org/10.48550/arXiv.1510.00149) But Huffman or other entropy coding is usually a poor fit for random-access NNUE inference unless weights are decompressed into a runtime-ready representation first. In an engine, model-file compression and inference-time compression are separate problems.

The most relevant compression families for LOBE are:

\[
\text{quantization},\quad
\text{structured sparsity},\quad
\text{weight sharing},\quad
\text{low rank},\quad
\text{symmetry tying}.
\]

Quantization is already validated by NNUE itself and by broader integer-only inference research, which demonstrated that quantization-aware training can preserve model quality while enabling efficient integer arithmetic on mobile CPUs. [\[18\]](https://openaccess.thecvf.com/content_cvpr_2018/html/Jacob_Quantization_and_Training_CVPR_2018_paper.html)

Low-rank compression is more ambiguous. For a dense weight matrix \(W\in \mathbb R^{m\times n}\), replace

\[
W \approx UV^\top,\qquad
U\in\mathbb R^{m\times r},\,
V\in\mathbb R^{n\times r}.
\]

Dense multiply cost changes from \(O(mn)\) to \(O(r(m+n))\). The break-even condition is approximately

\[
r < \frac{mn}{m+n}.
\]

But NNUE's first layer is special: because only a tiny number of input features are active, its effective cost is sparse row accumulation rather than a full dense matrix multiply. [\[9\]](https://official-stockfish.github.io/docs/nnue-pytorch-wiki/docs/nnue.html) Therefore factorizing the feature transformer may actually increase runtime even if it compresses parameters. Low rank should first be tested on later dense layers or on groups of feature embeddings where rank structure is empirically demonstrated.

Tensor-train and related decompositions can greatly reduce generic tensor storage when low TT-ranks exist, with storage scaling like \(O(NIR^2)\) rather than the full tensor size in suitable factorizations. [\[19\]](https://doi.org/10.1137/090752286) Yet that advantage does not automatically transfer to NNUE because the runtime kernel is not a generic high-order dense tensor contraction. Any tensor factorization must be benchmarked against the brutally efficient baseline of contiguous i8/i16 accumulation.

A better NNUE-specific compression candidate is **clustered feature embeddings**. Suppose feature-transformer rows \(w_f\) can be approximated by

\[
w_f \approx c_{k(f)} + r_f,
\]

where \(c_k\) is a shared centroid and \(r_f\) is a sparse or low-precision residual. This offers a tunable rate–distortion scheme. However, if each update now requires two unrelated memory reads rather than one contiguous row load, theoretical compression can lose on latency. The experiment must measure cache misses and wall-clock throughput.

## Harmonic, spectral and quantum-inspired mathematics

There is a legitimate mathematical research program here, but it must be separated from claims of quantum acceleration.

Suppose LOBE associates a real amplitude \(a_i\) and phase \(\theta_i\) with tactical feature \(i\):

\[
\psi_i=a_i e^{i\theta_i}.
\]

Then

\[
\left|\sum_i\psi_i\right|^2
=
\sum_i a_i^2
+
2\sum_{i<j}a_i a_j\cos(\theta_i-\theta_j).
\]

Writing

\[
u_i=\cos\theta_i,\qquad
v_i=\sin\theta_i,
\]

gives

\[
Q_{ij}
=
\cos(\theta_i-\theta_j)
=
u_i u_j+v_i v_j,
\]

hence

\[
Q=uu^\top+vv^\top.
\]

Therefore

\[
a^\top Qa
=
\left|\sum_i a_i e^{i\theta_i}\right|^2.
\]

This proves an important constraint:

\[
\boxed{Q\succeq0,\qquad \operatorname{rank}(Q)\le2.}
\]

So a single fixed-phase complex-amplitude channel is exactly a **real positive-semidefinite quadratic interaction model of rank at most two**. It cannot express an arbitrary signed quadratic interaction matrix. With \(K\) independent positive channels,

\[
Q=\sum_{k=1}^{K}
(u_ku_k^\top+v_kv_k^\top),
\]

so \(Q\) remains PSD and has rank at most \(2K\). To model indefinite interactions one needs signed channel weights or a difference of Gram matrices,

\[
Q=UU^\top-VV^\top,
\]

which is ordinary real low-rank algebra. There is no quantum computational speedup in this representation.

That does not make the idea useless. It means the correct baseline is a sparse or low-rank real quadratic model. For a feature vector \(x\), compare:

\[
f_{\text{linear}}(x)=w^\top x,
\]

\[
f_{\text{quadratic}}(x)=w^\top x+x^\top Qx,
\]

\[
f_{\text{phase}}(x)
=
w^\top x+
\left|
\sum_i a_i(x)e^{i\theta_i}
\right|^2.
\]

If the phase model generalizes better under the same number of free parameters, it has value as a structural regularizer. If not, complex notation is merely a reparameterization.

The stronger harmonic direction is **symmetry and spectral decomposition**. Group-equivariant neural networks exploit known symmetries by tying parameters under transformations, which can reduce sample complexity. [\[20\]](https://proceedings.mlr.press/v48/cohenc16.html) Stockfish already exploits a limited horizontal symmetry in its HalfKA-derived feature construction, and recent NNUE architectures explicitly align mirroring rules across feature families. [\[2\]](https://official-stockfish.github.io/docs/nnue-pytorch-wiki/docs/nnue_architecture_history.html)

Chess, however, is not invariant under the full dihedral symmetry group of the board in every representation. Pawn movement has direction; castling rights distinguish sides and files; en passant is directional; king-side and queen-side structure can have different semantic roles; and side-to-move flips value. The safe symmetries are therefore conditional. A mathematically principled experiment would define a subgroup \(G\) of transformations that preserve the representation and target exactly, then impose

\[
f(gx)=\rho(g)f(x)
\qquad
\forall g\in G,
\]

where \(\rho(g)\) accounts for value sign flips when color perspective changes.

Spectral graph methods are another possible source of structure. Graph signal processing defines Fourier-like bases from graph Laplacians, allowing localized or low-frequency structure to be extracted from irregular graphs. [\[21\]](https://arxiv.org/abs/1211.0053) [\[22\]](https://papers.neurips.cc/paper_files/paper/2016/hash/04df4d434d481c5bb723be1b6df1ee65-Abstract.html) A chess position can be mapped to several graphs: attack graph, defense graph, pin graph, king-zone influence graph or pawn-connectivity graph. The lowest graph-Laplacian modes may capture coherent structures such as connected pawn chains or coordinated piece groups.

But a full eigendecomposition is completely inappropriate inside search. The only competitive version is one where spectral features are either precomputed symbolically or approximated by a tiny polynomial filter:

\[
h(L)x
=
\sum_{k=0}^K c_kL^kx,
\]

with \(K\) perhaps 1–2 and \(Lx\) implemented by bitboard-local neighborhood operations. This should be viewed as a way to design cheap relational features, not as an invitation to run spectral linear algebra per node.

Walsh–Hadamard transforms are more interesting from a compute perspective because the transform is addition/subtraction only:

\[
H_{2n}
=
\begin{bmatrix}
H_n&H_n\\
H_n&-H_n
\end{bmatrix},
\]

with \(O(n\log n)\) arithmetic. A structured later-layer matrix such as

\[
W \approx D_1HD_2HD_3
\]

could drastically reduce parameter count. The problem is that current NNUE later layers are already very small, while the first layer benefits from sparse lookup rather than dense transform structure. [\[9\]](https://official-stockfish.github.io/docs/nnue-pytorch-wiki/docs/nnue.html) Therefore Walsh/Hadamard structure is an ambitious experiment, not a priority.

The most plausible “harmonic” project for LOBE is consequently **low-rank relational search scoring**, where tactical motifs have learned pairwise constructive or destructive interactions but the implementation is reduced to a few dot products:

\[
x^\top Qx,\qquad Q\approx UV^\top,
\]

so

\[
x^\top Qx
=
(U^\top x)^\top(V^\top x).
\]

For sparse binary \(x\), only active features contribute. This could generalize E020 Magnitude's manually selected interactions while remaining integer-friendly.

## Experimental program and stop criteria

The most important discipline is to distinguish **offline predictor quality**, **fixed-node search efficiency**, **equal-clock engine strength**, and **hardware throughput**. These answer different questions. Fishtest uses paired-game pentanomial statistics and a generalized SPRT framework because color-swapped opening pairs contain more information than raw W/D/L counts. [\[23\]](https://official-stockfish.github.io/docs/fishtest-wiki/Fishtest-Mathematics.html) Stockfish's standard workflow uses STC followed by LTC testing for functional changes, and its documentation explicitly warns about selection bias, broad Elo error bars and repeated-try bias. [\[4\]](https://official-stockfish.github.io/docs/fishtest-wiki/Creating-my-first-test.html) [\[24\]](https://official-stockfish.github.io/docs/fishtest-wiki/Fishtest-FAQ.html)

For LOBE, I would run the following staged program:

| Priority | Experiment | Cost target | Primary metric | Go criterion | Stop criterion |
|---|---|---:|---|---|---|
| A | E018→search-risk classifier | <20 integer ops at activation site | changed-root-decision recall at fixed false-trigger rate | materially improves fixed-node root agreement with deeper teacher | no improvement over simple hand threshold |
| A | N004 sibling-ranking loss | zero inference overhead | sibling Kendall/pairwise accuracy + engine match | better match strength at identical net architecture | better offline loss but neutral/negative engine result |
| A | Disagreement-directed training data | training only | holdout WDL/ranking error and match score | beats uniform data at fixed examples | no gain after equalized training compute |
| A | ARM/WASM accumulator profiling | zero algorithmic change | cycles/eval, L1/L2 misses, NPS | clear hot-path attribution and reproducible speedup | speedup disappears in search benchmark |
| B | Contextual Magnitude | <5–10 ns/move equivalent native | first-move cutoff rate, nodes-to-depth | lower nodes for same root answer and match gain | feature cost exceeds saved search |
| B | Tiny VOC root verification | <0.5–1% node overhead | root-regret reduction per extra node | positive paired fixed-node result | activation too rare or too broad |
| B | Feature-transformer residual compression | no extra cache miss on hot path | bytes/eval + cycles/eval | smaller and equal/faster with no Elo loss | extra indirection wipes out savings |
| C | Sparse low-rank tactical interactions | <0.2% NPS cost | ordering effectiveness | better cutoff efficiency | quadratic model no better than linear |
| C | Graph/harmonic relational feature | bitboard-only implementation | incremental eval quality | survives ablation against cheap real baseline | requires per-node dynamic spectral work |
| C | Walsh/Hadamard structured layers | later layers only | latency × error tradeoff | wins hardware-specific Pareto frontier | slower than dense SIMD layer |

For the search-risk experiment, the minimal pseudocode is:

```cpp
if (reduced_move && candidate_risk_features_available) {
    int risk =
          W0
        + W_GAP      * score_gap_bucket
        + W_VOL      * pv_volatility
        + W_PREV_PV  * was_previous_pv
        + W_RED      * reduction
        + W_HIST     * history_bucket
        + W_TAC      * tactical_flag;

    if (risk >= VERIFY_THRESHOLD)
        verify_one_ply_deeper();
}
```

This is intentionally primitive. A logistic model can be trained in Python, then coefficients quantized to small integers. Before adding nonlinear machinery, compare it against a three-variable threshold rule. If the complex model does not outperform the simple one, reject it.

For the NNUE sibling experiment:

```python
value_loss = wdl_loss(pred, teacher)

delta_pred = pred_child_a - pred_child_b
rank_loss = softplus(-label * delta_pred / tau)

regret_weight = clamp(root_regret / (extra_nodes + c), lo, hi)

loss = value_loss + alpha * regret_weight * rank_loss
```

A crucial ablation is to keep the network, teacher data, batch count and optimizer identical while changing only the loss. Any architecture change in the same test makes attribution weaker.

For equal-resource testing, use two regimes. **Fixed-node** tests isolate search quality from implementation speed; Stockfish calls this `nodestime` and uses node-budget management specifically when speed independence is required. [\[4\]](https://official-stockfish.github.io/docs/fishtest-wiki/Creating-my-first-test.html) **Equal-clock** tests measure the actual competition objective. A patch that wins fixed-node but is slower may still lose real games; a low-level optimization may be neutral at fixed nodes but stronger at equal time.

Opening independence should be taken more seriously than a single book. Stockfish's own FAQ notes book-selection bias and warns that a patch appearing strong on one testing book can regress when retested elsewhere. [\[24\]](https://official-stockfish.github.io/docs/fishtest-wiki/Fishtest-FAQ.html) LOBE should therefore maintain at least three non-overlapping opening families plus tactical/endgame adversarial suites, and report results separately before pooling them.

No Elo claim should be accepted from a small exploratory match. Fishtest's progression tests use tens of thousands of games, and current regression testing uses 60,000 games for both one-thread and eight-thread LTC regressions. [\[25\]](https://official-stockfish.github.io/docs/stockfish-wiki/Regression-Tests.html) LOBE does not necessarily need that scale for early rejection, but final claims against Stockfish should use paired pentanomial statistics with preregistered thresholds and should preserve both positive and failed experiments to reduce publication/selection bias.

Competition eligibility is separate from playing strength. Stockfish is GPLv3; distributed modified binaries must be accompanied by the license and corresponding source or an appropriate source pointer, and modifications must remain under GPLv3. [\[26\]](https://github.com/official-stockfish/Stockfish) Tournament rules can additionally impose originality or uniqueness requirements on derivatives, so a Stockfish-derived LOBE should not assume eligibility merely because the software license permits modification. [\[27\]](https://tcec-chess.com/archive/)

## Recommended research roadmap

Near term, the best probability-adjusted work is **not** a radical new evaluator. It is to instrument the current search and NNUE pipeline so every failure can be attributed. Build the failure atlas from real root decisions, add counterfactual deeper-search labels, and train the smallest possible search-risk model. In parallel, port N004 from pointwise value learning to sibling ranking and root-regret weighting while leaving the inference architecture unchanged. These experiments directly exploit LOBE's existing E017/E018/N004 lines and carry almost no architectural risk.

The next layer should target **hardware-specific evaluator efficiency**. Profile native ARM, desktop x86 and WASM separately. Current Stockfish has already demonstrated that the same conceptual NNUE can require different instruction-level paths for AVX, VNNI, NEON dot product and WASM SIMD. [\[12\]](https://github.com/official-stockfish/Stockfish/blob/master/src/Makefile) LOBE can be unusually competitive in constrained environments if it optimizes the model architecture jointly with the target memory hierarchy instead of treating the network as hardware-independent.

The strongest medium-term NNUE hypothesis is **decision-aware distillation**: train on positions selected by teacher disagreement and search consequence, not by random sampling alone. Stockfish already uses Leela-rescored data, so the novelty must come from *which positions are selected and how their errors are weighted*, not merely from having Leela labels. [\[1\]](https://stockfishchess.org/blog/2026/stockfish-19/)

The strongest medium-term search hypothesis is **learned computation allocation**. E018's supplied CF001 result is exactly the type of rare, high-impact case a VOC controller should detect; its supplied low activation on the holdout is also the warning that hard-coded trigger rules may be too narrow. The target is not maximum intervention recall. It is:

\[
\max
\frac{
\text{decision regret prevented}
}{
\text{additional nodes}
}.
\]

The ambitious line is relational/harmonic structure. Here, the disciplined research order should be real sparse linear model → real sparse quadratic model → low-rank quadratic model → constrained phase model → graph-derived feature model. Only advance when the more structured model wins on out-of-family holdouts at matched parameter count and runtime. This ensures that any “harmonic” advantage is demonstrated rather than attributed to extra degrees of freedom.

The most important negative conclusion from the mathematics is that a complex-amplitude interference layer does **not** create a quantum speedup. A single channel is a rank-\(\le2\) PSD real quadratic form. Its scientific value, if any, must come from regularization, compression or inductive bias.

The most important positive conclusion is that LOBE does have a potentially differentiated research direction: **make the engine model the value of its own computation.** Current Stockfish is extraordinarily sophisticated at estimating which branches to prune or reduce, but those rules are still hand-engineered and locally tuned. [\[3\]](https://github.com/official-stockfish/Stockfish/blob/master/src/search.cpp) A low-overhead, consequence-trained search-risk model that learns when ordinary selectivity is likely to discard a decision-changing move would be both mathematically grounded and genuinely distinct from simply adding another chess feature.

## Limitations and what remains unvalidated

I did not compile LOBE, run its trainer, inspect private branch source, benchmark the WASM/iPhone path, reproduce E020/E018 results, or launch any matches. The LOBE-specific experimental results referenced above therefore remain project-supplied evidence, not independently reproduced results.

The literature supports metareasoning, low-precision inference, distillation, sparse/incremental NNUE, symmetry-aware learning and structured compression as general methods. [\[7\]](https://doi.org/10.1016/0004-3702(91)90015-C) [\[18\]](https://openaccess.thecvf.com/content_cvpr_2018/html/Jacob_Quantization_and_Training_CVPR_2018_paper.html) [\[11\]](https://arxiv.org/abs/1503.02531) [\[9\]](https://official-stockfish.github.io/docs/nnue-pytorch-wiki/docs/nnue.html) [\[20\]](https://proceedings.mlr.press/v48/cohenc16.html) [\[17\]](https://doi.org/10.48550/arXiv.1510.00149) It does **not** establish that any proposed LOBE modification will beat current Stockfish. At this level, tiny implementation effects and interactions among search heuristics dominate intuition; only controlled engine matches can establish strength.

The current upstream target also moves quickly. SFNNv20 became current on November 9, 2026, only about two months after Stockfish 19, and the architecture changed several times during that interval. [\[2\]](https://official-stockfish.github.io/docs/nnue-pytorch-wiki/docs/nnue_architecture_history.html) Any claim of “beating Stockfish” therefore needs a frozen commit hash, compiler, network, hardware, thread/hash configuration, tablebase setting, opening set and testing protocol.

The research direction with the best balance of novelty, mathematical defensibility, runtime feasibility and compatibility with the supplied LOBE infrastructure is:

\[
\boxed{
\text{search-risk prediction}
+
\text{decision-aware NNUE training}
+
\text{hardware-specific integer inference}
}
\]

with harmonic/spectral ideas retained as controlled representational experiments rather than assumed sources of advantage.

## References

*Citation maintenance (2026-12-01): The original ChatGPT session-specific citation identifiers were replaced with portable links to independently located publications and official technical documentation. These are reconstructed supporting references, not a recovery of the original session's exact source metadata. Living upstream documentation and `master` source links may change; freeze relevant commits for reproduction. The research text, mathematical claims, proposed experiments and original limitations above have otherwise been preserved. These references support the underlying methods, not untested LOBE performance claims.*

1. Stockfish developers (2026-09-05). Stockfish 19 — official release announcement. [Source](https://stockfishchess.org/blog/2026/stockfish-19/).
2. Stockfish developers. Historical Stockfish evaluation network architectures (SFNNv1–20), Stockfish Docs. [Source](https://official-stockfish.github.io/docs/nnue-pytorch-wiki/docs/nnue_architecture_history.html).
3. Stockfish developers. Search implementation (search.cpp), upstream source. [Source](https://github.com/official-stockfish/Stockfish/blob/master/src/search.cpp).
4. Stockfish developers. Creating a test on Fishtest — testing methodology and nodestime. [Source](https://official-stockfish.github.io/docs/fishtest-wiki/Creating-my-first-test.html).
5. Russell, S. J., & Wefald, E. H. (1989). On Optimal Game-Tree Search Using Rational Meta-Reasoning. IJCAI. [Source](https://ijcai.org/proceedings/1989/53).
6. Russell, S. J., & Wefald, E. H. (1988). Decision-Theoretic Control of Reasoning: General Theory and an Application to Game-Playing. UC Berkeley technical report. [Source](https://www2.eecs.berkeley.edu/Pubs/TechRpts/1988/5755.html).
7. Russell, S., & Wefald, E. (1991). Principles of metareasoning. Artificial Intelligence, 49, 361–395. [Source](https://doi.org/10.1016/0004-3702(91)90015-C).
8. Campbell, M., Hoane, A. J., Jr., & Hsu, F.-h. (1999). Search Control Methods in Deep Blue. AAAI Spring Symposium. [Source](https://aaai.org/papers/0004-ss99-07-004-search-control-methods-in-deep-blue/).
9. Stockfish developers. NNUE — principles, sparse incremental evaluation, quantization, and training loss. Stockfish Docs. [Source](https://official-stockfish.github.io/docs/nnue-pytorch-wiki/docs/nnue.html).
10. Stockfish developers. NNUE PyTorch model configuration (including fake quantization), upstream source. [Source](https://github.com/official-stockfish/nnue-pytorch/blob/master/model/config.py).
11. Hinton, G., Vinyals, O., & Dean, J. (2015). Distilling the Knowledge in a Neural Network. arXiv:1503.02531. [Source](https://arxiv.org/abs/1503.02531).
12. Stockfish developers. Build configuration (src/Makefile), upstream source. [Source](https://github.com/official-stockfish/Stockfish/blob/master/src/Makefile).
13. Arm. Arm Neon Intrinsics Reference — dot product instructions. [Source](https://documentation-service.arm.com/static/5f7b5205bcda971b14568107).
14. Intel. Intel Intrinsics Guide — AVX-VNNI and AVX-512 VNNI. [Source](https://www.intel.com/content/www/us/en/docs/intrinsics-guide/index.html).
15. W3C. WebAssembly Core Specification, release 3.0. [Source](https://www.w3.org/TR/wasm-core/).
16. Stockfish developers. NNUE accumulator and cache implementation (Finny Tables), upstream source. [Source](https://github.com/official-stockfish/Stockfish/blob/master/src/nnue/nnue_accumulator.h).
17. Han, S., Mao, H., & Dally, W. J. (2016). Deep Compression: Compressing Deep Neural Networks with Pruning, Trained Quantization and Huffman Coding. ICLR; arXiv:1510.00149. [Source](https://doi.org/10.48550/arXiv.1510.00149).
18. Jacob, B., et al. (2018). Quantization and Training of Neural Networks for Efficient Integer-Arithmetic-Only Inference. CVPR, 2704–2713. [Source](https://openaccess.thecvf.com/content_cvpr_2018/html/Jacob_Quantization_and_Training_CVPR_2018_paper.html).
19. Oseledets, I. V. (2011). Tensor-Train Decomposition. SIAM Journal on Scientific Computing, 33(5), 2295–2317. [Source](https://doi.org/10.1137/090752286).
20. Cohen, T., & Welling, M. (2016). Group Equivariant Convolutional Networks. ICML, PMLR 48, 2990–2999. [Source](https://proceedings.mlr.press/v48/cohenc16.html).
21. Shuman, D. I., Narang, S. K., Frossard, P., Ortega, A., & Vandergheynst, P. (2013). The Emerging Field of Signal Processing on Graphs. IEEE Signal Processing Magazine, 30(3), 83–98; arXiv:1211.0053. [Source](https://arxiv.org/abs/1211.0053).
22. Defferrard, M., Bresson, X., & Vandergheynst, P. (2016). Convolutional Neural Networks on Graphs with Fast Localized Spectral Filtering. NeurIPS. [Source](https://papers.neurips.cc/paper_files/paper/2016/hash/04df4d434d481c5bb723be1b6df1ee65-Abstract.html).
23. Stockfish developers. Statistical Methods and Algorithms in Fishtest — pentanomial statistics and SPRT. [Source](https://official-stockfish.github.io/docs/fishtest-wiki/Fishtest-Mathematics.html).
24. Stockfish developers. Fishtest FAQ — testing limitations and opening-book bias. [Source](https://official-stockfish.github.io/docs/fishtest-wiki/Fishtest-FAQ.html).
25. Stockfish developers. Progression / Regression Tests — official test criteria and results. [Source](https://official-stockfish.github.io/docs/stockfish-wiki/Regression-Tests.html).
26. Stockfish developers. Stockfish repository and GPLv3 distribution terms. [Source](https://github.com/official-stockfish/Stockfish).
27. TCEC. Tournament rules and neural-network engine definitions, official archive. [Source](https://tcec-chess.com/archive/).
