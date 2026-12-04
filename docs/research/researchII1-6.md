# LOBE Research II: Mathematics, Information Theory and Computational Architecture of Competitive Chess Intelligence

## Executive findings

This installment focuses on Parts 1–6 of the proposed LOBE Research II program. The central hypothesis is useful but must remain falsifiable:

\[
\boxed{
\eta_{\text{chess}}
=
\frac{\text{decision-relevant information}}
{\text{compute}+\text{memory traffic}+\text{latency}}
}
\]

The numerator is not directly observable, so LOBE should operationalize it through measurable proxies: reduction in root-decision regret, better sibling ranking, fewer tactical reversals, stronger match results at fixed nodes, and stronger match results at equal wall-clock time.

The most important external finding is that the competitive baseline has moved substantially during 2026. Stockfish 19, released September 5, 2026 at commit `edb0d9d`, shipped the **SFNNv16** architecture, removed the secondary small network, added pawn-pair features, incorporated quantization-aware training, and reported training on hundreds of billions of positions rescored with a strong Leela network. Since that release, upstream NNUE has already progressed through SFNNv17–SFNNv20; SFNNv20 became the development architecture on November 9, adding more conditional layer-stack selection based on material and pawn layout. Thus any LOBE NNUE research that compares only with older HalfKA/SFNNv6-era assumptions risks rediscovering things upstream has already absorbed. citeturn728489view0turn575435view0

Stockfish's current direction is revealing. During 2026 it has successively added and then pruned threat features, introduced pawn-pair features, changed feature-transformer quantization, enlarged and restructured layer-stack routing, removed the old PSQT shortcut, and introduced more position-conditioned subnetworks. The lesson is not merely that "larger NNUE is better." The stronger pattern is **structured specialization under severe inference constraints**. citeturn575435view0

LOBE therefore has a better opportunity in three areas than in brute-force architectural enlargement. First, **decision-aware training** can change what a network learns without necessarily increasing deployed inference cost. Second, **incrementally maintainable relational features** could encode interactions not captured efficiently by ordinary unary piece-square features. Third, **search-state prediction** could improve where computation is spent, rather than simply adding more computation.

The proposed Incremental Spectral Accumulation idea is mathematically valid under a low-rank quadratic model, but its value is not established. It is closely related to factorization-machine mathematics, where pairwise interactions are represented by low-rank latent vectors and evaluated in linear rather than quadratic time. This means ISA should be treated as a chess-specific incremental implementation of a known model family, not claimed as a fundamentally new mathematical principle. citeturn720916search2

A second major result is that "compression" must be separated into at least three distinct quantities: serialized network size, working-set size, and runtime bandwidth. Deep Compression showed that pruning, quantization and entropy coding can dramatically reduce storage, but Stockfish's workload is much more sensitive than many ordinary neural models to cache behavior and accumulator-update traffic. A compression scheme that makes a `.nnue` file smaller while adding indirection, decompression, or irregular sparse memory access can make the engine weaker at equal time. citeturn279645academia6turn279645search0

The third major result is negative but important: there is currently no theoretical reason to expect complex-valued amplitudes, "quantum-inspired" phases, primes, Fourier bases or graph spectra to outperform efficient real-valued NNUE representations merely because those formalisms are mathematically richer. Group-equivariant and graph-spectral research demonstrates that structured bases can reduce sample complexity or exploit known symmetries, but their benefit depends on matching the actual invariances and relational structure of the domain. Chess has only partial symmetries because pawn direction, side to move, castling state, en passant and history-dependent rules break many geometric equivalences. citeturn145435search0turn145435search7

The single best immediate experiment is therefore **not ISA and not a large architectural rewrite**. It is a decision-aware NNUE training experiment that leaves the deployed architecture unchanged and alters only the training loss and data weighting. That experiment has low integration risk, zero runtime overhead if successful, and directly tests whether evaluation accuracy and competitive decision quality can be decoupled.

## Competitive baseline and LOBE audit

I could not independently inspect the private LOBE repository in this research environment. Public web search did not expose the requested `research1.md`, `quantum.md`, `quantumideas2.md`, `quantumideas3`, `e18.md`, or `research/stockfish-e000` branch, and no authenticated GitHub connector is available to me here. Consequently, the repository-specific observations supplied in the research brief remain **prior audit context rather than independently verified findings**. I do not treat E017, E018, E020, E025, E047, E048 or N002–N004 as newly verified results.

