// SPDX-License-Identifier: GPL-3.0-or-later
#include "lobe_fla_tile.h"
#include <array>
#include <cstdint>
#include <cstdlib>
#include <iostream>
#include <random>
using namespace Stockfish::Eval::NNUE::LobeFla;
static void check(bool x) { if (!x) std::abort(); }
template<unsigned N, typename Lane, unsigned Width>
void trial(std::mt19937& rng) {
    constexpr unsigned D = 64;
    using Vec = std::array<Lane, D>;
    using Tile = std::array<Lane, Width>;
    Vec anchor;
    std::array<Vec, N> delta, actual{}, expected;
    for (auto& x : anchor) x = Lane(rng());
    for (auto& d : delta) for (auto& x : d) x = Lane(rng());
    for (unsigned p=0; p<N; ++p)
        for (unsigned i=0; i<D; ++i)
            expected[p][i] = Lane((p ? expected[p-1][i] : anchor[i]) + delta[p][i]);
    unsigned loads=0, stores=0, steps=0;
    tile_major<N>(D, [](unsigned& j){j+=Width;},
        [&](unsigned j){ ++loads; Tile a; for(unsigned k=0;k<Width;++k) a[k]=anchor[j+k]; return a; },
        [&](unsigned j, Tile a, unsigned p){ ++steps; for(unsigned k=0;k<Width;++k) a[k]=Lane(a[k]+delta[p][j+k]); return a; },
        [&](unsigned j, Tile a, unsigned p){ ++stores; for(unsigned k=0;k<Width;++k) actual[p][j+k]=a[k]; });
    check(actual==expected && loads==D/Width && steps==N*D/Width && stores==steps);
}
int main() {
    std::mt19937 rng(17027);
    for (unsigned i=0;i<5000;++i) {
        trial<2,std::uint16_t,8>(rng);
        trial<3,std::uint16_t,16>(rng);
        trial<2,std::uint32_t,4>(rng);
        trial<3,std::uint32_t,8>(rng);
    }
    std::cout << "FLA-T: 20000 modular checkpoint and schedule cases passed\n";
}
