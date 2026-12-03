#include "lobe_live_history.h"
#include <iostream>
#include <random>
using namespace Stockfish::Search::LobeLiveHistory;
namespace LobeReplay=Stockfish::Search::LobeReplay;
void check(bool x){if(!x)std::abort();}
int main(){
    Config cfg; check(cfg.parse("15 100")&&!cfg.parse("16 100")&&!cfg.parse("4 201")&&!cfg.parse("4 50 extra")&&!cfg.parse(nullptr));
    Record r; r.reason=LobeReplay::TT;r.requested=r.hindsight=r.effective=8;r.ttHit=1;r.ttDepth=11;
    r.ttMove=451;r.ttValue=r.returned=152;r.ttBound=2;r.calls=1;r.probes=2;r.quietHooks=1;r.history=4;r.stopAfter=9;
    Live l;l.config.parse("15 100");l.originalKey=42;
    check(l.certify(r,42,8,146,-152));
    auto reject=[&](Record x){check(!l.certify(x,42,8,146,-152));};
    for(int i=0;i<15;++i){auto x=r;switch(i){case 0:x.nodes=1;break;case 1:x.calls=2;break;case 2:x.writes=1;break;case 3:x.penalties=1;break;case 4:x.qcalls=1;break;case 5:x.reason=LobeReplay::Full;break;case 6:x.ttDepth=7;break;case 7:x.ttBound=1;break;case 8:x.ttHit=0;break;case 9:x.hindsight=9;break;case 10:x.returned=151;break;case 11:x.history=3;break;case 12:x.stopAfter=1;break;case 13:x.probes=3;break;case 14:x.correction=1;break;}reject(x);}
    check(!l.certify(r,43,8,146,-152));check(!l.certify(r,42,8,153,-152));
    std::mt19937 rng(19069);
    for(int i=0;i<10000;++i){
        Coordinates c{int(rng()%2),1,451,int(rng()%4096),int(rng()%8192),4,3,
            int(rng()%14367)-7183,int(rng()%14367)-7183,int(rng()%60001)-30000,int(rng()%16385)-8192};
        int depth=1+int(rng()%60);unsigned pct=rng()%201;int base=std::min(112*depth,695);
        int cb=(base*750/1024)*520*(c.cont>0?103:94)/65536+73;
        for(unsigned mask=0;mask<16;++mask){
            Config conf{mask,pct,true};Plan p;check(build_plan(p,conf,depth,true,c));
            check(p.count==4&&p.mask==mask&&p.parsed);
            int vals[]={c.main,c.low,c.cont,c.pawnh};int bs[]={base,base*712/1024,cb,base*1104/1024};
            for(unsigned j=0;j<4;++j){check(p.ops[j].table==int(j+1)&&p.ops[j].before==vals[j]&&p.ops[j].bonus==bs[j]*int(pct)/100&&p.ops[j].valid());}
            auto read=[&](const Operation& o){return vals[o.table-1];};
            auto apply=[&](const Operation& o){int& v=vals[o.table-1];v+=o.bonus-v*std::abs(o.bonus)/o.bound();return v;};
            check(p.execute(read,apply));check(p.applied==unsigned(__builtin_popcount(mask)));
            for(unsigned j=0;j<4;++j)check(vals[j]==((mask&(1u<<j))?p.ops[j].after:p.ops[j].before));
            check(build_plan(p,conf,depth,false,c)&&p.count==0&&p.execute(read,apply));
        }
    }
    Coordinates c{0,1,451,10,20,4,3,7094,5075,8053,4368};Plan p;
    check(build_plan(p,Config{15,100,true},8,true,c)&&p.ops[2].bonus==488&&p.ops[2].after==8411);
    check(build_plan(p,Config{4,25,true},8,true,c)&&p.ops[2].bonus==122&&p.ops[2].after==8143);
    c.cont=30001;check(!build_plan(p,Config{4,25,true},8,true,c));
    std::cout<<"H4A: 160000 masked plans, 160000 empty plans and certificate rejection tests passed\n";
}
