// SPDX-License-Identifier: GPL-3.0-or-later
#ifndef LOBE_RFC_LIVE_H_INCLUDED
#define LOBE_RFC_LIVE_H_INCLUDED

#include <algorithm>
#include <array>
#include <cstddef>
#include <cstdint>

namespace Stockfish::Eval::NNUE::LobeRfc {

// Only the active prefix is read or copied. No allocation, no tail clearing.
struct LiveSnapshot {
    static constexpr std::size_t Capacity = 256;
    std::array<std::uint16_t, Capacity> ids;
    std::size_t size = 0;

    LiveSnapshot() = default;
    LiveSnapshot(const LiveSnapshot& other) { *this = other; }
    LiveSnapshot& operator=(const LiveSnapshot& other) {
        if (this != &other) {
            size = other.size;
            std::copy_n(other.ids.begin(), size, ids.begin());
        }
        return *this;
    }

    template<bool Fast, typename Range>
    bool assign(const Range& range) {
        size = 0;
        for (auto id : range) {
            if (size == Capacity || id >= 64368U) {
                size = 0;
                return false;
            }
            ids[size++] = static_cast<std::uint16_t>(id);
        }
        if constexpr (Fast) {
            if (size <= 16) {
                for (std::size_t i = 1; i < size; ++i) {
                    auto x = ids[i];
                    auto j = i;
                    while (j && ids[j - 1] > x) {
                        ids[j] = ids[j - 1];
                        --j;
                    }
                    ids[j] = x;
                }
                return true;
            }
        }
        std::sort(ids.begin(), ids.begin() + size);
        return true;
    }
};

enum class Path { Zero, Delta, Rebuild };

// Lists must start empty and support push_back and size. Preserve duplicates.
template<bool Fast, typename List>
Path plan(bool valid, const LiveSnapshot& old, const LiveSnapshot& current,
          List& removed, List& added) {
    if (!valid) return Path::Rebuild;
    if constexpr (Fast)
        if (old.size == current.size
            && std::equal(old.ids.begin(), old.ids.begin() + old.size, current.ids.begin()))
            return Path::Zero;

    std::size_t i = 0, j = 0;
    while (i < old.size || j < current.size) {
        if (j == current.size || (i < old.size && old.ids[i] < current.ids[j]))
            removed.push_back(old.ids[i++]);
        else if (i == old.size || current.ids[j] < old.ids[i])
            added.push_back(current.ids[j++]);
        else {
            ++i;
            ++j;
        }
    }
    const auto n = removed.size() + added.size();
    if (!n) return Path::Zero;
    return n < current.size ? Path::Delta : Path::Rebuild;
}

}  // namespace Stockfish::Eval::NNUE::LobeRfc
#endif
