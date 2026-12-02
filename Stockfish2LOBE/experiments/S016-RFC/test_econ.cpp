// SPDX-License-Identifier: GPL-3.0-or-later
#include "lobe_rfc_econ.h"
#include <cstdlib>
#include <iostream>
#include <random>
#include <vector>
using namespace Stockfish::Eval::NNUE::LobeRfc;
static void check(bool x) { if (!x) std::abort(); }
static std::uint32_t weight(unsigned id, unsigned lane) {
    return (id * 7919U + lane * 104729U) ^ 0xdeadbeefU;
}
struct Slot {
    LiveSnapshot snapshot;
    std::array<std::uint32_t, 40> sums{};
    bool valid = false;
};
template<unsigned T, bool Memo>
void run() {
    std::mt19937 rng(16036);
    std::array<Slot,4> slots;
    std::array<std::vector<unsigned>,4> previous;
    unsigned bypasses = 0, zeros = 0, deltas = 0, rebuilds = 0;
    for (unsigned k = 0; k < 5000; ++k) {
        unsigned idx = k % 4;
        auto& slot = slots[idx];
        if (k % 211 == 0) for (auto& s : slots) s.valid = false;
        std::vector<unsigned> active;
        if (k % 7 == 0) active = previous[idx];
        else if (k % 7 == 1) {
            active = previous[idx];
            if (!active.empty()) active[0] = rng() % 64;
        } else {
            active.resize(k % 3 == 0 ? rng() % 9 : rng() % 81);
            for (auto& x : active) x = rng() % 64;
        }
        LiveSnapshot now;
        std::vector<unsigned> rem, add;
        const auto p = economic_plan<T,Memo>(slot.valid, slot.snapshot, active, now, rem, add);
        const auto oldSums = slot.sums;
        const auto oldSnapshot = slot.snapshot;
        const bool oldValid = slot.valid;
        check((p == EconomicPath::Bypass) == (active.size() <= T));
        check(p != EconomicPath::Invalid);
        if (Memo) check(rem.empty() && add.empty() && p != EconomicPath::Delta);
        if (p == EconomicPath::Bypass) ++bypasses;
        if (p == EconomicPath::Zero) ++zeros;
        if (p == EconomicPath::Delta) ++deltas;
        if (p == EconomicPath::Rebuild) ++rebuilds;
        for (unsigned lane = 0; lane < 40; ++lane) {
            std::uint32_t expected = 0, actual = 0;
            for (auto x : active) expected += weight(x,lane);
            if (p == EconomicPath::Bypass || p == EconomicPath::Rebuild) {
                for (auto x : active) actual += weight(x,lane);
            } else {
                actual = slot.sums[lane];
                for (auto x : rem) actual -= weight(x,lane);
                for (auto x : add) actual += weight(x,lane);
            }
            check(actual == expected && std::uint16_t(actual) == std::uint16_t(expected));
            if (uses_cache(p)) slot.sums[lane] = actual;
        }
        if (uses_cache(p)) {
            slot.snapshot = now;
            slot.valid = true;
        } else {
            check(slot.valid == oldValid && slot.sums == oldSums);
            check(slot.snapshot.size == oldSnapshot.size);
            check(std::equal(slot.snapshot.ids.begin(),slot.snapshot.ids.begin()+slot.snapshot.size,oldSnapshot.ids.begin()));
        }
        previous[idx] = active;
    }
    check(bypasses && zeros && rebuilds);
    check(Memo ? deltas == 0 : deltas > 0);
    LiveSnapshot now, old;
    std::vector<unsigned> rem, add;
    check(economic_plan<T,Memo>(false,old,std::vector<unsigned>(257,1),now,rem,add) == EconomicPath::Invalid);
    check(economic_plan<T,Memo>(false,old,std::vector<unsigned>(T+1,64368),now,rem,add) == EconomicPath::Invalid);
    std::cout << "threshold=" << T << " memo=" << Memo << " bypass=" << bypasses << " zero=" << zeros << " delta=" << deltas << " rebuild=" << rebuilds << '\n';
}
int main() {
    run<0,false>(); run<4,false>(); run<8,false>(); run<4,true>();
    std::cout << "RFC ECON: 20000 stateful policy cases passed\n";
}
