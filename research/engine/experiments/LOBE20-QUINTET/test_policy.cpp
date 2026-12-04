#include "lobe20.h"
#include <cassert>
int main(){
    using namespace Stockfish::Lobe20;
    for(int g: {-7183,-1,0,7183})
        for(int a: {-30000,0,2048,30000})
            for(int b: {-30000,0,2048,30000})
                assert(score(g,a,b)==(2236*g+1160*a+1082*b)/1024);
    assert(dissent(-2000,1024,1024,score(-2000,1024,1024)));
    assert(!dissent(-2000,1023,1024,-1));
    assert(relief(1024,1024)==512 && relief(3072,3072)==1024);
    for(int r=1024;r<16000;++r)
        for(int p: {512,513,768,1024})
            assert(crosses(r,p)==(r/1024-(r-p)/1024==1));
    for(int d=2;d<30;++d)for(int r=1;r<20;++r)
        for(bool w:{false,true})for(bool s:{false,true}){
            assert(hindsight(d+1,r,w,s)-hindsight(d,r,w,s)==1);
            int q=hindsight(d+1,r-1,w,s)-hindsight(d,r,w,s);
            assert(q>=0&&q<=2);
        }
    assert(hindsight(2,2,true,true)-hindsight(1,2,true,true)==0);
}
