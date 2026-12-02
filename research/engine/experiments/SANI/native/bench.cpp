#include "native_r8.hpp"
#include <chrono>
#include <iostream>
#include <random>
#include <string>
using namespace sani;
using Clock=std::chrono::steady_clock;
volatile int64_t sink=0;
void require(bool ok,const char* what){if(!ok)throw std::runtime_error(what);}
template<class T> T init(const Model&m,const std::vector<int>& ids){T a;for(int i:ids)a.update(m,i,1);return a;}
template<class Fn> double time_ns(Fn fn,int count){auto start=Clock::now();int64_t checksum=0;for(int i=0;i<count;++i)checksum+=fn(i);sink=checksum;return double(std::chrono::duration_cast<std::chrono::nanoseconds>(Clock::now()-start).count())/count;}
int main(){
    std::mt19937 rng(20261201);Model m;for(auto& row:m.phi)for(auto& v:row)v=int(rng()%255)-127;for(auto& w:m.w)w=int(rng()%511)-255;m.prepare();
    std::vector<int> ids;for(int i=0;i<32;++i)ids.push_back(i);auto s=init<Scalar>(m,ids);auto u=init<Dual>(m,ids);
    for(int i=0;i<1000;++i){Delta d{{ids[rng()%ids.size()]},{int(rng()%F)}};auto next=transition(ids,d);auto f=features(m,s,d,{});auto a=s;auto c=u;s.apply(m,d);u.apply(m,d);require(s.score(m)==u.score(m)&&s.score(m)==pair_score(m,next),"score mismatch");for(int k=0;k<R;++k){require(s.z[k]-a.z[k]==f[k],"projection");int64_t direct=0;for(size_t x=0;x<next.size();++x)for(size_t y=x+1;y<next.size();++y)direct+=int64_t(m.phi[next[x]][k])*m.phi[next[y]][k];for(size_t x=0;x<ids.size();++x)for(size_t y=x+1;y<ids.size();++y)direct-=int64_t(m.phi[ids[x]][k])*m.phi[ids[y]][k];require(direct==f[3*R+k],"pair delta");}s.apply(m,d.inverse());u.apply(m,d.inverse());require(s.z==a.z&&s.c==a.c&&u.z==c.z&&u.c==c.c,"rollback");s.apply(m,d);u.apply(m,d);ids=next;}
    // Independent special-layout deltas: capture, promotion replacement, castle-like two-piece move.
    for(const Delta& d:std::vector<Delta>{{{ids[0],ids[1]},{700}},{{ids[0]},{701}},{{ids[0],ids[1]},{702,703}}}){
        auto after=transition(ids,d);auto t=s;auto v=u;t.apply(m,d);v.apply(m,d);require(t.score(m)==v.score(m)&&t.score(m)==pair_score(m,after),"multi-piece delta");
        t.apply(m,d.inverse());v.apply(m,d.inverse());require(t.z==s.z&&t.c==s.c&&v.z==u.z&&v.c==u.c,"multi-piece rollback");
    }
    Model extreme;for(auto& row:extreme.phi)row.fill(-128);extreme.w.fill(-32768);extreme.prepare();std::vector<int> full(32,0);
    require(init<Scalar>(extreme,full).score(extreme)==pair_score(extreme,full),"signed extreme");
    bool rejected=false;try{transition(ids,{{},{F}});}catch(const std::invalid_argument&){rejected=true;}require(rejected,"invalid id");
    Readout model;model.cap=10;model.w[0]=1;Candidate a{0,0,-5,{}},b{1,1,0,{}},c{2,1,1,{}};b.f[0]=9;auto rows=std::vector<Candidate>{a,b,c};require(order(rows,model,false,false)[1].id==2,"disabled");require(order(rows,model,true,false)[1].id==1,"enabled");b.f[0]=10000001;require(order({a,b,c},model,true,false)[1].id==2,"fallback");require(order(rows,model,true,true)[1].id==2,"exact boundary");
    rejected=false;try{order({a,a},model,false,false);}catch(const std::invalid_argument&){rejected=true;}require(rejected,"duplicate candidate");
    std::vector<Delta> ds,undo;std::vector<std::vector<int>> children;for(int i=0;i<256;++i){Delta d{{ids[i%32]},{int(rng()%F)}};ds.push_back(d);undo.push_back(d.inverse());children.push_back(transition(ids,d));}
    constexpr int N=50000;auto scalar=time_ns([&](int i){const auto& d=ds[i%256];s.apply(m,d);auto v=s.score(m);s.apply(m,undo[i%256]);return v;},N);auto dual=time_ns([&](int i){const auto& d=ds[i%256];u.apply(m,d);auto v=u.score(m);u.apply(m,undo[i%256]);return v;},N);auto pair=time_ns([&](int i){return pair_score(m,children[i%256]);},N);auto pol=time_ns([&](int i){return model.residual(features(m,s,ds[i%256],{}));},N);
    std::cout<<"PASS 1000 transitions, direct pair delta, rollback, stage/fallback\n"<<"scalar_state_bytes="<<sizeof(Scalar)<<" dual_state_bytes="<<sizeof(Dual)<<" correction_table_bytes="<<sizeof(m.correction)<<"\n"<<"scalar_update_score_undo_ns="<<scalar<<" dual_update_score_undo_ns="<<dual<<" pair_recompute_ns="<<pair<<" pol_feature_readout_ns="<<pol<<"\n";
}
