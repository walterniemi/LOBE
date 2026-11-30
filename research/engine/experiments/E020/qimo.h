// SPDX-License-Identifier: GPL-3.0-or-later
#ifndef LOBE_QIMO_H_INCLUDED
#define LOBE_QIMO_H_INCLUDED

namespace Stockfish::Qimo {

struct Weights {
    int promotion;
    int attack;
    int interaction;
};

// Ordering points, not centipawns. Features are binary.
constexpr int bonus(bool passedSeventh, bool attacksMajor, Weights w) noexcept {
    const int x1 = int(passedSeventh);
    const int x2 = int(attacksMajor);
    return w.promotion * x1 + w.attack * x2 + w.interaction * x1 * x2;
}

}  // namespace Stockfish::Qimo

#endif
