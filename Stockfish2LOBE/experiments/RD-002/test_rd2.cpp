// RD-002 header tests. Compiled and run by RD-002/build.py once per compile mode before any engine build.
// g++ -std=c++17 -O2 -Wall -Wextra -Werror [-DLOBE_RD2_<MODE>] test_rd2.cpp -o test_rd2
#include "lobe_rd2.h"

#include <algorithm>
#include <cstdio>
#include <cstdlib>
#include <string_view>

static int failures = 0;
#define CHECK(cond)                                                                    \
    do                                                                                 \
    {                                                                                  \
        if (!(cond))                                                                   \
        {                                                                              \
            std::printf("FAIL line %d: %s\n", __LINE__, #cond);                        \
            ++failures;                                                                \
        }                                                                              \
    } while (0)

// Native hindsight (S000 search.cpp:867-870) and the delivered dose of a +1 relief (RD-002 §4.1 table).
static_assert(RD2::hindsight(5, 3, false, false) == 6);
static_assert(RD2::hindsight(5, 3, false, true) == 5);
static_assert(RD2::hindsight(5, 2, false, true) == 4);
static_assert(RD2::hindsight(1, 2, false, true) == 1);  // depth >= 2 guard
// Parent rule (child sees R-1):
static_assert(RD2::dose(5, 3, 2, false, false) == 0);  // R=3, !opponentWorsening: no-op
static_assert(RD2::dose(5, 3, 2, false, true) == 0);
static_assert(RD2::dose(5, 3, 2, true, false) == 1);   // R=3, opponentWorsening
static_assert(RD2::dose(5, 2, 1, false, true) == 2);   // R=2, eval-sum > 166
static_assert(RD2::dose(5, 2, 1, false, false) == 1);
static_assert(RD2::dose(5, 4, 3, false, true) == 1);
static_assert(RD2::dose(5, 1, 0, true, true) == 1);
// G2 relief formula.
static_assert(RD2::g2_relief(2048) == 512 && RD2::g2_relief(6144) == 1024 && RD2::g2_relief(60000) == 1024);

int main() {
    // 1. Pure rule: the child sees the native reduction, so a relief delivers exactly +1 whenever the
    //    native reduced depth is >= 2 (DISSENT's guard). At native depth 1 (allowed by ANCHOR) the
    //    hindsight `depth >= 2` guard can absorb it: dose 0 in exactly 12 of the 48 cases below.
    for (int dn = 2; dn <= 40; ++dn)
        for (int R = 1; R <= 12; ++R)
            for (int ow = 0; ow < 2; ++ow)
                for (int e = 0; e < 2; ++e)
                    CHECK(RD2::dose(dn, R, R, ow, e) == 1);
    int depthOneZero = 0;
    for (int R = 1; R <= 12; ++R)
        for (int ow = 0; ow < 2; ++ow)
            for (int e = 0; e < 2; ++e)
            {
                const int d = RD2::dose(1, R, R, ow, e);
                CHECK(d == 0 || d == 1);
                depthOneZero += d == 0;
            }
    CHECK(depthOneZero == 12);  // R=2 with eval-sum>166 (2 cases); R>=3 with ow and eval-sum>166 (10)

    // 2. Parent-rule doses are always in {0, 1, 2}.
    for (int dn = 1; dn <= 40; ++dn)
        for (int R = 1; R <= 12; ++R)
            for (int ow = 0; ow < 2; ++ow)
                for (int e = 0; e < 2; ++e)
                {
                    int d = RD2::dose(dn, R, R - 1, ow, e);
                    CHECK(d >= 0 && d <= 2);
                }

    // 3. RD-002 §4.2: under G2's guards (d >= 2, d < newDepth), G2's boundary rule restores exactly
    //    the ply that "r -= relief" would restore in the native depth formula.
    long checked = 0;
    for (int newDepth = 2; newDepth <= 40; ++newDepth)
        for (int r = -4096; r <= 50000; r += 7)
            for (int relief = 512; relief <= 1024; relief += 1)
            {
                const int d = std::max(1, std::min(newDepth - r / 1024, newDepth + 2));
                if (!(d >= 2 && d < newDepth))
                    continue;
                const int dShift = std::max(1, std::min(newDepth - (r - relief) / 1024, newDepth + 2));
                CHECK((dShift == d + 1) == RD2::g2_cross(r, relief));
                CHECK(dShift == d || dShift == d + 1);
                ++checked;
            }
    CHECK(checked > 1000000);

    // 4. Coin: deterministic, uniform, two seeds independent, edge probabilities exact.
    const unsigned half = 32768;
    long           below = 0, both = 0, n = 2000000;
    for (long i = 0; i < n; ++i)
    {
        const RD2::U key = RD2::mix64(RD2::U(i) * 0x9e3779b97f4a7c15ULL);
        const unsigned m = unsigned(i * 2654435761u) & 0xffffu;
        const int      ply = int(i % 200);
        const unsigned a = RD2::coin(key, m, ply, RD2::SEED_ADMIT);
        const unsigned b = RD2::coin(key, m, ply, RD2::SEED_PLACEBO);
        CHECK(a == RD2::coin(key, m, ply, RD2::SEED_ADMIT));
        CHECK(a < 65536 && b < 65536);
        below += a < half;
        both += (a < half) && (b < half);
    }
    const double f = double(below) / n, g = double(both) / n;
    std::printf("coin P(<1/2)=%.5f P(both<1/2)=%.5f\n", f, g);
    CHECK(f > 0.498 && f < 0.502);
    CHECK(g > 0.2485 && g < 0.2515);

    // 5. decide(): competitive / parent / diag builds treat exactly the predicate population.
#if !defined(LOBE_RD2_ADMIT) && !defined(LOBE_RD2_PLACEBO)
    CHECK(RD2::decide(true, true, 1, 2, 3) == (RD2::enabled ? 1 : 0));
    CHECK(RD2::decide(true, false, 1, 2, 3) == 0);
    CHECK(RD2::decide(false, true, 1, 2, 3) == 0);
#endif

    // 6. Mode identity.
    std::printf("mode=%s diag=%d randomized=%d parent=%d enabled=%d\n", RD2::mode_name, int(RD2::diag),
                int(RD2::randomized), int(RD2::parent), int(RD2::enabled));

    // 7. Counter names are complete and unique.
    for (unsigned i = 0; i < RD2::count; ++i)
        for (unsigned j = i + 1; j < RD2::count; ++j)
            CHECK(std::string_view(RD2::names[i]) != std::string_view(RD2::names[j]));

    std::printf(failures ? "RD2 TESTS FAILED %d\n" : "RD2 TESTS PASSED\n", failures);
    return failures ? 1 : 0;
}
