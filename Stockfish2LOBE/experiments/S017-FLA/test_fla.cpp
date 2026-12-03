// SPDX-License-Identifier: GPL-3.0-or-later
#include "lobe_fla.h"
#include <cstdlib>
#include <iostream>
#include <random>
#include <vector>
using namespace Stockfish::Eval::NNUE::LobeFla;
static void check(bool x) { if (!x) std::abort(); }
int main() {
    std::mt19937 rng(17017);
    for (unsigned t=0;t<5000;++t) {
        Delta d;
        std::array<int,64> oracle{}, actual{};
        for (unsigned ply=0;ply<3;++ply) {
            std::vector<unsigned> r(rng()%257), a(rng()%257);
            for (auto& x:r) { x=rng()%64; --oracle[x]; }
            for (auto& x:a) { x=rng()%64; ++oracle[x]; }
            check(d.append(r,a));
        }
        d.cancel();
        for (std::size_t i=0;i<d.nr;++i) --actual[d.removed[i]];
        for (std::size_t i=0;i<d.na;++i) ++actual[d.added[i]];
        check(actual==oracle);
        std::size_t n=0;
        for (auto x:oracle) n+=std::abs(x);
        check(d.count()==n);
        for (unsigned lane=0;lane<32;++lane) {
            std::uint32_t x=0,y=0;
            auto w=[lane](unsigned i){return (i*7919U+lane*104729U)^0xdeadbeefU;};
            for (unsigned i=0;i<64;++i) x+=std::uint32_t(oracle[i])*w(i);
            for (std::size_t i=0;i<d.nr;++i) y-=w(d.removed[i]);
            for (std::size_t i=0;i<d.na;++i) y+=w(d.added[i]);
            check(x==y && std::uint16_t(x)==std::uint16_t(y));
        }
    }
    Delta d;
    check(!d.append(std::vector<unsigned>(769,1),std::vector<unsigned>{}));
    check(d.count()==0);
    check(d.append(std::vector<unsigned>(768,1),std::vector<unsigned>(768,1)));
    d.cancel(); check(d.count()==0);
    Shadow<16> s;
    auto noBoundary=[](std::size_t,unsigned){return false;};
    auto noHybrid=[](unsigned){return false;};
    s.evaluate(0,noBoundary,noHybrid);
    check(s.refresh==2 && s.computed[0][0] && s.computed[0][1]);
    s.push(1);s.push(2);s.push(3);s.evaluate(3,noBoundary,noHybrid);
    check(s.skipped==4 && s.transitions==6 && !s.computed[2][0] && s.computed[3][1]);
    s.pop(3);s.evaluate(2,noBoundary,noHybrid);
    check(s.rematerialized==2 && s.computed[2][0] && s.transitions==10);
    s.pop(2);s.pop(1);check(s.discarded==2);
    s.push(1);s.push(2);
    auto boundary=[](std::size_t i,unsigned p){return i==1 && p==0;};
    s.evaluate(2,boundary,noHybrid);
    check(s.computed[1][0] && s.computed[2][0] && s.computed[2][1]);
    s.reset();check(!s.computed[0][0]);
    std::cout << "FLA: 5000 signed multiset cases plus capacity and shadow checkpoint tests passed\n";
}