On that prior-audit basis, LOBE's most concrete evidence remains narrow. E020's 384/384 quiet-pawn ordering bonuses reportedly produced a small positive match estimate but not decisive evidence. E018 reportedly changed the CF001 root decision from Qg6 to Re2 and improved the external reference score at depths 26 and 28 by 363 and 389 centipawns respectively, while the fresh 24-root/48-pair holdout changed no final decisions. Those results are best interpreted as evidence that **search-control interventions can matter dramatically on individual failures while failing to generalize**. The scientific consequence is that LOBE should move from hand-triggered interventions toward calibrated predictors of intervention value.

The public baseline is exceptionally demanding. Stockfish 19's release notes state gains of up to 44 Elo over Stockfish 18 under its own testing conditions. Its current NNUE lineage uses sparse, incrementally updated features, integer-domain inference, threat inputs, pawn-pair features, position-dependent layer stacks, and quantization-aware training. The official NNUE documentation explicitly identifies sparse inputs, minimal feature changes between positions, and low-precision integer arithmetic as the three defining design principles; it notes input densities on the order of 0.1% and targets millions of evaluations per second per thread. citeturn728489view0turn820789view1

Stockfish development after version 19 is already pursuing conditional computation. SFNNv18 expanded from eight to 32 layer stacks and conditioned feature blocks on queen presence; SFNNv19 added a third block for rook-and-queen-free positions; SFNNv20 further conditions layer-stack routing on pawn layout and whether each side has multiple non-pawn officers. This is directly relevant to LOBE's proposed "adaptive evaluation" research: upstream Stockfish already has coarse conditional specialization, so LOBE must beat **current conditional routing**, not a single monolithic NNUE baseline. citeturn575435view0

Leela Chess Zero occupies a different point in the design space. Its engine is neural-network-centered and supports CPU and accelerator backends including CUDA, ROCm, ONNX Runtime, Metal and experimental SYCL. By 2026 its development branch included DAG-search improvements, fused multihead attention support, multihead neural architectures and batching/back-end refinements. This makes Lc0 useful as a heterogeneous teacher because its errors and inductive biases differ from alpha-beta NNUE engines. citeturn381082search6turn381082search7

Berserk is a CPU alpha-beta engine with PVS, quiescence search, transposition tables, aspiration windows, null move, ProbCut, LMR, singular extensions and NNUE. Its public documentation describes a `2 × (12288 → 512) → 1` NNUE with mirrored king buckets, illustrating how strong non-Stockfish engines still converge on sparse incremental evaluation plus aggressive selective search. citeturn283723search0turn820789view3

Obsidian similarly combines alpha-beta search with NNUE, trains on Lc0-derived data, supports native PGO and SIMD-targeted builds, and has continued to obtain much of its reported version-to-version strength from network and search improvements together rather than from either alone. Its October 2026 v14 release reported thousands of paired games and pentanomial statistics for both short and longer controls, which is closer to the standard of evidence LOBE should emulate than a few dozen root tests. citeturn283723search3turn283723search4

Ethereal also uses alpha-beta plus neural evaluation and relies on OpenBench for large-scale testing. Its source illustrates an older but instructive mixed-precision NNUE implementation using integer input/early layers and floating-point later stages, with accumulator refresh/update paths determined by whether incremental reconstruction is possible. citeturn283723search6turn283723search7

The competitive opening for LOBE is therefore not "use NNUE," "use threat features," "use low-rank matrices," or "use conditional evaluation" in isolation. All have substantial prior art. The differentiated target should be **decision-aware evaluation plus learned search reliability**, with any relational model required to demonstrate additional predictive value after conditioning on Stockfish's existing threat, pawn-pair, material, search-history and correction-history signals.

## Decision-aware NNUE

NNUE's fundamental computational advantage comes from sparsity and incremental updates. For an input layer

\[
a=b+\sum_{i\in A(x)} W_i,
\]

where \(A(x)\) is the small set of active binary features, a move changes only a small set \(\Delta A\), so an accumulator can be updated by adding newly active feature vectors and subtracting deactivated ones. The official Stockfish NNUE documentation gives the same principle and notes that an ordinary chess move changes very few feature indices. citeturn820789view1turn445101view0

The LOBE opportunity is to improve the **training target** before changing the runtime architecture. Standard value training implicitly weights every position by some combination of evaluation/result error. Competitive search does not care equally about every such error. A 30-centipawn error that never changes move ordering is usually less important than a 10-centipawn error that reverses two root siblings.

A useful training objective is therefore

