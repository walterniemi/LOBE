// SPDX-License-Identifier: GPL-3.0-or-later
#ifndef LOBE_FLOW_GEN3_H_INCLUDED
#define LOBE_FLOW_GEN3_H_INCLUDED

namespace Stockfish::FlowGen3 {
// Experimental internal ordering units; not centipawns or probabilities.
constexpr int clamp(int x, int lo, int hi) noexcept {
    return x < lo ? lo : x > hi ? hi : x;
}
// Lower the bar at shallow nodes; demand stronger evidence at deep nodes
// and for later-ranked moves. Moderate negative history is still required.
constexpr int adaptive_relation(int depth, int ordinal) noexcept {
    return clamp(192 + 16 * clamp(depth - 6, -2, 8)
                     + 16 * clamp(ordinal - 3, 0, 8), 160, 448);
}
constexpr int adaptive_history(int depth) noexcept {
    return -clamp(1024 + 64 * clamp(depth - 6, -2, 8), 896, 1536);
}
constexpr bool adaptive(int relation, int history, bool risk,
                        int depth, int ordinal) noexcept {
    return !risk && relation >= adaptive_relation(depth, ordinal)
                 && history <= adaptive_history(depth);
}
constexpr bool guardian(int relation, int history, bool risk,
                        bool pinned, bool safeExchange) noexcept {
    return relation >= 192 && history <= -1024 && !risk && !pinned && safeExchange;
}
// Cost proxy, NOT a node forecast: extra ply at larger reduced depths is
// usually more expensive. Reject near-miss weak signals as cost rises.
constexpr bool budget(int relation, int actual, int nominal) noexcept {
    return actual < nominal && relation >= 192 + 32 * clamp(actual - 2, 0, 12);
}
// Conventional material-phase proxy: minors=1, rooks=2, queens=4.
// Includes both sides. Require more evidence in high-material positions.
constexpr int phase_threshold(int material) noexcept {
    return clamp(128 + 8 * clamp(material, 0, 24), 128, 320);
}
constexpr bool phase(int relation, int history, bool risk, int material) noexcept {
    return !risk && history <= -1024 && relation >= phase_threshold(material);
}
constexpr int relieve(int actual, int nominal, bool eligible, bool spent) noexcept {
    return eligible && !spent && actual < nominal ? actual + 1 : actual;
}
}
#endif
