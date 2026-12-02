// SPDX-License-Identifier: GPL-3.0-or-later
#ifndef LOBE_QIMO_H_INCLUDED
#define LOBE_QIMO_H_INCLUDED

namespace Stockfish::Qimo {

// All outputs are move-ordering units, never evaluation centipawns.
constexpr int promotion(bool p, bool a) noexcept {
    return 576 * int(p) + 320 * int(a);
}
constexpr int attack(bool p, bool a) noexcept {
    return 320 * int(p) + 576 * int(a);
}
constexpr int history(bool p, bool a, int nativeScore) noexcept {
    const int base = 448 * (int(p) + int(a));
    const int h = nativeScore < -4096 ? -4096 : nativeScore > 4096 ? 4096 : nativeScore;
    // Compensate for a low native quiet ordering score; bounded to 0.5--1.5x.
    return base - base * h / 8192;
}
constexpr int directional(bool p, bool rook, bool queen, bool compound) noexcept {
    // compound is a pair of distinct enemy major pieces in the pawn's attack mask.
    return 448 * int(p) + (compound ? 768 : queen ? 576 : rook ? 320 : 0);
}

}  // namespace Stockfish::Qimo
#endif