\[
\mathcal L =
\lambda_v L_{\text{value}}
+\lambda_w L_{\text{WDL}}
+\lambda_r L_{\text{rank}}
+\lambda_d L_{\text{decision}}
+\lambda_u L_{\text{uncertainty}}
+\lambda_c L_{\text{calibration}}.
\]

`Value` measures teacher-score regression, `WDL` measures game-outcome calibration, `rank` measures relative ordering of sibling positions, `decision` weights mistakes by their effect on root choice, `uncertainty` predicts disagreement or instability, and `calibration` penalizes systematic mismatch between predicted and observed error frequencies. This is a proposed LOBE formulation rather than an established Stockfish objective.

The most important addition is a **pairwise sibling-ranking loss**. For sibling positions \(i,j\) with teacher values \(t_i>t_j\), define

\[
L_{\text{rank}}
=
\log\left(1+\exp[-y_{ij}(s_i-s_j)/\tau]\right),
\qquad
y_{ij}=\operatorname{sign}(t_i-t_j).
\]

This directly penalizes inversions even when absolute score errors are small. It is analogous in spirit to ranking objectives widely used outside chess, while the distillation component follows the general principle that a compact model can learn from the soft outputs of a stronger or ensemble teacher. citeturn279645academia5

Decision weighting should use a bounded regret label rather than raw centipawn differences. Let \(m^*\) be the teacher's preferred root move and \(\hat m\) the student's preferred move:

\[
r = \operatorname{clip}
\left(
V_T(m^*)-V_T(\hat m),0,r_{\max}
\right).
\]

Then weight the relevant training samples by

\[
w_r = 1+\alpha g(r),
\]

where \(g\) may be logarithmic or saturating. Saturation is essential because raw tactical outliers would otherwise dominate batches.

Teacher acceptance also needs bounds awareness. Alpha-beta outputs can represent exact values, lower bounds or upper bounds. Pairwise labels should be created only when the intervals imply an ordering. If child \(A\) has interval \([l_A,u_A]\) and child \(B\) has \([l_B,u_B]\), a strict ordering is justified only if \(l_A>u_B\) or \(l_B>u_A\). Ambiguous overlapping intervals should not be converted into artificial hard ranking labels.

A heterogeneous teacher ensemble is promising because Stockfish 19 itself reports rescoring training positions with a strong Leela network; this demonstrates that cross-architecture supervision is already viable in elite engine development. LOBE should test Stockfish-depth labels, Lc0 value/policy labels and exact tablebase labels separately before mixing them, because each has different calibration and search semantics. citeturn728489view0

A minimal PyTorch formulation could be:

```python
def lobe_loss(student_cp, teacher_cp,
              student_wdl, teacher_wdl,
              pair_a, pair_b, pair_sign,
              regret_weight,
              aux_uncertainty=None,
              observed_abs_error=None):

    value = torch.nn.functional.smooth_l1_loss(
        student_cp, teacher_cp, reduction="none"
    )

    wdl = torch.nn.functional.kl_div(
        torch.log_softmax(student_wdl, dim=-1),
        torch.softmax(teacher_wdl, dim=-1),
        reduction="none"
    ).sum(-1)

    margin = pair_sign * (student_cp[pair_a] - student_cp[pair_b])
    ranking = torch.nn.functional.softplus(-margin / 32.0)

    total = (regret_weight * (value + 0.25 * wdl)).mean()
    total = total + 0.25 * ranking.mean()

    if aux_uncertainty is not None:
        target = torch.log1p(observed_abs_error.detach())
        total = total + 0.05 * torch.nn.functional.smooth_l1_loss(
            aux_uncertainty, target
        )

    return total
```

The uncertainty head should initially be **training-only**. Multitask auxiliary learning can improve shared representations while the auxiliary head is discarded before export, giving the cleanest possible test of the hypothesis: can search-risk information reshape the same deployed NNUE weights? Knowledge distillation provides precedent for transferring richer teacher information into a smaller inference model without retaining the full teacher at runtime. citeturn279645academia5

Quantization must be included during training rather than treated as an afterthought. Stockfish 19 explicitly introduced QAT, and integer-only inference research more generally shows that quantization-aware optimization can preserve much of floating-point accuracy while enabling efficient integer arithmetic. citeturn728489view0turn279645search0

The first ablation matrix should keep architecture, dataset split, optimizer schedule and export quantization fixed. Compare value-only, value+WDL, value+ranking, value+regret weighting, value+training-only uncertainty, and the full combined objective. **Advance** only if at least one modified loss improves independent sibling ranking and fixed-node match performance without materially degrading NPS or calibration. **Revise** if offline ranking improves but match strength does not. **Reject** if gains disappear on opening-family holdouts or require runtime architectural changes.

