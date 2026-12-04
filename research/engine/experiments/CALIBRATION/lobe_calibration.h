// CALIBRATION RD-003 v2: integer residual magnitude, not a variance estimator.
#ifndef LOBE_CALIBRATION_H_INCLUDED
#define LOBE_CALIBRATION_H_INCLUDED
#include <array>
#include <cstddef>
#include <cstdint>
#ifdef LOBE20_COUNT
#include <iostream>
#endif

namespace LobeCalibration {
constexpr std::size_t Size = 16384;
constexpr int Scale = 16, MaxError = 1024, Divisor = 8;
constexpr int error(int search, int corrected) {
    const std::int64_t d = std::int64_t(search) - corrected;
    const std::int64_t a = d < 0 ? -d : d;
    return int(a > MaxError ? MaxError : a);
}
constexpr int next(int old, int err) {
    // Signed C++ division truncates toward zero. Inputs are bounded.
    return old + (Scale * err - old) / Divisor;
}
struct Memory {
    std::array<std::int16_t, Size> res{};
    static constexpr std::size_t index(std::uint64_t key) { return key & (Size - 1); }
    void clear() { res.fill(0); }
    int magnitude(std::uint64_t key) const { return res[index(key)] / Scale; }
    void update(std::uint64_t key, int err) {
        auto& v = res[index(key)];
        v = std::int16_t(next(v, err));
    }
};
static_assert(sizeof(Memory) == 32768, "Frozen per-worker memory budget");
#ifdef LOBE20_COUNT
struct Counters {
    std::uint64_t updates=0, applied=0, rescued=0, sum_u=0;
    std::uint64_t razor_applied=0, razor_rescued=0;
    std::uint64_t quiet_applied=0, quiet_rescued=0;
    std::uint64_t q_applied=0, q_rescued=0;
    std::array<std::uint64_t, 5> n{}, pred{}, obs{}, absolute_error{};
    void observe(int u, int err) {
        ++updates;
        const unsigned b = u < 64 ? 0 : u < 128 ? 1 : u < 256 ? 2 : u < 512 ? 3 : 4;
        ++n[b]; pred[b] += u; obs[b] += err;
        absolute_error[b] += u > err ? u - err : err - u;
    }
    void consume(int site, int u, int margin, bool flip) {
        if (!margin) return;
        ++applied; sum_u += u;
        if (flip) ++rescued;
        if (site == 0) { ++razor_applied; razor_rescued += flip; }
        if (site == 1) { ++quiet_applied; quiet_rescued += flip; }
        if (site == 2) { ++q_applied; q_rescued += flip; }
    }
    void add(const Counters& c) {
        updates+=c.updates; applied+=c.applied; rescued+=c.rescued; sum_u+=c.sum_u;
        razor_applied+=c.razor_applied; razor_rescued+=c.razor_rescued;
        quiet_applied+=c.quiet_applied; quiet_rescued+=c.quiet_rescued;
        q_applied+=c.q_applied; q_rescued+=c.q_rescued;
        for (unsigned i=0;i<5;++i) {
            n[i]+=c.n[i]; pred[i]+=c.pred[i]; obs[i]+=c.obs[i];
            absolute_error[i]+=c.absolute_error[i];
        }
    }
    void emit() const {
        std::cerr << "LOBE20 updates=" << updates << " applied=" << applied
                  << " rescued=" << rescued << " sum_u=" << sum_u
                  << " razor_applied=" << razor_applied << " razor_rescued=" << razor_rescued
                  << " quiet_applied=" << quiet_applied << " quiet_rescued=" << quiet_rescued
                  << " q_applied=" << q_applied << " q_rescued=" << q_rescued;
        for (unsigned i=0;i<5;++i)
            std::cerr << " bin" << i << "_n=" << n[i]
                      << " bin" << i << "_pred=" << pred[i]
                      << " bin" << i << "_obs=" << obs[i]
                      << " bin" << i << "_ae=" << absolute_error[i];
        std::cerr << std::endl;
    }
};
#endif
} // namespace LobeCalibration
#endif
