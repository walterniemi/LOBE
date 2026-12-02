// SPDX-License-Identifier: GPL-3.0-or-later
#ifndef LOBE_QIMO_H_INCLUDED
#define LOBE_QIMO_H_INCLUDED
#include <cstdint>

namespace Stockfish::Qimo {
constexpr int vector(bool p, int before, int after) noexcept {
    return 448 * (int(p) + after - before);
}
constexpr int horizon(int rank, bool clear, bool risk, bool major) noexcept {
    const int advance = rank == 7 ? 448 : rank == 6 ? 224 : rank == 5 ? 96 : 0;
    return 448 * int(major) + (clear && !risk ? advance : 0);
}
constexpr int bastion(bool p, bool major, bool support, bool risk) noexcept {
    const int base = 448 * (int(p) + int(major));
    return risk ? base / 2 : support ? base * 5 / 4 : base;
}
constexpr int escape(bool p, bool major, bool before, bool after) noexcept {
    return 448 * (int(p) + int(major)) + 256 * (int(before) - int(after));
}
constexpr int fork(bool p, bool major, bool twoTargets) noexcept {
    return 448 * int(p) + (twoTargets ? 640 : major ? 448 : 0);
}
// Files of the square and adjacent files, strictly ahead of the pawn.
// Standard Stockfish indexing: a1=0, h8=63. No shift by 64.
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
}  // namespace Stockfish::Qimo
#endif
