#pragma once
// Experimental reference kernel, NOT wired into Stockfish. GPL-3.0-or-later.
#include <array>
#include <algorithm>
#include <cstdint>
#include <stdexcept>
#include <vector>
#include <type_traits>
#include <limits>
namespace sani {
constexpr int R=8, F=768, MAX=32, DIM=4*R+8;
using Row=std::array<int8_t,R>;
using Vec=std::array<int64_t,R>;
using Features=std::array<int64_t,DIM>;
struct Model {
    std::array<Row,F> phi{};
    std::array<int16_t,R> w{};
    std::array<int64_t,F> correction{};
    void prepare() {
        for(int i=0;i<F;++i){ correction[i]=0; for(int k=0;k<R;++k)
            correction[i]+=int64_t(w[k])*phi[i][k]*phi[i][k]; }
    }
};
// Domain: <=32 piece occurrences; valid IDs 0..767; remove before add.
// z <=4096; weighted square prefix <=8*32768*4096^2; int64 is sufficient.
struct Delta { std::vector<int> remove,add; Delta inverse() const {return {add,remove};} };
inline std::vector<int> transition(std::vector<int> ids,const Delta& d) {
    if(ids.size()>MAX || d.remove.size()>4 || d.add.size()>4) throw std::invalid_argument("delta size");
    for(int i:ids) if(i<0||i>=F) throw std::invalid_argument("id");
    for(int i:d.remove){ auto it=std::find(ids.begin(),ids.end(),i); if(it==ids.end()) throw std::invalid_argument("inactive removal"); ids.erase(it); }
    for(int i:d.add){ if(i<0||i>=F) throw std::invalid_argument("id"); ids.push_back(i); }
    if(ids.size()>MAX) throw std::invalid_argument("active cap");
    return ids;
}
inline int64_t pair_score(const Model& m,const std::vector<int>& ids){
    int64_t v=0;
    for(size_t i=0;i<ids.size();++i) for(size_t j=i+1;j<ids.size();++j)
        for(int k=0;k<R;++k) v+=int64_t(m.w[k])*m.phi[ids[i]][k]*m.phi[ids[j]][k];
    return v;
}
template<bool Scalar> struct Accumulator {
    Vec z{};
    using Correction=std::conditional_t<Scalar,int64_t,Vec>;
    Correction c{};
    // Unchecked arithmetic kernel: call transition() or trusted native legal-delta logic first.
    void update(const Model& m,int i,int sign){
        for(int k=0;k<R;++k){ int64_t x=m.phi[i][k]; z[k]+=sign*x;
            if constexpr(!Scalar) c[k]+=sign*x*x; }
        if constexpr(Scalar) c+=sign*m.correction[i];
    }
    void apply(const Model& m,const Delta& d){for(int i:d.remove)update(m,i,-1);for(int i:d.add)update(m,i,1);}
    int64_t score(const Model& m)const{
        int64_t n=0; for(int k=0;k<R;++k){n+=int64_t(m.w[k])*z[k]*z[k];if constexpr(!Scalar)n-=int64_t(m.w[k])*c[k];}
        if constexpr(Scalar)n-=c;
        if(n%2)throw std::logic_error("odd numerator");
        return n/2;
    }
};
using Scalar=Accumulator<true>; using Dual=Accumulator<false>;
// Candidate arithmetic uses the same 4R+8 blocks as Python POL-SHARED.
inline Features features(const Model& m,const Scalar& s,const Delta& d,const std::array<int,8>& flags){
    Vec dz{},dh{}; Features f{};
    for(int i:d.remove)for(int k=0;k<R;++k){int64_t x=m.phi[i][k];dz[k]-=x;dh[k]-=x*x;}
    for(int i:d.add)for(int k=0;k<R;++k){int64_t x=m.phi[i][k];dz[k]+=x;dh[k]+=x*x;}
    for(int k=0;k<R;++k){f[k]=dz[k];f[R+k]=s.z[k]*dz[k];f[2*R+k]=dz[k]*dz[k];int64_t n=2*f[R+k]+f[2*R+k]-dh[k];if(n%2)throw std::logic_error("odd pair delta");f[3*R+k]=n/2;}
    for(int i=0;i<8;++i)f[4*R+i]=flags[i];
    return f;
}
struct Readout {
    std::array<int16_t,DIM> w{}; int64_t bias=0; int64_t denominator=1; int cap=0;
    // Raw integer features; weights/bias in denominator-scaled ordering units.
    int residual(const Features& f)const {
        if(denominator<1||denominator>(int64_t(1)<<40)||cap<0||cap>1000000||bias<-(int64_t(1)<<50)||bias>(int64_t(1)<<50))throw std::invalid_argument("readout bounds");
        int64_t n=bias;
        for(int k=0;k<DIM;++k){if(f[k]<-10000000||f[k]>10000000)throw std::invalid_argument("feature bounds");n+=int64_t(w[k])*f[k];}
        int64_t a=n<0?-n:n,q=a/denominator,r=a%denominator;
        if(r>denominator-r||(r==denominator-r&&q%2))++q;
        return int(std::clamp(n<0?-q:q,-int64_t(cap),int64_t(cap)));
    }
};
struct Candidate{int id,stage,baseline;Features f;};
inline std::vector<Candidate> order(std::vector<Candidate> rows,const Readout& model,bool enabled,bool exact_boundary){
    // Caller certifies legal candidate IDs and assigns protected priorities separate stages.
    // Disabled or exact boundary: no model readout; stable native score ordering.
    for(size_t i=0;i<rows.size();++i){
        if(rows[i].id<0||rows[i].stage<0)throw std::invalid_argument("candidate identity");
        for(size_t j=0;j<i;++j)if(rows[j].id==rows[i].id)throw std::invalid_argument("duplicate candidate");
    }
    std::vector<int64_t> score;score.reserve(rows.size());
    for(auto& r:rows)score.push_back(r.baseline);
    if(enabled&&!exact_boundary&&model.cap){
        for(size_t i=0;i<rows.size();++i){
            bool first=true;for(size_t j=0;j<i;++j)if(rows[j].stage==rows[i].stage)first=false;
            if(!first)continue;
            try{for(size_t j=i;j<rows.size();++j)if(rows[j].stage==rows[i].stage)score[j]=int64_t(rows[j].baseline)+model.residual(rows[j].f);}
            catch(const std::exception&){for(size_t j=i;j<rows.size();++j)if(rows[j].stage==rows[i].stage)score[j]=rows[j].baseline;}
        }
    }
    std::vector<size_t> idx(rows.size());for(size_t i=0;i<idx.size();++i)idx[i]=i;
    std::stable_sort(idx.begin(),idx.end(),[&](size_t a,size_t b){return rows[a].stage==rows[b].stage?score[a]>score[b]:rows[a].stage<rows[b].stage;});
    std::vector<Candidate> out;out.reserve(rows.size());for(size_t i:idx)out.push_back(rows[i]);return out;
}
}
