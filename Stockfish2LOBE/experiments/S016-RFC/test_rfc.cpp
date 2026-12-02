// SPDX-License-Identifier: GPL-3.0-or-later
#include "lobe_rfc.h"
#include <array>
#include <cstdlib>
#include <iostream>
#include <random>
#include <vector>

using namespace Stockfish::Eval::NNUE::LobeRfc;

static void check(bool value) { if (!value) std::abort(); }

// Independent histogram oracle, plus modular lane arithmetic representative
// of wrapping int16 accumulator and int32 PSQT SIMD additions.
static void verify(const std::vector<unsigned>& old, const std::vector<unsigned>& now) {
    Snapshot a, b;
    check(a.assign(old) && b.assign(now));
    const Delta d = difference(a, b);
    std::array<int, 64> expected{}, actual{};
    for (auto x : old) --expected[x];
    for (auto x : now) ++expected[x];
    for (std::size_t i = 0; i < d.removed.size; ++i) --actual[d.removed.ids[i]];
    for (std::size_t i = 0; i < d.added.size; ++i) ++actual[d.added.ids[i]];
    check(expected == actual);
    std::size_t minimum = 0;
    for (auto x : expected) minimum += std::abs(x);
    check(d.count() == minimum);
    for (unsigned lane = 0; lane < 40; ++lane) {
        auto weight = [lane](unsigned id) { return (id * 7919U + lane * 104729U) ^ 0xdeadbeefU; };
        std::uint32_t rebuild = 0, incremental = 0;
        for (auto x : now) rebuild += weight(x);
        for (auto x : old) incremental += weight(x);
        for (std::size_t i = 0; i < d.removed.size; ++i) incremental -= weight(d.removed.ids[i]);
        for (std::size_t i = 0; i < d.added.size; ++i) incremental += weight(d.added.ids[i]);
        check(rebuild == incremental);
        check(static_cast<std::uint16_t>(rebuild) == static_cast<std::uint16_t>(incremental));
    }
}

int main() {
    verify({}, {});
    verify({1, 1, 2}, {1, 2, 2});
    verify(std::vector<unsigned>(256, 0), std::vector<unsigned>(256, 63));
    Snapshot s;
    check(!s.assign(std::vector<unsigned>(257, 1)));
    check(!s.assign(std::vector<unsigned>{64368}));
    check(s.assign(std::vector<unsigned>{64367}));
    std::mt19937 rng(16016);
    for (unsigned trial = 0; trial < 2000; ++trial) {
        std::vector<unsigned> a(rng() % 257), b(rng() % 257);
        for (auto& x : a) x = rng() % 64;
        for (auto& x : b) x = rng() % 64;
        verify(a, b);
    }
    Profile p;
    p.observe(0, 0, std::vector<unsigned>{1, 1, 2}, Profile::Clock::now());
    p.observe(0, 8, std::vector<unsigned>{1, 2, 2}, Profile::Clock::now());
    p.observe(0, 4, std::vector<unsigned>{1}, Profile::Clock::now());
    p.observe(1, 0, std::vector<unsigned>{1}, Profile::Clock::now());
    check(p.warm == 1 && p.fullVectors == 8 && p.chosenVectors == 7 && p.beneficial == 1);
    p.invalidate();
    p.observe(0, 0, std::vector<unsigned>{1}, Profile::Clock::now());
    check(p.warm == 1 && p.refreshes == 5);
    std::cout << "RFC multiset and modular arithmetic: 2000 randomized cases plus edge cases passed\n";
}
