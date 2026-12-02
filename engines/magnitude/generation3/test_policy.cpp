#include "qimo.h"
#include <cassert>
#include <cstdlib>
using namespace Stockfish::Qimo;
int main() {
    for (int p=0;p<2;++p) for (int a=0;a<2;++a) {
        const int base=448*(p+a);
        for (int b=0;b<2;++b) for (int c=0;c<2;++c) {
            assert(bastion(p,a,b,c)==(c?base/2:b?base*5/4:base));
            assert(escape(p,a,b,c)==base+256*(b-c));
        }
        for (int b=0;b<=2;++b) for (int c=0;c<=2;++c) {
            assert(vector(p,b,c)>=-896 && vector(p,b,c)<=1344);
            assert(vector(p,b,c)-vector(p,c,b)==896*(c-b));
        }
        assert(fork(p,a,false)==base);
        assert(fork(p,a,true)==448*p+640);
        for(int rank=1;rank<=8;++rank) {
            assert(horizon(rank,false,false,a)==448*a);
            assert(horizon(rank,true,true,a)==448*a);
            assert(relay(rank,false,a)==448*a);
            assert(horizon(rank,true,false,a)>=448*a);
            assert(relay(rank,true,a)>=448*a);
        }
    }
    for (int sq=0;sq<64;++sq) for (int w=0;w<2;++w) {
        std::uint64_t expected=0;
        for(int t=0;t<64;++t)
            if(std::abs(t%8-sq%8)<=1 && (w?t/8>sq/8:t/8<sq/8))
                expected |= std::uint64_t(1)<<t;
        assert(corridor(sq,w)==expected);
    }
    assert(corridor(-1,true)==0 && corridor(64,false)==0);
    assert(horizon(7,true,false,true)==896);
    assert(relay(7,true,true)==1024);
}