## Compression and information density

Information theory suggests the right conceptual framing but does not by itself provide an engine architecture. Shannon's communication framework formalized entropy and redundancy; rate-distortion theory asks how much representational rate is necessary for a chosen distortion tolerance. The Information Bottleneck later formulated the related problem of compressing \(X\) while preserving information about a relevant variable \(Y\). citeturn720916search0turn720916academia7

For LOBE, \(Y\) should not merely be "teacher centipawn score." A better relevant variable is a vector of chess consequences:

\[
Y =
(V,\operatorname{WDL},
\operatorname{rank},
\operatorname{root\ choice},
\operatorname{tactical\ failure}).
\]

Then a conceptual objective becomes

\[
\min_Z I(X;Z)
-\beta I(Z;Y),
\]

with explicit engineering penalties added for deployment cost:

\[
J =
D_{\text{decision}}
+\lambda_p P
+\lambda_b B_{\text{runtime}}
+\lambda_m M_{\text{traffic}}
+\lambda_t T_{\text{eval}}.
\]

Here \(D_{\text{decision}}\) is decision distortion, \(P\) parameter count, \(B_{\text{runtime}}\) resident bytes, \(M_{\text{traffic}}\) measured memory movement and \(T_{\text{eval}}\) wall-clock evaluation time. This is an engineering objective inspired by information-bottleneck and rate-distortion ideas, not a theorem about chess. citeturn720916academia7turn720916search3

Compression candidates should be judged by hardware behavior. Deep Compression demonstrated pruning, trained quantization and Huffman coding as a powerful storage pipeline and also showed that fitting models into faster memory can produce runtime benefits; integer-only quantization work likewise emphasizes that real speedups depend on how reduced precision maps to actual hardware instructions. citeturn279645academia6turn279645search0

For NNUE specifically, unstructured pruning is suspicious because sparse first-layer access is already highly structured: each active feature fetches a contiguous feature vector. Turning those vectors internally sparse can replace vectorized loads and adds with masks, indices and scattered accesses. A candidate compression therefore needs three measurements separately: network-file bytes, resident bytes and bytes read/write per evaluated node.

Low-rank compression deserves testing primarily on **dense later layers or relational side channels**, not blindly on the feature transformer. If a matrix \(W\in\mathbb R^{m\times n}\) is replaced by \(AB\) with rank \(r\), parameter count falls from \(mn\) to \(r(m+n)\), but inference changes from one optimized matrix-vector operation to two. It is beneficial only when \(r\) is sufficiently small and the extra intermediate vector does not destroy locality. Tensor-train methods similarly offer large representational savings when a weight tensor admits suitable low-rank unfoldings, but that structural assumption must be demonstrated rather than assumed. citeturn279645search1

Vector or product quantization could compress related feature vectors by replacing full vectors with codebook indices, but this is a classic example where **disk compression may fight runtime speed**. Each accumulator update would require codebook lookups or reconstruction unless the code vectors are designed for direct SIMD accumulation. Therefore the primary metric should be cycles per incremental feature addition, not model compression ratio.

Weight sharing is more plausible if applied at the feature-design level. Stockfish's own architectural history shows increasing use of structured feature families—threat features, pawn-pair features and conditionally selected stacks—rather than arbitrary dense overparameterization. citeturn575435view0

A useful empirical redundancy test is to compute the singular spectrum and pairwise covariance of trained feature-transformer vectors **weighted by actual feature activation frequency**. An unweighted SVD can overemphasize rare features. Let \(p_i\) be activation probability for feature \(i\), and let embedding \(e_i\in\mathbb R^d\). Compute

\[
C=\sum_i p_i(e_i-\mu)(e_i-\mu)^T.
\]

If most weighted variance lies in a small subspace, low-rank or shared-dictionary compression becomes plausible. If the spectrum is flat, aggressive factorization is unlikely to help.

Compression experiments should compare a compressed large network against a directly trained small network with the same resident bytes and the same measured evaluation latency. This matters because compression papers often compare against an uncompressed parent rather than asking whether a simpler architecture would have been superior at the same runtime budget. citeturn279645academia6turn279645search0

## Harmonic and relational mathematics

The strongest argument for relational models is not "chess is harmonic." It is that many chess concepts are explicitly pairwise or higher-order: attack-defense relations, pins, batteries, pawn support, overloaded defenders, discovered attacks and king-zone cooperation. Stockfish's recent addition of threat and pawn-pair features is direct empirical evidence that relational information can matter in NNUE. citeturn728489view0turn575435view0

