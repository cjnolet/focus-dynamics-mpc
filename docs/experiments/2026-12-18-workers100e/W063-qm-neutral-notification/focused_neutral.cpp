#include <focus/dynamics.hpp>
#include <array>
#include <cmath>
#include <cstdint>
#include <cstring>
#include <iostream>
#include <stdexcept>

namespace {
void require(bool value, const char* message) {
    if (!value) throw std::runtime_error(message);
}
std::uint32_t bits(float value) {
    std::uint32_t result;
    std::memcpy(&result, &value, sizeof(result));
    return result;
}
void render(focus::Dynamics& core, focus::Parameters p, int rate, int frames,
            int& position, int partition = 128) {
    std::array<float, 128> left{}, right{};
    for (int at = 0; at < frames;) {
        const int count = std::min(partition, frames - at);
        for (int i = 0; i < count; ++i) {
            const double t = double(position + i) / rate;
            left[i] = float(.08 * std::sin(6.283185307179586 * 997 * t));
            right[i] = float(.06 * std::sin(6.283185307179586 * 613 * t + .2));
        }
        core.process(left.data(), right.data(), count, p);
        for (int i = 0; i < count; ++i)
            require(std::isfinite(left[i]) && std::isfinite(right[i]), "nonfinite audio");
        at += count;
        position += count;
    }
}
}

int main() {
    try {
        unsigned neutral = 0, freshRequests = 0, unsettledRequests = 0;
        unsigned audibleMismatch = 0, history = 0, reset = 0;
        // The SDK uses binary32 normalized/plain conversions for the Output
        // range. This exact host conversion leaves a tiny positive plain value.
        volatile float normalizedZero = (0.f + 30.f) / 54.f;
        const float sdkZero = -30.f + normalizedZero * 54.f;
        require(sdkZero != 0.f, "host-roundtrip fixture became exact zero");
        for (int rate : {44100, 48000, 96000}) for (int partition : {37, 128})
            for (float mix : {35.f, 100.f}) for (float zero : {0.f, sdkZero}) {
                focus::Parameters p;
                p.threshold = 0.f; p.auto_gain = false; p.priority_on_off = false;
                p.output = zero; p.mix = mix;
                focus::Dynamics core;
                core.prepare(float(rate));
                int position = 0;
                render(core, p, rate, rate / 2, position, partition);
                const auto before = bits(p.output);
                core.quickMatch(p);
                require(bits(p.output) == before, "settled neutral click moved Output");
                ++neutral;

                // A caller can pass a newly requested Output before processing
                // any audio. Earlier equal powers cannot grant that request a
                // neutral no-op, even though the old gain has settled.
                p.output = 9.f;
                core.quickMatch(p);
                require(std::abs(p.output) < .1f, "new unprocessed Output was preserved");
                ++freshRequests;
                p.output = 9.f;
                render(core, p, rate, 1, position, partition);
                core.quickMatch(p);
                require(std::abs(p.output) < .1f, "new unsettled Output was preserved");
                ++unsettledRequests;

                // Real level errors retain bank authority.
                core.reset(); position = 0; p.output = -6.f;
                render(core, p, rate, rate / 2, position, partition);
                core.quickMatch(p);
                require(std::abs(p.output) < .1f, "audible level mismatch was preserved");
                ++audibleMismatch;

                // Returning the knob to neutral does not erase the actual
                // recent Output history after only one audio block.
                core.reset(); position = 0; p.output = -6.f;
                render(core, p, rate, rate / 2, position, partition);
                p.output = zero;
                render(core, p, rate, 128, position, partition);
                core.quickMatch(p);
                require(bits(p.output) != bits(zero), "recent Output history was ignored");
                ++history;

                core.reset(); p.output = 9.f;
                core.quickMatch(p);
                require(p.output == 9.f, "reset guard moved Output");
                require(core.latencySamples() == 0, "API latency changed");
                ++reset;
            }
        std::cout << "{\"all_pass\":true,\"neutral\":" << neutral
                  << ",\"unprocessed_requests\":" << freshRequests
                  << ",\"unsettled_requests\":" << unsettledRequests
                  << ",\"audible_mismatch\":" << audibleMismatch
                  << ",\"recent_output_history\":" << history
                  << ",\"reset\":" << reset << ",\"audio_retained\":false}\n";
        return 0;
    } catch (const std::exception& error) {
        std::cerr << error.what() << '\n';
        return 1;
    }
}
