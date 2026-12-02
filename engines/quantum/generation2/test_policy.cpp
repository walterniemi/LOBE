// Standalone arithmetic tests; no engine search.
#include "lobe_qrel_gen2.h"
#include <cassert>
#include <initializer_list>
using namespace Stockfish::QrelGen2;
int main() {
    for(auto t : {Geometry::Pawn,Geometry::Bishop,Geometry::Rook}) {
        for(int i=0;i<=4;++i) for(int s=0;s<2;++s) for(int r=0;r<2;++r) {
            const int a=geometry(t,i,s,r);
            assert(a==geometry(t,i>2?2:i,s,r));
            assert(geometry(t,i,s,true)<=geometry(t,i,s,false));
            assert(geometry(t,i,true,r)>=geometry(t,i,false,r));
            for(int j=0;j<=4;++j)
                assert(bounded(geometry(t,j,s,r)-a)==-bounded(a-geometry(t,j,s,r)));
        }
    }
    assert(cooperation(0)==0 && cooperation(1)==96 && cooperation(2)==160);
    for(int a=-736;a<=736;++a) for(int c=-160;c<=160;++c) {
        assert(coherence_correction(a,c,false)==c);
        int adjustment=coherence_correction(a,c,true);
        assert(adjustment>=-512&&adjustment<=512);
        if(a+c<=0)assert(adjustment==c);
        if(a+c>0&&a<=512)assert(a+adjustment<=0);
    }
    assert(disagreement(192,-1024,false));
    assert(!disagreement(191,-1024,false));
    assert(!disagreement(192,-1023,false));
    assert(!disagreement(512,-4096,true));
    for(int d=1;d<20;++d) for(int n=1;n<20;++n) {
        assert(relieved_depth(d,n,true,false)==(d<n?d+1:d));
        assert(relieved_depth(d,n,true,true)==d);
        assert(relieved_depth(d,n,false,false)==d);
    }
}
