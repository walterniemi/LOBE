// SPDX-License-Identifier: GPL-3.0-or-later
#ifndef LOBE_FLOW_GEN4_H_INCLUDED
#define LOBE_FLOW_GEN4_H_INCLUDED
namespace Stockfish::FlowGen4 {
// All thresholds are provisional native search units, not UCI centipawns.
// Use completed finite nondecisive iterations only, checked by caller.
constexpr int min2(int a,int b) noexcept { return a<b?a:b; }
constexpr int max2(int a,int b) noexcept { return a>b?a:b; }
constexpr int range5(int a,int b,int c,int d,int e) noexcept {
    return max2(max2(max2(a,b),max2(c,d)),e)
         - min2(min2(min2(a,b),min2(c,d)),e);
}
constexpr int reflex_percent(int depth,int stable,int spread) noexcept {
    return depth>=10 && stable>=5 && spread<=16 ? 92 : 100;
}
constexpr int pulse_percent(int depth,int stable,int spread) noexcept {
    return depth>=8 && stable>=3 && spread>=64
        ? 100 + min2(12, 4+(spread-64)/16) : 100;
}
constexpr int retry_penalty(int failedHigh,int depth,bool changedPV) noexcept {
    return failedHigh - int(depth>=8 && failedHigh>=2 && changedPV);
}
constexpr bool committee(int relation,int main,int cont,bool risk) noexcept {
    const bool oppose=(main<=-512 && cont>=256)||(main>=256 && cont<=-512);
    return relation>=192 && 2*main+cont<=-512 && oppose && !risk;
}
constexpr int relieve(int actual,int nominal,bool eligible,bool spent) noexcept {
    return eligible && !spent && actual<nominal ? actual+1:actual;
}
}
#endif
