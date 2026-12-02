// SPDX-License-Identifier: GPL-3.0-or-later
#ifndef LOBE_RFC_H_INCLUDED
#define LOBE_RFC_H_INCLUDED

#include <algorithm>
#include <array>
#include <chrono>
#include <cstddef>
#include <cstdint>
#include <cstdio>

namespace Stockfish::Eval::NNUE::LobeRfc {

// Sorted multiset: repeated indices are intentional. No allocation.
struct Snapshot {
    static constexpr std::size_t Capacity = 256;
    std::array<std::uint16_t, Capacity> ids{};
    std::size_t size = 0;

    template<typename Range>
    bool assign(const Range& range) {
        size = 0;
        for (auto id : range) {
            if (size == Capacity || id >= 64368U) {
                size = 0;
                return false;
            }
            ids[size++] = static_cast<std::uint16_t>(id);
        }
        std::sort(ids.begin(), ids.begin() + size);
        return true;
    }
};

struct Delta {
    Snapshot removed, added;
    std::size_t count() const { return removed.size + added.size; }
};

inline Delta difference(const Snapshot& old, const Snapshot& current) {
    Delta result;
    std::size_t i = 0, j = 0;
    while (i < old.size || j < current.size) {
        if (j == current.size || (i < old.size && old.ids[i] < current.ids[j]))
            result.removed.ids[result.removed.size++] = old.ids[i++];
        else if (i == old.size || current.ids[j] < old.ids[i])
            result.added.ids[result.added.size++] = current.ids[j++];
        else {
            ++i;
            ++j;
        }
    }
    return result;
}

// Profiling only: snapshots follow cache lifetime; no evaluation changes.
struct Profile {
    using Clock = std::chrono::steady_clock;
    using Count = unsigned long long;
    struct Slot { Snapshot snapshot; bool valid = false; };
    std::array<Slot, 4> slots{};
    Count evaluations = 0, refreshes = 0, warm = 0, rejected = 0;
    Count fullVectors = 0, deltaVectors = 0, chosenVectors = 0;
    Count beneficial = 0, refreshNs = 0, shadowNs = 0;

    void invalidate() { for (auto& slot : slots) slot.valid = false; }

    template<typename Range>
    void observe(unsigned perspective, unsigned square, const Range& active,
                 Clock::time_point start) {
        const auto end = Clock::now();
        ++refreshes;
        refreshNs += static_cast<Count>(
          std::chrono::duration_cast<std::chrono::nanoseconds>(end - start).count());
        Slot& slot = slots[2 * perspective + ((square & 4U) != 0)];
        Snapshot current;
        if (!current.assign(active)) {
            ++rejected;
            slot.valid = false;
        } else {
            fullVectors += current.size;
            std::size_t chosen = current.size;
            if (slot.valid) {
                ++warm;
                const auto count = difference(slot.snapshot, current).count();
                deltaVectors += count;
                if (count < current.size) {
                    ++beneficial;
                    chosen = count;
                }
            }
            chosenVectors += chosen;
            slot.snapshot = current;
            slot.valid = true;
        }
        shadowNs += static_cast<Count>(
          std::chrono::duration_cast<std::chrono::nanoseconds>(Clock::now() - end).count());
    }

    ~Profile() {
        if (!evaluations && !refreshes) return;
        std::fprintf(stderr,
          "LOBE_RFC_PROFILE evaluations=%llu refreshes=%llu warm=%llu rejected=%llu "
          "full_vectors=%llu warm_delta_vectors=%llu min_vectors=%llu beneficial=%llu "
          "refresh_ns=%llu shadow_ns=%llu\n",
          evaluations, refreshes, warm, rejected, fullVectors, deltaVectors,
          chosenVectors, beneficial, refreshNs, shadowNs);
    }
};

}  // namespace Stockfish::Eval::NNUE::LobeRfc
#endif
