# RD-003: DISCOVERY-8, specification v2

**Status:** design only. Nothing is built or tested. Builds wait for the owner to choose between direct implementation and blind agents (§9).
**Programme:** LOBE Independent Mathematical Discovery Program (owner brief, 2026-12-04).
**Inputs:** RD-Director designs v1, the owner's deep-research review (deep-research-report (7).md), and source inspection of the baseline.
**Name:** a new generation, deliberately not OCTET, which already names a different design registry on GitHub.

## 1. Baseline and common rules

- **Baseline:** SF20-dev, the upstream development snapshot `96b1f64ec4b4bf725e6e5443fe99d14bac003f81` (2026-11-30, network `nn-cffaa7088d7d.nnue`, published bench 1473344). Call it "SF20-dev 96b1f64e" in all metadata. **It is not a Stockfish 20 release.** It is the same source and verified build pipeline as LOBE20-QUINTET.
- **Independent arms:**
  - One mechanism and one lever per arm, with no combinations in this phase.
  - Each arm is a single patch against the pristine source.
- **Three builds per arm:**
  - COMP: the competitive build.
  - OFF: must reproduce the parent bench (1473344) and fixed-node search traces exactly.
  - COUNT: identical search to COMP, plus counters printed per `go`.
- **Header:** a new, neutral `lobe_disc.h` carrying the OFF/COUNT switches and counters. It must not contain any earlier LOBE predicate.
- **Arithmetic:** integers only; existing search state, bitboards and cached values only; O(1) per node or per move. One new table at most (CALIBRATION: 32 KB).
- **Constants:**
  - Each has one pre-declared value with its reason given here.
  - No tuning on screen data, and no changes during the screen.
- **Notation:**
  - Internal score units: PawnValue = 208, KnightValue = 781, BishopValue = 825, RookValue = 1276, QueenValue = 2538.
  - Reductions: 1024 = one ply.
  - `threats_by(pt)` returns the cached attacks of the side *not* to move (`position.h:299`).
- **The value-of-information question.** Each arm states which of the brief's four quantities it targets:
  - (Q) the estimated quality of a move;
  - (V) the expected value of investigating it;
  - (C) the expected cost of investigating it;
  - (T) the importance of discovering the information now.

## 2. Build order (agreed with the deep-research review)

1. NOVELTY
2. CALIBRATION
3. DEPENDENCY
4. REDUNDANCY
5. FORESIGHT
6. SATURATION
7. OPTIONALITY
8. TOPOLOGY

This ranks how likely each arm is to add information Stockfish doesn't already encode, and how cleanly each can be isolated. It is not an Elo forecast.

## 3. The eight arms

### 3.1 NOVELTY: fresh-threat margin (T)

**Hypothesis.** When the opponent's last move creates a *new* threat (a lesser piece now attacks one of our more valuable pieces), how that threat resolves can't be read from the static eval. It must be discovered by search, so the shortcuts that trust the static eval should demand more margin.

**Variables, at node n with side to move `us`:**
- `L1 = threats_by(PAWN)`
- `L2 = L1 | threats_by(KNIGHT) | threats_by(BISHOP)`
- `L3 = L2 | threats_by(ROOK)`
- `H(n) = (pieces(us,KNIGHT,BISHOP) & L1) | (pieces(us,ROOK) & L2) | (pieces(us,QUEEN) & L3)`. This is the same structure as the move picker's `threatByLesser`.
- Store `ss->discThreat = H(n)`.
- `F = H(n) & ~(ss-2)->discThreat & ~square_bb((ss-2)->currentMove.to_sq())`. It excludes the piece we moved ourselves. F is defined only if `(ss-1)->currentMove` is a real (non-null) move and ply ≥ 2.
- `vF` = PieceValue of the most valuable piece type in F (0 if F is empty).

**Intervention.** At non-PV nodes with depth ≤ 6:
- Razoring (Step 8, `search.cpp:1005`): the threshold `alpha - 339*depth` becomes `alpha - 339*depth - vF/4`.
- Reverse futility (Step 9, `:1014-1018`): `futilityMargin += vF/4`.