A general second-order model is

\[
f(x)=b+w^Tx+x^TQx.
\]

If \(Q\) is symmetric and rank \(r\),

\[
Q=U\Lambda U^T,
\]

then

\[
x^TQx
=
\sum_{k=1}^r
\lambda_k(u_k^Tx)^2.
\]

If \(Q\) is indefinite, negative eigenvalues are valid and represent suppressive interactions. There is no requirement that the interaction energy be positive. This matters because chess relationships are often antagonistic: a defender can suppress an attack, a blocked pawn can negate mobility, and an exchange can destroy a previously favorable interaction.

Factorization Machines use essentially the same low-rank principle to model pairwise feature interactions efficiently in sparse domains. Their established prior art means LOBE should present ISA as a specialized incremental factorization architecture rather than as novel spectral theory. citeturn720916search2

Graph spectral methods are mathematically relevant when the graph structure itself carries useful inductive bias. Graph signal processing generalizes Fourier concepts using eigenvectors of graph operators such as the Laplacian, giving a notion of graph frequency on irregular domains. citeturn145435search7

A chess graph could use pieces and/or squares as vertices and legal attack, defense, x-ray, adjacency or pawn-support relationships as typed edges. However, recomputing an eigendecomposition of a dynamic chess graph at every node would be absurdly expensive. If graph ideas are used, LOBE should either employ fixed board operators, locally updated relational statistics, precomputed basis transforms, or train a compact model offline and compile its result into incremental features.

Walsh–Hadamard transforms are potentially attractive because they use additions/subtractions and can be implemented without general multiplication, but they are only useful if the chosen binary basis aligns with meaningful board structure. A transform that merely rotates feature coordinates cannot increase representational information; it helps only through sparsification, regularization, locality or easier downstream interaction modeling.

Group-equivariant networks provide a rigorous baseline for symmetry arguments. They exploit known transformation groups through weight sharing and can reduce sample complexity where the symmetry is genuine. citeturn145435search0

Chess symmetry is conditional. Horizontal reflection is broadly compatible with ordinary chess geometry if castling semantics and feature indexing are transformed consistently. Color reversal requires rank inversion plus color exchange and changes pawn direction. Rotations that map pawns forward to sideways are not valid symmetries. Castling rights, en-passant state, side to move and the fifty-move counter are part of game state and can break equivalence even when piece placement looks geometrically symmetric.

Complex-valued models deserve a direct algebraic check. For

\[
\psi_i=a_ie^{i\theta_i},
\]

\[
\left|\sum_i\psi_i\right|^2
=
\sum_i a_i^2
+
2\sum_{i<j}a_ia_j\cos(\theta_i-\theta_j).
\]

For fixed or learned phases, this is a real quadratic interaction function. Thus a complex-amplitude formulation may be a convenient parameterization, but it does not automatically provide greater expressive power than a suitably parameterized real bilinear model. Any claimed benefit must therefore come from regularization, parameter sharing, optimization geometry or computational implementation—not from the word "quantum."

The correct experiment is matched-cost: unary NNUE baseline, explicit sparse pair features, low-rank factorization, fixed transform plus linear layer, graph-derived hand features, and complex-valued formulation, all constrained to equal parameter bytes and measured evaluation latency. The proposal survives only if the structured model improves decision-oriented holdouts and match strength after those controls.

## Incremental Spectral Accumulation

ISA is mathematically straightforward. Let \(x\in\{0,1\}^n\) be a sparse feature vector and let the relational term be

\[
R(x)=x^TQx,
\qquad
Q=U\Lambda U^T,
\]

where \(U\in\mathbb R^{n\times r}\). Define

\[
z=U^Tx.
\]

Then

\[
R(x)=z^T\Lambda z.
\]

For a move that changes feature vector by \(\Delta x\),

\[
z' = z+U^T\Delta x.
\]

If only \(k\) features change, the update requires approximately \(kr\) signed coefficient additions rather than recomputing \(nr\) operations. This is the same incremental principle that gives NNUE its strength: maintain an expensive projection and update it from a small change set. NNUE's official documentation explicitly makes this sparse-update strategy central to the architecture. citeturn820789view1

However, conventional NNUE already maintains a high-dimensional learned linear projection:

\[
a=W^Tx+b.
\]

ISA therefore earns its cost only if the nonlinear readout

\[
\sum_j\lambda_jz_j^2
\]

