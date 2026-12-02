// SPDX-License-Identifier: GPL-3.0-or-later
#include "lobe_rfc_live.h"
#include <array>
#include <cstdlib>
#include <iostream>
#include <random>
#include <vector>

using namespace Stockfish::Eval::NNUE::LobeRfc;
static void check(bool x) { if (!x) std::abort(); }

template<bool Fast>
void trial(const std::vector<unsigned>& old, const std::vector<unsigned>& now, bool valid) {
    LiveSnapshot a, b;
    check(a.assign<Fast>(old) && b.assign<Fast>(now));
    std::vector<unsigned> rem, add;
    const auto path = plan<Fast>(valid, a, b, rem, add);
    std::array<int, 64> diff{}, result{};
    for (auto x : old) --diff[x];
    for (auto x : now) ++diff[x];
    for (auto x : rem) --result[x];
    for (auto x : add) ++result[x];
    unsigned n = 0;
    for (auto x : diff) n += unsigned(std::abs(x));
    check(path == (!valid ? Path::Rebuild : n == 0 ? Path::Zero : n < now.size() ? Path::Delta : Path::Rebuild));
    if (valid) check(diff == result && rem.size() + add.size() == n);
    for (unsigned lane = 0; lane < 40; ++lane) {
        auto weight = [lane](unsigned i) { return (i * 7919U + lane * 104729U) ^ 0xdeadbeefU; };
        std::uint32_t expected = 0, actual = 0;
        for (auto x : now) expected += weight(x);
        if (path == Path::Rebuild) for (auto x : now) actual += weight(x);
        else {
            for (auto x : old) actual += weight(x);
            for (auto x : rem) actual -= weight(x);
            for (auto x : add) actual += weight(x);
        }
        check(actual == expected && std::uint16_t(actual) == std::uint16_t(expected));
    }
    LiveSnapshot c = b;
    c = c;
    check(c.size == b.size && std::equal(c.ids.begin(), c.ids.begin()+c.size,b.ids.begin()));
}
int main() {
    std::mt19937 rng(16026);
    for (unsigned k = 0; k < 4000; ++k) {
        std::vector<unsigned> a(rng() % 257), b(rng() % 257);
        for (auto& x : a) x = rng() % 64;
        for (auto& x : b) x = rng() % 64;
        if (k % 3 == 0) b = a;
        else if (k % 3 == 1 && !a.empty()) { b = a; b[0] = rng() % 64; }
        trial<false>(a,b,k%5!=0);
        trial<true>(a,b,k%5!=0);
    }
    trial<true>({}, {}, true);
    trial<false>({1,1,2},{1,2,2},true);
    trial<true>(std::vector<unsigned>(256,0),std::vector<unsigned>(256,63),true);
    LiveSnapshot s;
    check(!s.assign<true>(std::vector<unsigned>(257,1)));
    check(!s.assign<false>(std::vector<unsigned>{64368}));
    check(s.assign<true>(std::vector<unsigned>{64367}));
    std::cout << "RFC LIVE/FAST: 8000 randomized policy cases plus edge cases passed\n";
}