**Constants.**
- Divisor 4: a knight attacked by a pawn adds about one pawn of margin, a threatened queen about three, which effectively suspends the shortcut.
- Depth ≤ 6: tactical horizon nodes, where the static eval decides most often.

**Native overlap.** These shortcuts use `improving`, `opponentWorsening` and |correction| (reverse futility only). Threats appear only in move ordering.

**COUNT:** `eligible` (shortcut evaluated), `fresh` (F not empty), `rescued` (native would have cut, treated did not).

**Cost:** a few bitboard operations per node. `threats_by` is already cached for the move picker.

**Failure modes:**
- Most fresh threats are answered trivially (the piece simply moves), so extra nodes are spent for nothing.
- NNUE already partly prices attacked pieces.

### 3.2 CALIBRATION: residual-error margins (V)

**Hypothesis.** SF20 correction history stores the signed *bias* of the static eval and uses its magnitude as a proxy for uncertainty. But a large consistent bias is predictable, not uncertain. The reliability of a static-eval shortcut should scale with the typical *residual* error left after bias correction.

**Variables:**
- A new per-worker table `res[16384]` of int16, indexed by `pawn_key & 16383`, holding the residual magnitude × 16.
- Update: at the existing correction-history update (`search.cpp:1668-1674`), under the same conditions and with depth ≥ 2:
  - `err = min(|bestValue - ss->staticEval|, 1024)`
  - `res += (16*err - res) / 8`, an exponential average with gain 1/8.
- Use: `u = res[pawn_key] / 16`.

**Intervention.** Only where native uses no uncertainty term, so nothing is double counted:
- Step 15 quiet futility (`:1239`): `futilityValue += u/2`. This prunes less where residual error is high.
- Razoring (`:1005`): threshold `- u/2`.
- Quiescence futility base (`:1795`): `futilityBase += u/4`.
- Reverse futility, LMR and singular margins keep native |correction| unchanged.

**Constants:**
- Clamp 1024: about five pawns, so mate swings don't poison the average.
- Gain 1/8: adapts within a few dozen updates.
- Weights 1/2 and 1/4: margins grow by roughly 50–150 internal units at typical residuals of 100–300, small next to the native margins of about 300–1000.

**Native overlap:** correction history (bias). Native has no magnitude statistic.

**COUNT:** `updates`, `applied` (u > 0 where it is consumed), `rescued` (native would have pruned), sum of u.

**Cost:** 32 KB per worker; one table read where it is consumed, one write at the correction update.

**Failure modes:**
- Residual tracks position complexity, which the margins may already reflect.
- The pawn-key index may be too coarse.

### 3.3 DEPENDENCY: pinned-target pressure (Q)

**Hypothesis.** A pinned piece depends on its king line, so it can't answer a threat by moving. A quiet move that attacks a pinned, more valuable piece therefore carries a consequence that neither the static eval nor SEE sees. Native ordering rewards checks and escapes, never threats created.

**Variables:**
- `P = blockers_for_king(them) & pieces(them)`, already in `StateInfo`.
- For a quiet move m of piece type `pt` (not KING) from f to t:
  - `occ' = (pieces() ^ f) | t`
  - `A = attacks_bb(pt, t, occ')` (`pawn_attacks_bb(us, t)` for pawns)
  - `dep(m) = A & P` contains a piece whose value exceeds `PieceValue[pt]`, and `see_ge(m, 0)` holds.

**Intervention:**
- Move ordering (`movepick.cpp`, quiet scoring): `value += 8192` when `dep(m)`, half the native check bonus.
- Step 15 quiet futility: `futilityValue += PieceValue[target]/4` for `dep(m)` moves.
- No exemption from move-count pruning in v1.

**Native overlap:** the check bonus, the threat-escape term and SEE pruning. None of these looks at threats created against pinned pieces.

**COUNT:** `scored` (quiet moves examined), `dep`, `rescued` (futility would have pruned).

**Cost:** one attack lookup per scored quiet, about 20 per node.

**Failure modes:**
- Many pins are harmless.
- The ordering bonus adds noise when the target is easily defended.

### 3.4 REDUNDANCY: same-origin echo (C)

**Hypothesis.** Late quiet moves of the same piece share their dominant information: what happens when its square is vacated. Once one of them fails decisively, its siblings from the same square carry less new information.