captures useful pairwise structure more cheaply than the nonlinear combinations already available in NNUE's downstream layers. This is the critical falsification question.

Complexity can be summarized as follows:

| Representation | Refresh | Incremental update | Readout | Persistent state |
|---|---:|---:|---:|---:|
| Dense quadratic | \(O(n^2)\) | potentially \(O(n)\) | included | \(O(n^2)\) weights |
| Sparse explicit pairs | \(O(s^2)\) | topology-dependent | included | feature-pair weights |
| Factorized quadratic | \(O(sr)\) | \(O(kr)\) | \(O(r)\) | \(O(nr)\) |
| Ordinary NNUE accumulator | \(O(sd)\) | \(O(kd)\) | architecture-dependent | \(O(d)\) accumulator |
| ISA alongside NNUE | \(O(sr)\) extra | \(O(kr)\) extra | \(O(r)\) extra | \(O(r)\) extra |

Here \(n\) is total feature count, \(s\) active features, \(k\) changed features, \(r\) ISA rank and \(d\) ordinary accumulator width. The comparison shows why ISA is not automatically efficient: if \(r\) is comparable with \(d\), it may simply duplicate accumulator work.

There is also a self-interaction issue. Expanding a low-rank pair model gives diagonal terms \(Q_{ii}x_i^2\). Because binary features satisfy \(x_i^2=x_i\), those terms are unary and can be absorbed into the linear term. If LOBE intends to model only interactions \(i\ne j\), it should subtract the diagonal contribution:

\[
R_{\text{pair}}
=
z^T\Lambda z
-
\sum_i x_i Q_{ii}.
\]

Factorization-machine formulations commonly exploit exactly this algebraic simplification. citeturn720916search2

Quantization should use explicit scale bookkeeping. Let

\[
U_q=\operatorname{round}(S_U U),
\qquad
z_q=\sum_{i\in A}U_{q,i}.
\]

If \(|U_{q,ij}|\le q_{\max}\) and at most \(s_{\max}\) features are active,

\[
|z_{q,j}|\le s_{\max}q_{\max}.
\]

Then the square satisfies

\[
z_{q,j}^2\le s_{\max}^2q_{\max}^2,
\]

and the weighted sum must fit the chosen accumulator width. This bound should be proven for the actual feature family before choosing `int16_t` or `int32_t`.

A minimal integer prototype is:

```cpp
template<int R>
struct ISAAccumulator {
    std::array<int32_t, R> z{};

    void add_feature(const int16_t* u) {
        for (int j = 0; j < R; ++j)
            z[j] += u[j];
    }

    void remove_feature(const int16_t* u) {
        for (int j = 0; j < R; ++j)
            z[j] -= u[j];
    }

    int64_t evaluate(const int16_t* lambda) const {
        int64_t sum = 0;
        for (int j = 0; j < R; ++j)
            sum += int64_t(lambda[j]) * z[j] * z[j];
        return sum;
    }
};
```

A practical version would require SIMD blocking, scale shifts, saturation policy, perspective handling and efficient state rollback. Copying the entire ISA accumulator at each ply may be more expensive than storing feature deltas, so make/unmake design must be benchmarked rather than inferred.

The most promising ISA variant is **shared-projection ISA**. Rather than introduce a second \(U^Tx\), train a quadratic or product readout over selected dimensions of the existing NNUE accumulator:

\[
R(a)=\sum_j \lambda_j\,\phi(a_j)^2
\]

or paired products

\[
R(a)=\sum_j \lambda_j
\phi(a_{2j})\phi(a_{2j+1}).
\]

Stockfish's NNUE documentation already discusses product pooling as a capacity-enhancing operation, so an ISA-like benefit may be obtainable without a second feature-transformer memory stream. That makes shared-accumulator product/square features the strongest classical baseline against which standalone ISA should be tested. citeturn445101view0

**ISA advance criterion:** at matched wall-clock throughput, relational holdout loss and fixed-node match score both improve, with no more than a small single-digit percentage NPS penalty. **Revise:** offline relational accuracy improves but NPS eliminates match gain. **Reject:** shared-accumulator product pooling equals or exceeds ISA, or standalone ISA increases feature-update bandwidth enough to reduce strength at equal time.

## Search-tree geometry and tactical prediction

Search produces information beyond the final score. Alpha-beta engines expose depth-by-depth best-move changes, aspiration failures, lower/upper bounds, transposition-table cutoffs, node counts, reduction depths and fail-high/fail-low events. Berserk's public search architecture and Stockfish's own development history show that modern CPU engines already combine many highly tuned selective mechanisms—LMR, null-move pruning, ProbCut, aspiration windows, singular extensions, history heuristics and transposition information. Any LOBE search-state model must therefore show incremental information beyond these existing mechanisms. citeturn283723search0turn820789view3

