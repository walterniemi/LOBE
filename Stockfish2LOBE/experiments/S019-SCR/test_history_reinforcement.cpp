#include "lobe_history_reinforcement.h"
#include <iostream>
#include <random>
#include <string>
using namespace Stockfish::Search::LobeHistoryReinforcement;
void check(bool x){if(!x)std::abort();}
int main(){
    std::mt19937 rng(19049);
    for(int i=0;i<10000;++i){
        int x=int(rng()%14367)-7183,y=int(rng()%60001)-30000,b=int(rng()%20001)-10000;
        Operation a{1,0,17,0,x,b,0};a.after=a.updated();
        Operation c{3,780,4,3,y,b,0};c.after=c.updated();
        Operation d=a;d.before=a.after;d.after=d.updated();
        for(unsigned mask=0;mask<16;++mask){
            Plan p; p.parsed=true;p.count=3;p.mask=mask;p.ops[0]=a;p.ops[1]=c;p.ops[2]=d;
            int m=x,n=y;auto read=[&](const Operation& o){return o.table==1?m:n;};
            auto apply=[&](const Operation& o){int& v=o.table==1?m:n;int D=o.bound(),bc=std::max(-D,std::min(D,o.bonus));v+=bc-v*std::abs(bc)/D;return v;};
            check(p.execute(read,apply));check(m==((mask&1)?d.after:x)&&n==((mask&4)?c.after:y));
            check(p.applied==2*unsigned(bool(mask&1))+unsigned(bool(mask&4)));
            p=Plan{};p.parsed=true;p.mask=15;p.count=2;p.ops[0]=a;p.ops[1]=c;m=x;n=y+1;
            check(!p.execute(read,apply)&&m==x&&n==y+1&&!p.validated&&p.applied==0);
        }
    }
    Plan p;check(p.parse("15 1 1 0 451 0 7094 695 7103"));check(!p.parse("15 1 1 0 451 0 7094 695 7104"));
    check(!p.parse("16 0")&&!p.parse("15 33")&&!p.parse("0 0 extra")&&!p.parse(nullptr));check(p.parse("0 0"));
    std::cout<<"H1: 160000 mask transactions and 160000 rejection checks passed\n";
}
