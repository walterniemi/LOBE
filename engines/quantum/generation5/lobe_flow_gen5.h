// SPDX-License-Identifier: GPL-3.0-or-later
#ifndef LOBE_FLOW_GEN5_H_INCLUDED
#define LOBE_FLOW_GEN5_H_INCLUDED
namespace Stockfish::FlowGen5 {
// Frozen experimental native units, not centipawns or probabilities.
constexpr int min2(int a,int b) noexcept { return a<b?a:b; }
constexpr int max2(int a,int b) noexcept { return a>b?a:b; }
constexpr int clamp(int x,int lo,int hi) noexcept { return min2(hi,max2(lo,x)); }
constexpr int mag(int x) noexcept { return x<0?-x:x; }
constexpr int range5(int a,int b,int c,int d,int e) noexcept {
    return max2(max2(max2(a,b),max2(c,d)),e)-min2(min2(min2(a,b),min2(c,d)),e);
}
// Inputs oldest to newest. Persistent reversals or expanding variation,
// not just high peak-to-peak spread. Ignore a settled large step.
constexpr int resonance(int a,int b,int c,int d,int e) noexcept {
    const int x=b-a,y=c-b,z=d-c,w=e-d;
    const int early=mag(x)+mag(y), late=mag(z)+mag(w);
    const bool reversal=(z>0&&w<0)||(z<0&&w>0);
    if(late<48 || 2*late<early || (!reversal && late<=early)) return 100;
    return 100+clamp(4+(late-48)/24,4,10);
}
// Positive conflict, in Q8 units. Opposing tiny scores are gated separately.
constexpr int conflict(int a,int b) noexcept {
    return ((a<0&&b>0)||(a>0&&b<0)) ? 512*min2(mag(a),mag(b))/(mag(a)+mag(b)+1):0;
}
constexpr int equilibrium_score(int relation,int a,int b) noexcept {
    return max2(0,relation)*(128+conflict(a,b))/256;
}
constexpr bool equilibrium(int relation,int a,int b,bool risk) noexcept {
    return !risk && mag(a)+mag(b)>=768 && 2*a+b<=-512
        && conflict(a,b)>=64 && equilibrium_score(relation,a,b)>=192;
}
constexpr int relieve(int actual,int nominal,bool eligible,bool spent) noexcept {
    return eligible&&!spent&&actual<nominal?actual+1:actual;
}
// Same spread detector as PULSE; magnitude is attenuated by available
// clock/ordinary optimum ratio and depth. No increase beyond 12%.
constexpr double elastic(int depth,int stable,int spread,double reserve) noexcept {
    if(depth<8 || stable<3 || spread<64 || reserve<=4.0) return 1.0;
    const double clockScale=reserve>=20.0?1.0:(reserve-4.0)/16.0;
    const double depthScale=double(clamp(depth-6,2,8))/8.0;
    return 1.0+0.01*min2(12,4+(spread-64)/16)*clockScale*depthScale;
}
// Normalized Gini-Simpson diversity of positive main-history weights.
// Monotonic in Renyi-2 entropy for fixed n; not Shannon entropy.
constexpr double diversity(int n,double sum,double sumSquares) noexcept {
    return n<2 || sum<=0.0 ? 0.0 : (1.0-sumSquares/(sum*sum))*n/(n-1);
}
constexpr double entropy_scale(int n,int positive,double sum,double sumSquares) noexcept {
    if(n<3 || positive<3 || sum<1024.0) return 1.0;
    const double h=diversity(n,sum,sumSquares);
    return h<=0.65?1.0:h>=0.95?1.08:1.0+0.08*(h-0.65)/0.30;
}
}
#endif
