#pragma once
// Original owned passive source-coordinate prototype. This is not a plugin
// adapter. In particular, source raw values are not native SDK log values.
#include <array>
#include <cstddef>
#include <cstdint>
#include "frequency_history_codec.hpp"
#include <focus/frequency_notice.hpp>

namespace i011 {
using focus::controlDelivery::Trigger;
using focus::controlDelivery::EnteredBandUpdate;
using focus::controlDelivery::NotifyIntent;
using focus::controlDelivery::makeIntent;

// Explicit test-host policies, not assertions about a vendor or actual host.
// This host preserves every intent until its bounded queue is full. Actual
// duplicate coalescing, delivery route, timing and capacity remain unknown.
enum class HostPolicy : unsigned { ignore, normalEcho };
template<std::size_t Capacity = 4>
class FakeHost {
public:
    explicit FakeHost(HostPolicy selected) noexcept : policy(selected) {}
    bool receive(const NotifyIntent& intent) noexcept {
        if (!intent.notify) return true;
        ++received;
        if (policy == HostPolicy::ignore) return true;
        if (tail == Capacity) { ++overflow; return false; }
        pending[tail++] = intent.sourceFrameworkRaw;
        return true;
    }
    // An explicit later test action, with no sample/callback timing implied.
    // Only the echo policy can issue this ordinary public-cache setter. A
    // separate ordinary drain is still needed to change processor state.
    bool writeNext(i005::FrequencyHistory& destination) noexcept {
        if (policy != HostPolicy::normalEcho || head == tail) return false;
        const bool accepted = destination.writeRaw(pending[head++]);
        if (accepted) ++setterCalls;
        return accepted;
    }
    std::size_t pendingCount() const noexcept { return tail - head; }
    HostPolicy policy;
    unsigned received = 0, overflow = 0, setterCalls = 0;
private:
    std::array<float, Capacity> pending{};
    std::size_t head = 0, tail = 0;
};
}
