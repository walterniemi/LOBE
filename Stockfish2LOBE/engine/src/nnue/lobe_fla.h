// SPDX-License-Identifier: GPL-3.0-or-later
#ifndef LOBE_FLA_H_INCLUDED
#define LOBE_FLA_H_INCLUDED
#include <algorithm>
#include <array>
#include <cstddef>
#include <cstdint>

namespace Stockfish::Eval::NNUE::LobeFla {

// Separate instances for each feature family. Only initialized prefixes are read.
struct Delta {
    static constexpr std::size_t Capacity = 768;
    std::array<std::uint16_t, Capacity> removed, added;
    std::size_t nr = 0, na = 0;
    template<typename R, typename A>
    bool append(const R& r, const A& a) {
        if (r.size() > Capacity - nr || a.size() > Capacity - na) return false;
        for (auto x : r) removed[nr++] = x;
        for (auto x : a) added[na++] = x;
        return true;
    }
    std::size_t count() const { return nr + na; }
    void cancel() {
        std::sort(removed.begin(), removed.begin() + nr);
        std::sort(added.begin(), added.begin() + na);
        std::size_t i=0,j=0,r=0,a=0;
        while (i<nr || j<na) {
            if (j==na || (i<nr && removed[i]<added[j])) removed[r++]=removed[i++];
            else if (i==nr || added[j]<removed[i]) added[a++]=added[j++];
            else { ++i; ++j; }
        }
        nr=r; na=a;
    }
    bool equal(const Delta& other) const {
        return nr==other.nr && na==other.na
            && std::equal(removed.begin(),removed.begin()+nr,other.removed.begin())
            && std::equal(added.begin(),added.begin()+na,other.added.begin());
    }
};

enum class Kind : unsigned { Single, Catchup, Shared, Backward };

// Forward chains of exactly 2 or 3 transitions omit internal checkpoints.
// Refresh/backward and hybrid decisions use this shadow's own flags.
// This is a model of endpoint-only FLA-C, not live numerical state.
template<std::size_t Max>
struct Shadow {
    using Count = unsigned long long;
    std::array<std::array<bool,2>,Max> computed{}, omitted{};
    Count skipped=0, rematerialized=0, discarded=0, transitions=0;
    Count refresh=0, hybrid=0, forward=0, backward=0;
    void reset() {
        for (auto& s : omitted) for (bool b : s) discarded += b;
        computed = {}; omitted = {};
    }
    void push(std::size_t i) { computed[i]={}; omitted[i]={}; }
    void pop(std::size_t i) {
        for (bool b : omitted[i]) discarded += b;
        computed[i]={}; omitted[i]={};
    }
    void mark(std::size_t i, unsigned p) {
        rematerialized += omitted[i][p];
        omitted[i][p]=false; computed[i][p]=true;
    }
    void chain(unsigned p, std::size_t lo, std::size_t hi, Kind kind) {
        const auto n=hi-lo;
        transitions += n;
        if (kind==Kind::Backward) {
            backward += n;
            for (auto i=lo;i<hi;++i) mark(i,p);
            return;
        }
        forward += n;
        if (n>=2 && n<=3) {
            for (auto i=lo+1;i<hi;++i) {
                skipped += !omitted[i][p];
                omitted[i][p]=true;
            }
            mark(hi,p);
        } else for (auto i=lo+1;i<=hi;++i) mark(i,p);
    }
    template<typename Boundary, typename Hybrid>
    void evaluate(std::size_t last, Boundary boundary, Hybrid canHybrid) {
        std::array<std::size_t,2> anchor{};
        for (unsigned p=0;p<2;++p) {
            auto i=last;
            while (i && !computed[i][p] && !boundary(i,p)) --i;
            anchor[p]=i;
        }
        if (computed[anchor[0]][0] && computed[anchor[1]][1]) {
            auto shared=std::max(anchor[0],anchor[1]);
            for (unsigned p=0;p<2;++p) chain(p,anchor[p],shared,Kind::Catchup);
            for (unsigned p=0;p<2;++p) chain(p,shared,last,Kind::Shared);
        } else for (unsigned p=0;p<2;++p) {
            if (computed[anchor[p]][p]) chain(p,anchor[p],last,Kind::Single);
            else if (last && computed[last-1][p] && canHybrid(p)) {
                ++hybrid; mark(last,p);
            } else {
                ++refresh; mark(last,p);
                chain(p,anchor[p],last,Kind::Backward);
            }
        }
    }
};

} // namespace Stockfish::Eval::NNUE::LobeFla
#endif
