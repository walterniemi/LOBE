// SPDX-License-Identifier: GPL-3.0-or-later
#ifndef LOBE_VERIFICATION_H_INCLUDED
#define LOBE_VERIFICATION_H_INCLUDED
#include <cstdint>
namespace Stockfish::LobeVerification {
// 1 frozen policy; 2 persistence; 3 adaptive relief; 4 history-free control.
struct State {
    bool enabled = false, used = false;
    int mode = 1;
    unsigned leader = 0, support = 0, candidate = 0;
    int lastDepth = 0, armedDepth = 0;
    unsigned arms = 0, expired = 0, recovered = 0, invalidated = 0;
    unsigned visits = 0, unreduced = 0, budgetRejected = 0;
    void observe(unsigned move, int depth, bool qualified) noexcept {
        if (!enabled || used) return;
        if (!qualified || !move) {
            invalidated += bool(candidate);
            leader = support = candidate = 0;
            lastDepth = armedDepth = 0;
            return;
        }
        if (depth <= lastDepth) return;
        if (candidate && mode == 2 && candidate == move) {
            ++recovered; candidate = 0;
        }
        if (candidate && depth >= armedDepth + (mode == 2)) {
            ++expired; candidate = 0;
        }
        if (leader == move && depth == lastDepth + 1) ++support;
        else {
            if (mode != 4 && leader && leader != move && support >= 2 && depth >= 4
                && depth == lastDepth + 1) {
                invalidated += bool(candidate);
                candidate = leader;
                armedDepth = depth + 1;
                ++arms;
            }
            leader = move;
            support = 1;
        }
        lastDepth = depth;
    }
    int take(unsigned move, int iteration, int reduced, int nominal,
             std::uint64_t nodes, std::uint64_t budget) noexcept {
        if (!enabled || used) return 0;
        if (mode == 4) {
            if (iteration < 5) return 0;
        } else if (!candidate || move != candidate || iteration < armedDepth
                   || iteration > armedDepth + (mode == 2)) return 0;
        ++visits;
        if (reduced >= nominal) { ++unreduced; return 0; }
        if (budget < 50000 || nodes >= budget || budget - nodes < budget / 10
            || budget - nodes < 5000) { ++budgetRejected; return 0; }
        used = true;
        const int gap = nominal - reduced;
        return mode == 3 && gap >= 4 ? 2 : 1;
    }
};
}
#endif