**Variables (node-local):**
- A bitboard `E`. After the reduced LMR search of a quiet, non-checking move m at moveCount ≥ 3 returns `value <= alpha - PawnValue`, add `from(m)` to E. The move must also not attack a more valuable enemy piece from t (post-move occupancy).

**Intervention.** For a later quiet, non-checking move whose from-square is in E:
- `r += 384` before the depth is quantized (Step 18).
- Excluded: the TT move, moves of a piece in H(n) (escapes differ), captures and promotions.

**Constants:**
- +384 (0.375 ply): changes depth only when it crosses an integer boundary, following the deep-research advice and LOBE's integer-boundary findings.
- Margin of one pawn: "decisive" means clearly below alpha.

**Native overlap:** history is per move across positions; nothing native correlates siblings within a node.

**COUNT:** `marks`, `applied`, `crossed` (where `(r+384)/1024 != r/1024`).

**Cost:** one bitboard per node.

**Failure modes:** knight forks and rook lifts from the same square are genuinely different moves.

### 3.5 FORESIGHT: trend-forecast aspiration (C)

**Hypothesis.** Once the odd/even depth oscillation is removed, the root score has a predictable trend. Centring and skewing the aspiration window on that trend cuts costly fail-high and fail-low re-searches.

**Variables.** Root only, pvIdx 0. The worker keeps the last three completed root scores `s[d-1..d-3]`, each with whether it was exact, and the best move of each iteration.
- Same-parity slope per ply: `tau = (s[d-1] - s[d-3]) / 2`.
- Defined only when:
  - the best move is identical at d−1 and d−3,
  - both scores are exact,
  - |s| < 1000,
  - rootDepth ≥ 6.

**Intervention** (`search.cpp:384-387`):
- `t = clamp(tau, -2*delta, 2*delta)`
- `alpha = avg + t/2 - delta - max(0,-t)/2`
- `beta = avg + t/2 + delta + max(0,t)/2`

This shifts the window by half the trend and widens it on the trend side.

**Native overlap:** native centres on `averageScore` with width from `meanSquaredScore`; it has no trend term.

**COUNT:** `iterations`, `applied`, `fail_high`, `fail_low`, root nodes per completed depth.

**Cost:** none worth measuring.

**Failure modes:**
- Trends reverse at discoveries, exactly when the window matters.
- Small benefit at fixed nodes.

### 3.6 SATURATION: evidence-weighted move-count pruning (V)

**Hypothesis.** The chance that the next quiet move raises alpha falls with both how many moves have failed and how decisively. But evidence from a shallow search is weaker than evidence from a full one. Native move-count pruning uses only the count.

**Variables (node-local):**
- For each searched quiet move that finished with `value < alpha`, add `min(alpha - value, 300) * dSearched / newDepth` to `e`.
- `dSearched` is the final depth searched: reduced depth, or newDepth after a re-search.
- `n` counts these moves.

**Intervention** (Step 15, `:1193`):
- Native `L = (3+depth*depth)/(2-improving)`.
- If n ≥ 2 and `ss->staticEval > alpha - 300`: `L' = L - L*min(e,1200)/(2*1200)`, never below L/2. Otherwise `L' = L`.

**Constants:**
- Cap 300 per move: about 1.5 pawns, so one blunder doesn't dominate.
- 1200: roughly four decisive full-depth failures reach the maximum tightening.
- Static-eval guard: in nodes that need a defensive resource, failures don't predict the next move.

**Native overlap:** move-count pruning (count only) and futility (static eval per move). Nothing native uses results already observed in the node.

