// SPDX-License-Identifier: GPL-3.0-or-later
#include "lobe_scr.h"
#include <cstdlib>
#include <iostream>
#include <random>
using namespace Stockfish::Search::LobeScr;
static void check(bool b){if(!b)std::abort();}
int main(){
    Controller c;
    c.reset(true,100000,19);
    c.observe(7,4,true); c.observe(7,4,true); c.observe(7,5,false);
    check(c.support(7)==1 && !c.support(8));
    check(!c.admit<Policy::MemoryGap>(7,6,2,3,4,100,67,5000,true));
    check(!c.admit<Policy::MemoryGap>(7,6,2,3,4,100,68,90001,true));
    check(c.admit<Policy::MemoryGap>(7,6,2,3,4,100,68,90000,true));
    check(!c.admit<Policy::MemoryGap>(7,7,2,3,4,100,100,90000,true));
    check(c.event.support==1 && c.event.original==68 && c.matched==1);
    c.reset(true,100000,19); check(!c.support(7));
    for(unsigned i=1;i<=257;++i)c.observe(i,4,true);
    check(c.overflow && !c.admit<Policy::Gap>(7,6,2,3,4,100,100,5000,true));
    std::mt19937 rng(19029);
    for(unsigned i=0;i<10000;++i){
        const bool on=rng()%2, valid=rng()%2, prior=rng()%2;
        const int it=rng()%15, order=rng()%5, d=rng()%7, n=rng()%7;
        const int a=int(rng()%100)-50, v=int(rng()%100)-50;
        const Count budget=25000+rng()%100000, nodes=rng()%130000;
        const bool common=on&&valid&&it>=6&&order>=2&&d>=1&&d<n&&v<=a&&budget>=50000&&nodes<budget&&budget-nodes>=5000&&budget-nodes>=budget/10;
        c.reset(on,budget,19); c.observe(7,3,prior);
        check(c.admit<Policy::Gap>(7,it,order,d,n,a,v,nodes,valid)==(common&&a-v<=32));
        c.reset(on,budget,19); c.observe(7,3,prior);
        check(c.admit<Policy::Memory>(7,it,order,d,n,a,v,nodes,valid)==(common&&prior));
        c.reset(on,budget,19); c.observe(7,3,prior);
        check(c.admit<Policy::MemoryGap>(7,it,order,d,n,a,v,nodes,valid)==(common&&prior&&a-v<=32));
        Controller b; c.reset(on,budget,i); b.reset(on,budget,i);
        bool x=c.admit<Policy::Random>(7,it,order,d,n,a,v,nodes,valid);
        bool y=b.admit<Policy::Random>(7,it,order,d,n,a,v,nodes,valid);
        check(x==y && (!x||common));
    }
    std::cout<<"SCR-R1: 40000 policy checks plus lifecycle and boundary tests passed\n";
}
