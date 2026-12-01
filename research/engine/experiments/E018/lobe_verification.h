// SPDX-License-Identifier: GPL-3.0-or-later
#ifndef LOBE_VERIFICATION_H_INCLUDED
#define LOBE_VERIFICATION_H_INCLUDED
#include <cstdint>
namespace Stockfish::LobeVerification {
// Admission gate, not a strict verification cost cap.
struct State {
    bool enabled = false, used = false;
    unsigned leader = 0, support = 0, candidate = 0;
    int lastDepth = 0, armedDepth = 0;
    void observe(unsigned move, int depth, bool qualified) noexcept {
        if (!enabled || used) return;
        if (!qualified || !move) {
            leader = support = candidate = 0;
            lastDepth = armedDepth = 0;
            return;
        }
        if (depth <= lastDepth) return;
        if (candidate && depth >= armedDepth) candidate = 0;
        if (leader == move && depth == lastDepth + 1) ++support;
        else {
            if (leader && leader != move && support >= 2 && depth >= 4
                && depth == lastDepth + 1) {
                candidate = leader;
                armedDepth = depth + 1;
            }
            leader = move;
            support = 1;
        }
        lastDepth = depth;
    }
    bool take(unsigned move, int iteration, int reduced, int nominal,
              std::uint64_t nodes, std::uint64_t budget) noexcept {
        if (!enabled || used || !candidate || move != candidate || iteration != armedDepth
            || reduced >= nominal || budget < 50000 || nodes >= budget
            || budget - nodes < budget / 10 || budget - nodes < 5000) return false;
        used = true;
        return true;
    }
};
}
#endif
