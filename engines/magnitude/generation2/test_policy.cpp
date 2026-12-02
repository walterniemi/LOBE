#include "qimo.h"
#include <cassert>
#include <climits>
using namespace Stockfish::Qimo;
static_assert(promotion(true, false) == 576);
static_assert(attack(false, true) == 576);
static_assert(promotion(true, true) == attack(true, true));
static_assert(history(true, true, INT_MIN) == 1344);
static_assert(history(true, true, INT_MAX) == 448);
static_assert(history(false, false, INT_MIN) == 0);
static_assert(directional(true, true, true, true) == 1216);
int main() {
    for (int p=0;p<=1;++p) for (int a=0;a<=1;++a) {
        const int base=448*(p+a);
        assert(history(p,a,0)==base);
        int previous=history(p,a,INT_MIN);
        for(int h=-5000;h<=5000;++h) {
            const int v=history(p,a,h);
            assert(v>=base/2 && v<=base*3/2 && v<=previous);
            previous=v;
        }
        assert(promotion(p,a)>=0 && promotion(p,a)<=896);
        assert(attack(p,a)>=0 && attack(p,a)<=896);
    }
    assert(directional(false,false,false,false)==0);
    assert(directional(false,true,false,false)==320);
    assert(directional(false,false,true,false)==576);
    assert(directional(false,true,false,true)==768);
    assert(directional(false,false,true,true)==768);
}
