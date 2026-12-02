#include "qimo.h"
#include <cassert>
#include <cstdlib>
using namespace Stockfish::Qimo;
int main() {
    for (int sq=0; sq<64; ++sq) for (int white=0; white<2; ++white) {
        std::uint64_t expected=0;
        for (int t=0; t<64; ++t)
            if (std::abs(t%8-sq%8)<=1 && (white?t/8>sq/8:t/8<sq/8))
                expected |= std::uint64_t(1)<<t;
        assert(corridor(sq,white)==expected);
    }
    assert(corridor(-1,true)==0 && corridor(64,false)==0);
    for (int rank=1; rank<=8; ++rank) for (int p=0; p<2; ++p)
        for (int a=0; a<2; ++a) {
            const int advance=rank==7?576:rank==6?288:rank==5?128:0;
            const int base=relay(rank,p,a);
            assert(base==448*a+p*advance);
            for (int s=0; s<2; ++s) for (int d=0; d<2; ++d) {
                const int v=relay_bastion(base,s,d);
                assert(v>=0 && v<=1280);
                assert(v==(d?base/2:s?base*5/4:base));
                if (!base) assert(v==0);
            }
        }
    assert(relay_bastion(relay(7,true,true),true,false)==1280);
    assert(relay_bastion(relay(7,true,true),true,true)==512);
}
