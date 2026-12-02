// Standalone arithmetic regression tests, no engine search.
#include "lobe_flow_gen3.h"
#include <cassert>
using namespace Stockfish::FlowGen3;
int main() {
    assert(adaptive(192,-1024,false,6,3));
    assert(!adaptive(192,-1024,false,12,3));
    assert(adaptive(160,-896,false,4,2));
    assert(!adaptive(736,-4096,true,4,2));
    assert(guardian(192,-1024,false,false,true));
    assert(!guardian(736,-4096,false,true,true));
    assert(!guardian(736,-4096,false,false,false));
    assert(!guardian(736,-4096,true,false,true));
    assert(budget(192,2,3));
    assert(!budget(192,3,4));
    assert(budget(224,3,4));
    assert(!budget(736,4,4));
    assert(phase_threshold(0)==128 && phase_threshold(8)==192 && phase_threshold(24)==320);
    assert(phase(160,-1024,false,4));
    assert(!phase(160,-1024,false,24));
    for(int d=1;d<=40;++d) for(int n=1;n<=40;++n) {
        assert(relieve(d,n,true,false)==(d<n?d+1:d));
        assert(relieve(d,n,true,true)==d);
        assert(relieve(d,n,false,false)==d);
        assert(adaptive_relation(d,2)<=adaptive_relation(d,20));
        assert(adaptive_relation(d,2)>=160 && adaptive_relation(d,20)<=448);
        assert(phase_threshold(d)>=128 && phase_threshold(d)<=320);
    }
}
