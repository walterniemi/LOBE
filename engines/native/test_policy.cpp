// Standalone policy-kernel regression test; no chess search.
#include "lobe_native_policy.h"
#include <cassert>
using namespace Stockfish::LobeNative;
int main() {
    for (int i=0;i<8;++i) for(int j=0;j<8;++j) {
        auto score=[](int x){ return relation(x&1,x&2,x&4); };
        const int d=relation_delta(i&1,i&2,i&4,j&1,j&2,j&4);
        assert(d==score(j)-score(i));
        assert(d>=-1024 && d<=1024);
    }
    for(int i=0;i<=200;++i) for(int j=0;j<=200;++j) {
        assert(risk_residual(i,j)==-risk_residual(j,i));
        assert(risk_residual(i,j)>=-96 && risk_residual(i,j)<=96);
    }
    Relief g;
    assert(!g.take(true,true,true,6,3,4,false));
    g.enabled=true;
    assert(!g.take(false,true,true,6,3,4,false));
    assert(!g.take(true,false,true,6,3,4,false));
    assert(!g.take(true,true,false,6,3,4,false));
    assert(!g.take(true,true,true,5,3,4,false));
    assert(!g.take(true,true,true,6,4,4,false));
    assert(!g.take(true,true,true,6,3,4,true));
    assert(g.take(true,true,true,6,3,4,false));
    assert(!g.take(true,true,true,7,3,4,false));
    g={};
    assert(!g.take(true,true,true,6,3,4,false));
}
