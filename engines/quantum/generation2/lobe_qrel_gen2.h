// SPDX-License-Identifier: GPL-3.0-or-later
#ifndef LOBE_QREL_GEN2_H_INCLUDED
#define LOBE_QREL_GEN2_H_INCLUDED

namespace Stockfish::QrelGen2 {

// Frozen initial ordering-unit coefficients, not centipawns.
enum class Geometry { Pawn, Bishop, Rook };
constexpr int bounded(int x) noexcept {
    return x < -512 ? -512 : x > 512 ? 512 : x;
}
constexpr int geometry(Geometry piece, int targets, bool support, bool risk) noexcept {
    const int n = targets < 0 ? 0 : targets > 2 ? 2 : targets;
    const int threat = piece == Geometry::Rook ? 128 : 96;
    const int exposure = piece == Geometry::Pawn ? 64 : 96;
    const int synergy = piece == Geometry::Pawn ? 96 : 64;
    return threat * n + 32 * int(support) - exposure * int(risk)
         + synergy * int(n > 0 && support) - 128 * int(n > 0 && risk);
}
constexpr int cooperation(int targets) noexcept {
    return 96 * int(targets > 0) + 64 * int(targets > 1);
}
// Preserve original score unless a constructive opportunity warrants a
// risk check. No positive credit for an unsafe exchange or pinned knight.
// Bound only the added correction, not the original QREL delta.
constexpr int coherence_correction(int original, int coordination,
                                   bool unsafe) noexcept {
    const int combined = original + coordination;
    const int gated = unsafe && combined > 0 ? 0 : combined;
    return bounded(gated - original);
}
// Cheap history proxy: not an all-candidate rank comparison.
constexpr bool disagreement(int relation, int history, bool pawnRisk) noexcept {
    return relation >= 192 && history <= -1024 && !pawnRisk;
}
constexpr int relieved_depth(int actual, int nominal, bool eligible,
                             bool spent) noexcept {
    return eligible && !spent && actual < nominal ? actual + 1 : actual;
}
}
#endif
