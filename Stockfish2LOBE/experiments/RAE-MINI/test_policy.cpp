#include "../../engine/src/lobe_rae_mini.h"
using namespace LobeRaeMini;
static_assert(!eligible_depth(2, 5));
static_assert(!eligible_depth(3, 3));
static_assert(!eligible_depth(4, 3));
static_assert(eligible_depth(3, 4));
static_assert(adjusted_depth(0, 3, 4, true) == 3);
static_assert(adjusted_depth(1, 3, 4, true) == 3);
static_assert(adjusted_depth(2, 3, 4, false) == 3);
static_assert(adjusted_depth(2, 3, 4, true) == 2);
static_assert(adjusted_depth(2, 2, 5, true) == 2);
static_assert(adjusted_depth(2, 4, 4, true) == 4);
static_assert(adjusted_depth(2, 5, 4, true) == 5);
int main() { return 0; }
