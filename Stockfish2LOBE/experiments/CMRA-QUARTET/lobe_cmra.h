#pragma once
#include <algorithm>
#include <array>
#include <cstdint>
#include <cstdio>
namespace CMRA {
using U=std::uint64_t;
#ifdef LOBE_CMRA_OFF
inline constexpr bool enabled=false;
#else
inline constexpr bool enabled=true;
#endif
enum Counter {eligible,evidence,applied,completed,reversed,cutoff,rejected,aborted,
 charged_nodes,reward_native,reward_actual,nested,boundary,rechecks,reward_up,reward_down,count};
inline constexpr const char* names[count]={"eligible","evidence","applied","completed","reversed","cutoff","rejected","aborted","charged_nodes","reward_native","reward_actual","nested","boundary","rechecks","reward_up","reward_down"};
struct Ref {U mean=0; unsigned n=0;};
struct State {std::array<U,count> c{}; std::array<Ref,84> refs{}; U spent=0,spent_ns=0; bool busy=false;};
inline thread_local State state{};
inline void reset(){if constexpr(enabled) state=State{};}
inline void add(Counter c,U n=1){
#ifdef LOBE_CMRA_DIAG
 if constexpr(enabled) state.c[c]+=n;
#else
 (void)c;(void)n;
#endif
}
inline void report(){
#ifdef LOBE_CMRA_DIAG
 if constexpr(enabled){std::fprintf(stderr,"CMRA");for(unsigned i=0;i<count;++i)
 std::fprintf(stderr," %s=%llu",names[i],static_cast<unsigned long long>(state.c[i]));
 std::fputc('\n',stderr);}
#endif
}
constexpr int credit_multiplier(U cost,U mean){
 cost=std::min<U>(cost,1000000000);mean=std::min<U>(mean,1000000000);
 return !mean?256:2*cost<mean?288:4*cost<3*mean?272:2*cost<=3*mean?256:cost<=2*mean?240:224;
}
inline int learn(int depth,int ordinal,bool cut,bool retry,U cost){
 auto& ref=state.refs[((depth-4)*3+(ordinal==1?0:ordinal<=4?1:2))*4+2*int(cut)+int(retry)];
 cost=std::clamp<U>(cost,1,1000000000);
 int f=ref.n>=8?credit_multiplier(cost,ref.mean):256;
 if(ref.n>=8)add(evidence);
 if(!ref.n)ref.mean=cost;else if(cost>=ref.mean)ref.mean+=(cost-ref.mean)/16;else ref.mean-=(ref.mean-cost)/16;
 if(ref.n<8) { ++ref.n; } return f;
}
constexpr int mirror_pressure(int g,int l,int w){return g>0&&l<=-2048&&w>=0?512+std::min(512,(-l-2048)/8):0;}
constexpr bool mirror_cross(int r,int p,int d,int full){return p>0&&r>=1024&&d>=3&&d<full&&(r+p)/1024>r/1024;}
constexpr bool marginal(int a,int v,int d,int f){return d>=2&&d<f&&v<=a&&a-v<=64;}
constexpr bool affordable(U total,U used,U charged,U prior){return total>0&&used<total-total/100*15&&charged<total/50&&prior<=(total/50-charged)/2;}
constexpr bool anchor_signal(int t,int d,int searched,int nominal,bool complete,bool fail){return complete&&fail&&t<d&&searched>=nominal-1;}
}
