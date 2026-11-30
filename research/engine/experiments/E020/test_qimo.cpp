#include "qimo.h"
#include <array>

using Stockfish::Qimo::Weights;
using Stockfish::Qimo::bonus;

constexpr bool check() {
    constexpr std::array<Weights, 7> weights{{
        {0, 0, 0}, {256, 0, 0}, {0, 256, 0}, {256, 256, 0},
        {256, 256, 256}, {384, 384, 0}, {256, 256, -256}
    }};
    constexpr int expected[7][4] = {
        {0, 0, 0, 0}, {0, 256, 0, 256}, {0, 0, 256, 256},
        {0, 256, 256, 512}, {0, 256, 256, 768},
        {0, 384, 384, 768}, {0, 256, 256, 256}
    };
    for (unsigned i = 0; i < weights.size(); ++i)
        for (int x1 = 0; x1 <= 1; ++x1)
            for (int x2 = 0; x2 <= 1; ++x2)
                if (bonus(bool(x1), bool(x2), weights[i]) != expected[i][x1 + 2*x2])
                    return false;
    return true;
}
static_assert(check(), "QIMO truth table mismatch");
int main() { return check() ? 0 : 1; }