**COUNT:** `nodes`, `tightened`, `skipped_extra` (quiet moves skipped only because of L').

**Failure modes:** missing a lone resource. That risk is concentrated in losing positions; the guard limits it.

### 3.7 OPTIONALITY: zugzwang-risk-conservative null move (T)

**Hypothesis.** A null move is the option to pass, and it's valid only when real options exist. Where options are scarce, the null move should be verified rather than trusted. This version is deliberately conservative only, with no added aggression, because false null cutoffs are catastrophic.

**Variables:**
- `push = shift<Up>(pieces(us,PAWN)) & ~pieces()`
- `Z = 2*(npm(us) <= BishopValue) + (npm(us) <= RookValue) + (push == 0)`

**Intervention** (Step 10, `:1024-1060`). When Z ≥ 2:
- `R -= 1`.
- If the null search fails high, run the native verification search regardless of depth. Native verifies only at high depth or when `nmpMinPly` is set.

**Native overlap:**
- The `non_pawn_material(us)` gate.
- Verification at high depth.
- `priorNMPFailHigh`.
- The near-miss null-move reduction of 2026-11-30.

**COUNT:** `nmp`, `risk`, `verified`, `refuted` (verification failed: a false cutoff avoided).

**Failure modes:** zugzwang is rare, so expect close to 0 Elo. Its value is robustness in endgames.

### 3.8 TOPOLOGY: symmetry-conditioned mirror prior (Q)

**Hypothesis.** Chess is symmetric when the colours are flipped. In near-symmetric pawn structures, a move pattern learned by one colour is weak evidence for the mirrored pattern. It is borrowed only while our own evidence is thin, and fades as evidence accumulates (shrinkage toward a structured prior).

**Variables:**
- Once per node: `sym = popcount(pieces(WHITE,PAWN) & bswap64(pieces(BLACK,PAWN)))`, and require `2*sym >= popcount(pieces(PAWN))`, so at least half the pawns are mirrored.
- For a quiet m: `mirror(m)` = the same move with from and to flipped rank-wise (`^56`).

**Intervention** (quiet scoring). If the node qualifies and `|mainHistory[us][m]| < 2000`:
- `value += mainHistory[~us][mirror(m)]`. This is half the weight of own history, which enters native scoring as 2×.

**Native overlap:** none. No history is ever shared across colours.

**COUNT:** `nodes_sym`, `boosted`.

**Failure modes:** mirrored information may be noise. This is the weakest premise of the eight, so it is built last.

## 4. Expected interactions (for the later integration phase)

- **NOVELTY, CALIBRATION and DEPENDENCY** all adjust how far shallow static information is trusted. If more than one passes, test them as a small factorial, never additively.
- **REDUNDANCY and SATURATION** both prune more on evidence gathered in the node. If both pass, cap the total extra pruning.
- **FORESIGHT** (root) and **OPTIONALITY** (null move) are nearly orthogonal to the rest.
- **TOPOLOGY** interacts with every history-based mechanism.

## 5. Verification (lightweight, per the owner's rules)

Run with the QUINTET pipeline (`build.py`, `activation_audit.py`):
- perft4.
- Patch apply, reverse and re-apply.
- OFF bench = 1473344, with OFF traces identical to the parent at 100K and 1M nodes.
- COUNT = COMP.
- Each arm fires on the 376 diagnostic positions at both budgets, and its COMP trace differs from OFF.
- FORESIGHT is checked by its root counters, since bench depth may not exercise every path.

Descriptive only, not a gate: nodes needed to reach depth 14 on the 376 positions for REDUNDANCY, SATURATION, FORESIGHT and OPTIONALITY.

No placebos, referee-regret studies or extra diagnostic gates before the first screen. This follows the brief ("do not require extensive diagnostic experiments before the initial competitive screening") and the owner's scope rule.

## 6. Screen

- **Design:** each arm against the SF20-dev parent, 700 colour-reversed pairs, 100K nodes per move, 1 thread, 32 MB hash, competition draw rules, 300-ply cap.
- **Total:** 8 × 1,400 = **11,200 games**.
- **Openings:** frozen `arena-openings-v1.epd`, records **14001–14700**. This block is disjoint from the SF19 Arena block (from record 1) and from QUINTET (12501–13200). All arms share the same 700 openings.
- **Runner:** the QUINTET runner and scoreboard, refreshing every 10 games, with its own folder and plan.
- **Decision per arm** (three-stage pipeline, owner decision 2026-12-04, RD-002 §10). This screen is Stage 1.
  - **Archive** only if the 95% upper bound is below 0, or the arm fails its mechanical or activation checks.
  - **Every other arm is eligible for Stage 2:** 500K–1M nodes per move, about 20,000 games, 2–4 finalists across programmes, cloud, separate approval.
  - **Finalist choice:** shrunken estimate (prior mean 0, SD 2 Elo; SD 5 also reported) plus mechanism plausibility, favouring likely positive scalers. Among DISCOVERY-8 those are NOVELTY, CALIBRATION and FORESIGHT (OPTIONALITY is depth-sensitive but expected to be close to 0 Elo).
  - **Stage 3:** real time controls for Stage 2 passers.
- **Multiplicity:** with 8 arms, the chance that at least one passes by luck when all are null is about 18%. That is why confirmation is mandatory.
- **Negative results** are kept.

## 7. Cost estimates

| Item | Estimate |
|---|---|
| Implementation | 8 patches of about 20–80 lines each, plus `lobe_disc.h` |
| Builds, gates and audit | about 40–60 min machine time (25 builds) |
| Screen, local, 12 workers | about 9–11 h, after QUINTET finishes |
| Screen, cloud G8 96x48 | about 2–2.5 h, roughly $4–5 (needs approval) |
| Confirmation of any passer | thousands of games per arm (separate approval) |

## 8. Pre-declared deviations from the v1 designs

| Arm | v1 | v2 (reason) |
|---|---|---|
| NOVELTY | skip the shortcuts | margin by threatened value, depth ≤ 6 (less overspend) |
| UNCERTAINTY | \|correction\| in three places | CALIBRATION: residual magnitude (bias is not uncertainty) |
| DEPENDENCY | ordering + futility + LMP exemption | no LMP exemption; post-move attacks (clean attribution) |
| REDUNDANCY | +1 ply | +0.375 ply; threat-creating moves excluded (boundary-aware) |
| FORESIGHT | trend centre | stable best move, exact scores, skewed width |
| SATURATION | raw alpha − bestValue gap | depth-weighted evidence, defensive guard |
| OPTIONALITY | more aggression at high options | conservative only (catastrophic false cutoffs) |
| TOPOLOGY | always mirror | only in symmetric structures with thin own evidence |

## 9a. Prior art (owner's deep-research report 8, 2026-12-04)

**Search.** Stockfish GitHub, fishtest-linked commits, TalkChess and the Chess Programming Wiki were searched for all eight arms, plus DISSENT, ANCHOR, DEFER and REBOUND.

**Result.** None is a known fishtest failure, and none is native in its exact form.

**Per arm:**
- **NOVELTY, REDUNDANCY, TOPOLOGY, SATURATION, DEPENDENCY, FORESIGHT:** no public record. Near-variants:
  - historical threat-aware pruning exemptions (NOVELTY);
  - the move picker's escape and check bonuses (DEPENDENCY);
  - a 2026 contributor note on odd/even score oscillation, which supports the FORESIGHT premise.
- **CALIBRATION:** the v1 form (|correction| in three margins) has no record. The v2 residual-magnitude form goes beyond anything reported.
- **OPTIONALITY:** the broader family (zugzwang verification) is inconclusive historically. Hyatt's verified-null experiments in Crafty didn't help there. It stays last but one.

**Related to the QUINTET arms:**
- **DISSENT:** in 2015 Stockfish deliberately removed a separate `history < 0` LMR condition in favour of the summed history (commit 8fd34d77, passed STC and LTC). DISSENT's sign-disagreement trigger must therefore carry information beyond the sum. Counter-Move History Continuity (8b6d8def, 2026-03-07, passed) shows that cross-context consistency can matter, but at history-update time.
- **ANCHOR:** its closest cousin, `likelyFailLow` (76daa88c, 2021-02-11), used the opposite condition (a TT upper bound at sufficient depth) and is no longer in the source.

**Limit of the search.** Web indexing finds passed patches (they become commits) far better than failed fishtest runs or Discord threads. "No record" means none was found, not proof the idea was never tried.

The commit claims above were checked against the local Stockfish git history.

## 9. Owner decisions pending

1. **Implementation route:**
   - **A. Direct:** the Director implements this spec.
   - **B. Blind agents:** eight independent agents design from the brief without this document. It stays sealed as a benchmark, and convergence counts as evidence.
2. **When to screen:** locally after QUINTET, or on the cloud once the support ticket clears (paid; needs approval).
