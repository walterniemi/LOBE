// SPDX-License-Identifier: GPL-3.0-or-later
#ifndef LOBE_QIMO_H_INCLUDED
#define LOBE_QIMO_H_INCLUDED
#include <cstdint>

namespace Stockfish::Qimo {
// Same corridor as the tested RELAY parent; a1=0, h8=63.
constexpr std::uint64_t corridor(int sq, bool white) noexcept {
    if (sq < 0 || sq >= 64) return 0;
    constexpr std::uint64_t aFile = 0x0101010101010101ULL;
    const int file = sq % 8, rank = sq / 8;
    const auto files = (aFile << file) | (file > 0 ? aFile << (file - 1) : 0)
                     | (file < 7 ? aFile << (file + 1) : 0);
    if (white) return rank == 7 ? 0 : files & (~std::uint64_t(0) << (8 * (rank + 1)));
    return rank == 0 ? 0 : files & ((std::uint64_t(1) << (8 * rank)) - 1);
}
constexpr int relay(int rank, bool passed, bool major) noexcept {
    const int advance = rank == 7 ? 576 : rank == 6 ? 288 : rank == 5 ? 128 : 0;
    return 448 * int(major) + (passed ? advance : 0);
}
// BASTION's exact modulation, applied once to RELAY's base score.
constexpr int relay_bastion(int base, bool support, bool risk) noexcept {
    return risk ? base / 2 : support ? base * 5 / 4 : base;
}
}  // namespace Stockfish::Qimo
#endif
