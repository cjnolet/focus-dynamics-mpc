#include <focus/dynamics.hpp>
#include <array>
#include <cmath>
#include <cstdint>
#include <cstring>
#include <iostream>
#include <limits>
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
                // Requested neutral controls do not imply a literal dry-wire
                // synthesis or zero measured trim. Derive the guarded result
                // from processed Output, source readback and its epsilon bound.
                const double trim=core.quickMatchOffsetDb();
                const double ratio=std::pow(10.,trim*.05);
                const double base=core.outputTarget(p.output).db;
                const float expected=std::abs(ratio-1.)<=double(std::numeric_limits<float>::epsilon())?
                    p.output:float(std::clamp(base+trim,-30.,24.));
                double proposal=0.;require(core.previewQuickMatch64(p,proposal),"processed neutral route has no valid proposal");
                core.quickMatch(p);
                require(bits(p.output)==bits(expected),"neutral result differs from processed source trim law");
                require(proposal==(std::abs(ratio-1.)<=double(std::numeric_limits<float>::epsilon())?base:std::clamp(base+trim,-30.,24.)),"public64 neutral preview disagrees");
                std::cout<<"neutral rate="<<rate<<" partition="<<partition<<" mix="<<mix<<" requested_bits="<<before<<" trim="<<trim<<" actual_bits="<<bits(p.output)<<'\n';
                ++neutral;

                // A caller can pass a newly requested Output before processing
                // any audio. Earlier equal powers cannot grant that request a
                // neutral no-op, even though the old gain has settled.
                p.output = 9.f;
                core.quickMatch(p);
                require(p.output==9.f, "unprocessed Output guard failed");
                ++freshRequests;
                p.output = 9.f;
                render(core, p, rate, 1, position, partition);
                const double unsettledBase=core.outputTarget(p.output).db;
                const double unsettledTrim=core.quickMatchOffsetDb();
                core.quickMatch(p);
                require(p.output==float(std::clamp(unsettledBase+unsettledTrim,-30.,24.)),"processed unsettled correction violates source trim law");
                ++unsettledRequests;

                // Real level errors retain bank authority.
                core.reset(); position = 0; p.output = -6.f;
                render(core, p, rate, rate / 2, position, partition);
                const double audibleTrim=core.quickMatchOffsetDb();
                core.quickMatch(p);
                require(p.output==float(std::clamp(-6.+audibleTrim,-30.,24.)),"audible mismatch correction differs from source observer");
                require(p.output!=-6.f,"real gain mismatch produced no correction");
                ++audibleMismatch;

                // Returning the knob to neutral does not erase the actual
                // recent Output history after only one audio block.
                core.reset(); position = 0; p.output = -6.f;
                render(core, p, rate, rate / 2, position, partition);
                p.output = zero;
                render(core, p, rate, 128, position, partition);
                const double historyBase=core.outputTarget(p.output).db;
                const double historyTrim=core.quickMatchOffsetDb();
                core.quickMatch(p);
                require(p.output==float(std::clamp(historyBase+historyTrim,-30.,24.)),"history correction violates source trim law");
                require(bits(p.output)!=bits(zero),"recent Output history was ignored");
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