Define a root candidate \(i\) at iteration \(d\) with telemetry vector

\[
h_i(d)=
[
v_i(d),
\Delta v_i(d),
\Delta^2 v_i(d),
r_i(d),
N_i(d),
B_i(d),
F_i(d),
T_i(d)
],
\]

where \(v\) is score, \(r\) candidate rank, \(N\) searched nodes, \(B\) bound type, \(F\) fail-high/low counts and \(T\) transposition statistics. The target should not be "future score" alone. A stronger target is

\[
Y_i =
\Pr(
\text{additional search changes the final root decision}
\mid h_i
).
\]

That directly connects telemetry to computational value.

A naïve entropy

\[
p_i=\frac{e^{v_i/\tau}}{\sum_j e^{v_j/\tau}},
\qquad
H=-\sum_i p_i\log p_i
\]

can be useful descriptively, but \(p_i\) is **not** a calibrated probability distribution merely because a softmax was applied to centipawn scores. Bound values, mate scores and incompletely searched moves make this especially problematic. Entropy should therefore be treated as a feature, not as a probabilistic truth.

A safer candidate-instability feature set includes normalized score gap, best-move change count over the last \(k\) iterations, score first and second differences, fraction of candidate moves with exact rather than bounded values, aspiration-window failure count, root node-share concentration, and persistence of a candidate in the top \(q\) ranks.

Change-point detection is appropriate for delayed tactical discoveries. If score increments

\[
\delta_d=v(d)-v(d-1)
\]

change from a low-variance regime to a persistent directional drift, a lightweight cumulative statistic can flag instability. This need not use a neural model. A quantized logistic regressor or shallow decision tree is preferable initially because runtime overhead must be nearly negligible.

The intervention study must be **causal and matched-budget**. For each flagged position, run two searches from an identical state: baseline search and intervention search. The intervention could reduce LMR for one candidate, extend one candidate, allocate an explicit verification node budget, or reorder a displaced move. But the total root node count must remain fixed for the primary experiment. Extra nodes consumed by the flagged candidate must be removed elsewhere. Otherwise the experiment tests "more search" rather than "better allocation."

The primary offline outcome is decision regret:

\[
R =
V_{\text{deep}}(m^*)
-
V_{\text{deep}}(m_{\text{chosen}}),
\]

where the deep referee must be generated independently of the intervention policy. Secondary outcomes are rate of changed root choice, rate of beneficial changes, rate of harmful changes, nodes diverted and wall-clock overhead.

The E018 pattern supplied in the prior audit makes harmful interventions especially important. A mechanism that saves one dramatic tactical failure but perturbs many correct decisions can be net negative. Therefore define intervention utility as

\[
U =
\Delta R
-
\lambda_n C_{\text{nodes}}
-
\lambda_t C_{\text{time}},
\]

and report the full distribution, not just average centipawn improvement.

The search-failure taxonomy should be encoded into labels only after sufficient forensic evidence. Candidate discovery failure means the eventual strong move was never competitive early enough. Ordering failure means it existed but received too little early search. Reduction failure means it was searched but excessively reduced. Pruning failure means the branch was eliminated before sufficient evidence. Evaluation failure means even a sufficiently searched leaf remained mis-scored. Defensive-resource failure is a special case worth tracking separately because quiet defensive moves tend to have different search signatures.

The runtime model should begin with fewer than roughly two dozen integer features and a linear or tiny tree ensemble. The important test is not AUC alone. A predictor with excellent offline discrimination can still weaken the engine if it fires too often or if interventions have poor opportunity-cost behavior.

## Validation program and research roadmap

LOBE should freeze two baselines: the user-specified Stockfish 19 release commit `edb0d9db6731067ec50ce619ff372b463bc4dd5d` for reproducibility, and a second **current-development baseline** pinned to a specific upstream commit contemporary with each experiment. Stockfish's current architecture has advanced beyond SFNNv16 to SFNNv20, so comparing only against the September release is insufficient for novelty claims. citeturn728489view0turn575435view0

Fishtest is the appropriate methodological reference. Its infrastructure compiles paired engine versions, runs controlled games, collects WDL and pentanomial outcomes, and uses sequential statistical testing. Its current documentation explicitly describes pentanomial models and SPRT-based stopping, while Stockfish's own contributor workflow recommends STC screening followed by LTC validation for standard patches. citeturn547350search5turn547350search7turn547350search8

