// SPDX-License-Identifier: GPL-3.0-or-later
#ifndef LOBE_FLA_TILE_H_INCLUDED
#define LOBE_FLA_TILE_H_INCLUDED
namespace Stockfish::Eval::NNUE::LobeFla {

// Fixed-length tile-major schedule. Each checkpoint is written exactly once.
// Advance and all tile operations are supplied by the native accumulator.
template<unsigned N, typename Index, typename Advance, typename Load, typename Step, typename Store>
inline void tile_major(Index limit, Advance advance, Load load, Step step, Store store) {
    static_assert(N == 2 || N == 3);
    for (Index j = 0; j < limit; advance(j)) {
        auto acc = load(j);
        acc = step(j, acc, 0U);
        store(j, acc, 0U);
        acc = step(j, acc, 1U);
        store(j, acc, 1U);
        if constexpr (N == 3) {
            acc = step(j, acc, 2U);
            store(j, acc, 2U);
        }
    }
}

} // namespace Stockfish::Eval::NNUE::LobeFla
#endif
