#include <focus/dynamics.hpp>
#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>
#include <cstring>
#include <iomanip>
#include <iostream>
#include <limits>
#include <string>

namespace {

// Independently written from the public PCG XSL-RR 128/64 equations:
// state = state * multiplier + increment (mod 2^128), then rotate high^low.
// See https://www.pcg-random.org/. The initial state/stream below are the
// sparse result of NumPy PCG64(891722894).state; no audio fixture is stored.
class Pcg64 {
public:
    std::uint64_t next() noexcept {
        state_ = state_ * join(0x2360ed051fc65da4ULL, 0x4385df649fccf645ULL)
                 + join(0x593e1c91d4a343dcULL, 0x31cd6f5222a985edULL);
        const std::uint64_t x = std::uint64_t(state_ >> 64) ^ std::uint64_t(state_);
        const unsigned rotation = unsigned(state_ >> 122);
        return (x >> rotation) | (x << ((-rotation) & 63u));
    }

    double uniform() noexcept {
        return 2. * (double(next() >> 11) * 0x1.0p-53) - 1.;
    }

private:
    using Wide = __uint128_t;
    static constexpr Wide join(std::uint64_t high, std::uint64_t low) noexcept {
        return (Wide(high) << 64) | Wide(low);
    }
    Wide state_ = join(0xc32a552a3a3e8770ULL, 0x63bb0d594d5ff072ULL);
};

// Preserve the procedural generator's rounded products on FMA-capable hosts.
// This affects the input generator only, not the DSP under test.
double roundedProduct(double a, double b) noexcept {
    volatile double product = a * b;
    return product;
}

class ColoredStereo {
public:
    void next(float& left, float& right) noexcept {
        // Direct-form-II one-pole ordering matches lfilter([.15],[1,-.85]).
        const double z0 = roundedProduct(.15, random_.uniform()) + tail_[0];
        const double z1 = roundedProduct(.15, random_.uniform()) + tail_[1];
        tail_[0] = roundedProduct(.85, z0);
        tail_[1] = roundedProduct(.85, z1);
        left = float(roundedProduct(.16, z0) + roundedProduct(.04, z1));
        right = float(roundedProduct(.13, z1) - roundedProduct(.03, z0));
    }

private:
    Pcg64 random_;
    std::array<double, 2> tail_{};
};

template<class Bits, class Value>
Bits bits(Value value) noexcept {
    static_assert(sizeof(Bits) == sizeof(Value));
    Bits result;
    std::memcpy(&result, &value, sizeof(result));
    return result;
}

// Optional mathematical oracle diagnostics, not required by CTest. The normal
// test creates no files and holds at most one 128-frame stereo block.
void oracle() {
    std::cout << "{\"raw\":[";
    Pcg64 raw;
    for (int i = 0; i < 64; ++i) {
        if (i) std::cout << ',';
        std::cout << raw.next();
    }
    std::cout << "],\"uniform_bits\":[";
    Pcg64 uniform;
    for (int i = 0; i < 64; ++i) {
        if (i) std::cout << ',';
        std::cout << bits<std::uint64_t>(uniform.uniform());
    }
    std::cout << "],\"colored_bits\":[";
    ColoredStereo colored;
    for (int i = 0; i < 32; ++i) {
        float l, r;
        colored.next(l, r);
        if (i) std::cout << ',';
        std::cout << bits<std::uint32_t>(l) << ',' << bits<std::uint32_t>(r);
    }
    std::cout << "]}\n";
}

struct Result {
    int rate = 0;
    double ratio = 0.;
    double peak = 0.;
    bool finite = true;
    bool latencyZero = true;
    bool passed = false;
};

Result check(int rate) {
    ColoredStereo input;
    focus::Dynamics processor;
    processor.prepare(float(rate));
    focus::Parameters p;
    p.bypass = false;
    p.threshold = -24.f;
    p.auto_gain = false;
    p.output = -6.f;
    p.speed = 23.7f;
    p.knee = focus::Knee::Soft;
    p.priority = 0.f;
    p.tilt = 0.f;
    p.mix = 100.f;
    p.priority_freq = 1000.f;
    p.priority_type = focus::PriorityType::Bell;
    p.priority_on_off = false;

    std::array<float, 128> left{}, right{};
    double recent = 0., future = 0.;
    std::uint64_t recentCount = 0, futureCount = 0;
    Result result;
    result.rate = rate;
    result.latencyZero = processor.latencySamples() == 0;
    for (int offset = 0; offset < 11 * rate; offset += int(left.size())) {
        const int count = std::min(int(left.size()), 11 * rate - offset);
        for (int i = 0; i < count; ++i) input.next(left[i], right[i]);
        processor.process(left.data(), right.data(), std::size_t(count), p);
        for (int i = 0; i < count; ++i) {
            const int frame = offset + i;
            for (float sample : {left[i], right[i]}) {
                const double value = sample;
                result.finite = result.finite && std::isfinite(value);
                result.peak = std::max(result.peak, std::abs(value));
                if (frame >= 8 * rate && frame < 9 * rate) {
                    recent += value * value;
                    ++recentCount;
                }
                if (frame >= 10 * rate) {
                    future += value * value;
                    ++futureCount;
                }
            }
        }
    }
    result.latencyZero = result.latencyZero && processor.latencySamples() == 0;
    const double recentPower = recent / double(recentCount);
    const double futurePower = future / double(futureCount);
    result.ratio = futurePower / recentPower;
    // A stationary input must not develop a late self-generated burst.
    // This broad bound permits ordinary random level variation.
    result.passed = result.finite && result.latencyZero && std::isfinite(result.ratio)
                    && recentPower > 0. && result.ratio <= 1.2;
    return result;
}

} // namespace

int main(int argc, char** argv) {
    static_assert(sizeof(float) == 4 && sizeof(double) == 8);
    static_assert(std::numeric_limits<float>::is_iec559 && std::numeric_limits<double>::is_iec559);
    if (argc == 2 && std::string(argv[1]) == "--oracle") {
        oracle();
        return 0;
    }
    if (argc != 1) {
        std::cerr << "Usage: focus_live_stability_test [--oracle]\n";
        return 2;
    }
    bool passed = true;
    std::cout << std::setprecision(17) << "{\"cases\":[";
    bool first = true;
    for (int rate : {44100, 48000, 96000}) {
        const auto result = check(rate);
        if (!first) std::cout << ',';
        first = false;
        passed = passed && result.passed;
        std::cout << "{\"rate\":" << rate
                  << ",\"future_recent_output_power_ratio\":" << result.ratio
                  << ",\"peak_output\":" << result.peak
                  << ",\"finite\":" << (result.finite ? "true" : "false")
                  << ",\"zero_reported_latency\":" << (result.latencyZero ? "true" : "false")
                  << ",\"passed\":" << (result.passed ? "true" : "false") << '}';
    }
    std::cout << "],\"passed\":" << (passed ? "true" : "false")
              << ",\"audio_files_created\":0,\"maximum_materialized_audio_frames\":128}\n";
    return passed ? 0 : 1;
}