Every LOBE experiment should have both fixed-node and equal-wall-clock phases. Fixed-node testing isolates decision efficiency; equal-time testing captures real performance penalties from slower evaluation, cache misses and instrumentation. Paired reversed-color openings should be used, and Fishtest-style pentanomial statistics should be retained rather than reducing everything to independent W/D/L counts. citeturn547350search1turn547350search6

Training sets must be partitioned by **opening family or game lineage**, not merely by random positions, because adjacent positions from the same games are heavily correlated. Teacher labels, calibration positions, tactical holdouts and final match openings should also remain separated.

A practical preregistration template for every experiment is: frozen source hashes and network hash; hardware and compiler; training-data hash; feature definition; exact runtime overhead; offline metric; fixed-node match; equal-time match; maximum tolerated NPS regression; advance/revise/reject boundaries; and a statement of what would count as evidence against the hypothesis.

The top ten experiments, in priority order, are:

1. **Decision-aware loss with unchanged deployed NNUE.** Add sibling ranking and root-regret weighting to the existing training pipeline while exporting exactly the baseline architecture.
2. **Training-only uncertainty auxiliary head.** Predict teacher disagreement or deep-vs-shallow error during training, discard the head at inference, and test whether the shared representation improves.
3. **Bounds-aware sibling-ranking dataset.** Generate only pair labels whose alpha-beta score intervals establish an unambiguous ordering.
4. **Feature-transformer redundancy audit.** Activation-weighted covariance/SVD, per-feature mutual information proxies and cache-aware compression feasibility.
5. **Shared-accumulator quadratic/product readout.** Test relational nonlinearity without a second feature transformer.
6. **Standalone ISA prototype.** Only after experiment 5 establishes that relational multiplication is useful.
7. **Search-instability telemetry dataset.** Record iterative PV changes, score derivatives, bounds, aspiration failures and TT statistics.
8. **Verification-value classifier.** Predict whether a small candidate-specific intervention changes the deep-referee decision under a fixed-node budget.
9. **Compression versus small-network Pareto test.** Compare pruning, low rank and quantization against directly trained smaller networks at equal resident memory and equal latency.
10. **Structured relational feature tournament.** Compare explicit threat/pawn/defense pairs, low-rank factors, fixed harmonic transforms and graph-derived summaries under matched parameter and time budgets.

The three strongest falsifiable hypotheses are:

\[
\boxed{\text{H1: Decision-aware training improves Elo with zero deployed inference cost.}}
\]

Reject H1 if ranking/regret improvements fail to translate into repeatable fixed-node and equal-time strength across independent opening families.

\[
\boxed{\text{H2: Search telemetry predicts the value of additional computation beyond existing heuristics.}}
\]

Reject H2 if intervention benefit disappears after controlling for baseline score gap, depth, LMR state, history values and existing search features.

\[
\boxed{\text{H3: Incrementally maintained relational interactions improve value per CPU cycle.}}
\]

Reject H3 if ordinary NNUE product pooling, explicit relational features or a slightly wider baseline provide equal or stronger match performance at the same wall-clock budget.

The **best next experiment** is H1: decision-aware NNUE training with unchanged inference architecture. Stockfish's current development demonstrates that NNUE architecture, threat/pawn relational inputs, QAT and heterogeneous Lc0 supervision are already extremely mature. A training objective that improves root decisions without adding one instruction to inference attacks a different axis: it changes which errors the model spends capacity avoiding. citeturn728489view0turn575435view0

The decision I would make for LOBE Research II is therefore to organize development in this order: **decision-aware learning → search-risk prediction → relational accumulator experiments → aggressive compression**. Harmonic and quantum-inspired models remain legitimate research branches, but they should advance only after outperforming classical real-valued, factorized and product-pooling baselines at matched computational cost.

The principal blocker in this research installment is repository verification: I could not authenticate into the private LOBE GitHub from this environment, so E017/E018/E020/E025/E047/E048/N002–N004 and E049 were not independently re-audited. No GitHub files were modified, no experiments were run, no training was launched, and no Elo claims were generated.

The broader conclusion is unusually clear. The route to a stronger LOBE is probably not a single exotic formula. It is a carefully engineered system in which **training emphasizes consequential errors, representations encode useful relationships incrementally, and search learns when computation is likely to change the decision**. Each component has plausible mathematical foundations; none should survive unless it demonstrably increases playing strength per unit resource. citeturn820789view1turn720916search2turn279645academia5