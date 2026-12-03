#ifndef LOBE_RAE_MINI_H_INCLUDED
#define LOBE_RAE_MINI_H_INCLUDED

namespace LobeRaeMini {
// Only deepen an existing reduction. Never reduce to qsearch or touch
// first/full-depth/extended probes. This is an experimental policy, not a proof of safety.
constexpr bool eligible_depth(int native_depth, int nominal_depth) {
    return native_depth >= 3 && native_depth < nominal_depth;
}
constexpr int adjusted_depth(int mode, int native_depth, int nominal_depth, bool eligible) {
    return mode == 2 && eligible && eligible_depth(native_depth, nominal_depth)
         ? native_depth - 1 : native_depth;
}
}
#endif
