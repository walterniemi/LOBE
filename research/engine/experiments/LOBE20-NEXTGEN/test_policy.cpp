#include "lobe20.h"
#include <cassert>
#include <initializer_list>
int main(){
    using namespace Stockfish::Lobe20;
    for(int a: {-30000,-1,0,1,1024,30000})
        for(int b: {-30000,-1,0,1,1024,30000})
            assert(consensus(a,b)==(a>0 && b>0));
    for(int n=2;n<64;++n)
        for(int d=1;d<=n;++d)
            assert(economy(n,d)==(d<=n-2));
    for(int d=-20;d<20;++d)
        for(int delta=-113;delta<=224;++delta)
            assert(salvage(d,delta)==(d<12 && delta>=0 && delta<112));
    for(bool lower:{false,true})
        for(int v=-10;v<=10;++v)
            for(int beta=-10;beta<=10;++beta)
                assert(surprise(lower,v,beta)==(lower && v>=beta));
    for(int r=1;r<20;++r)for(int d=2;d<20;++d)
        for(bool w:{false,true})for(bool s:{false,true})
            assert(hindsight(d+1,r,w,s)-hindsight(d,r,w,s)==1);
    for(int g: {-7183,-1,0,7183})for(int a: {-30000,0,30000})for(int b: {-30000,0,30000})
        assert(score(g,a,b)==(2236*g+1160*a+1082*b)/1024);
    assert(relief(1024,1024)==512 && relief(3072,3072)==1024);
    static_assert(optionalityWindow==2);
#ifdef LOBE20_OFF
    static_assert(!enabled && !successorEnabled && !pruneEnabled);
#elif defined(LOBE20_SUCCESSOR_OFF)
    static_assert(enabled && !successorEnabled);
#else
    static_assert(enabled && successorEnabled);
#endif
#ifdef LOBE20_COUNT
    reset();add(successor_changed,2);assert(counters[successor_changed]==2);
#endif
}
