#include <focus/dynamics.hpp>
#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>
#include <cstring>
#include <iomanip>
#include <iostream>
#include <stdexcept>

namespace {
constexpr double pi = 3.1415926535897932384626433832795;
constexpr std::array<int, 3> clicks{{5, 7, 9}};
void require(bool condition, const char* message) {
    if (!condition) throw std::runtime_error(message);
}
bool sameOtherControls(const focus::Parameters& a, const focus::Parameters& b) {
    return a.bypass == b.bypass && a.threshold == b.threshold && a.auto_gain == b.auto_gain &&
        a.speed == b.speed && a.knee == b.knee && a.priority == b.priority && a.tilt == b.tilt &&
        a.mix == b.mix && a.priority_freq == b.priority_freq && a.priority_type == b.priority_type &&
        a.priority_on_off == b.priority_on_off;
}
void match(focus::Dynamics& core, focus::Parameters& p) {
    const auto before = p;
    core.quickMatch(p);
    require(sameOtherControls(before, p), "Quick Match changed a control other than Output");
    require(std::isfinite(p.output) && p.output >= -30.f && p.output <= 24.f, "illegal Output");
}
struct Case {
    const char* name;
    int signal;
    float level, threshold, mix, output;
};
constexpr std::array<Case, 4> cases{{
    {"partial-mix-dc", 0, .1f, -24.f, 35.f, -6.f},
    {"clip-boundary-dc92", 0, .92f, -1.6f, 100.f, 18.f},
    {"clip-boundary-dc94", 0, .94f, -1.6f, 100.f, 18.f},
    {"stereo-multitone-bursts", 1, 0.f, -18.f, 100.f, 18.f}
}};
focus::Parameters parameters(const Case& c) {
    focus::Parameters p;
    p.threshold = c.threshold;
    p.auto_gain = false;
    p.output = c.output;
    p.speed = 10.f;
    p.knee = focus::Knee::Hard;
    p.mix = c.mix;
    p.priority_on_off = false;
    return p;
}
void sample(const Case& c, int rate, std::size_t n, float& left, float& right) {
    if (c.signal == 0) { left = right = c.level; return; }
    // A fixed periodic stereo signal; no normalization, random corpus or files.
    const double t = double(n) / rate;
    const bool burst = n % std::size_t(rate / 5) < std::size_t(rate / 250);
    left = float(.22 * std::sin(2*pi*311*t) + .16 * std::sin(2*pi*1999*t + .3) +
                 (burst ? 1.65 * std::sin(2*pi*997*t + .7) : 0.));
    right = float(.19 * std::sin(2*pi*503*t + .2) - .13 * std::sin(2*pi*2707*t) +
                  (burst ? 1.35 * std::sin(2*pi*1451*t + 1.1) : 0.));
}
double power(float left, float right) {
    return .5 * (double(left)*left + double(right)*right);
}
struct Meter {
    explicit Meter(int rate) : alpha(1. - std::exp(-1. / (rate * .300))) {}
    void add(float left, float right) { value += alpha * (power(left, right) - value); }
    double alpha, value = 0.;
};
double errorDb(double input, double output) {
    require(input > 0. && output > 0., "nonpositive measured power");
    const double result = 10. * std::log10(output / input);
    require(std::isfinite(result), "nonfinite measured error");
    return result;
}
std::uint64_t hashFloat(std::uint64_t hash, float value) {
    std::uint32_t bits;
    std::memcpy(&bits, &value, sizeof(bits));
    // Hash the numeric float bits independent of the machine byte order.
    for (unsigned shift = 0; shift < 32; shift += 8)
        hash = (hash ^ ((bits >> shift) & 255u)) * 1099511628211ULL;
    return hash;
}
struct Stream {
    std::array<float, 3> output{};
    std::array<double, 3> futureInput{}, futureOutput{};
    std::uint64_t hash = 14695981039346656037ULL;
    std::size_t initialClipped = 0;
};
Stream run(focus::Dynamics& core, const Case& c, int rate, bool irregular) {
    require(core.latencySamples() == 0 && focus::Dynamics::latencyForSampleRate(float(rate)) == 0,
            "reported latency changed");
    auto p = parameters(c);
    core.process(nullptr, nullptr, 0, p);
    Stream result;
    std::array<float, 128> left{}, right{};
    constexpr std::array<std::size_t, 6> partition{{1, 37, 113, 128, 19, 64}};
    std::size_t position = 0, block = 0, click = 0;
    const std::size_t total = std::size_t(rate) * 11;
    while (position < total) {
        auto count = std::min(irregular ? partition[block++ % partition.size()] : 128, total-position);
        if (click < clicks.size()) count = std::min(count, std::size_t(rate)*clicks[click]-position);
        for (std::size_t i = 0; i < count; ++i) {
            sample(c, rate, position+i, left[i], right[i]);
            const auto second = (position+i) / std::size_t(rate);
            if (second == 6 || second == 8 || second == 10)
                result.futureInput[(second-6)/2] += power(left[i], right[i]);
        }
        core.process(left.data(), right.data(), count, p);
        for (std::size_t i = 0; i < count; ++i) {
            require(std::isfinite(left[i]) && std::isfinite(right[i]), "nonfinite audio");
            result.hash = hashFloat(hashFloat(result.hash, left[i]), right[i]);
            if (position+i < std::size_t(rate)*5)
                result.initialClipped += (std::abs(left[i]) >= .989999f) + (std::abs(right[i]) >= .989999f);
            const auto second = (position+i) / std::size_t(rate);
            if (second == 6 || second == 8 || second == 10)
                result.futureOutput[(second-6)/2] += power(left[i], right[i]);
        }
        position += count;
        if (click < clicks.size() && position == std::size_t(rate)*clicks[click]) {
            match(core, p);
            result.output[click++] = p.output;
        }
    }
    require(click == 3, "missing actual clicks");
    return result;
}
double replay(const Case& c, int rate, float chosen, int seconds) {
    // Independent raw-float meter and a fresh core, constant selected Output
    // from reset to the original click boundary. No internal DSP meter access.
    focus::Dynamics core;
    core.prepare(float(rate));
    auto p = parameters(c);
    p.output = chosen;
    Meter input(rate), output(rate);
    std::array<float, 128> left{}, right{};
    const std::size_t end = std::size_t(rate)*seconds;
    for (std::size_t at = 0; at < end; at += 128) {
        const auto count = std::min(std::size_t(128), end-at);
        for (std::size_t i = 0; i < count; ++i) {
            sample(c, rate, at+i, left[i], right[i]);
            input.add(left[i], right[i]);
        }
        core.process(left.data(), right.data(), count, p);
        for (std::size_t i = 0; i < count; ++i) output.add(left[i], right[i]);
    }
    return errorDb(input.value, output.value);
}
void guardsAndOnset(int rate) {
    for (int guard = 0; guard < 3; ++guard) {
        focus::Dynamics core;
        core.prepare(float(rate));
        auto p = parameters(cases[0]);
        p.output = 7.f;
        if (guard == 0) p.mix = 0.f;
        if (guard == 1) p.bypass = true;
        std::array<float, 128> left{}, right{};
        for (std::size_t at = 0; at < std::size_t(rate); at += 128) {
            const auto count = std::min(std::size_t(128), std::size_t(rate)-at);
            for (std::size_t i = 0; i < count; ++i) {
                left[i] = guard == 2 ? 0.f : .1f;
                right[i] = guard == 2 ? 0.f : -.07f;
            }
            core.process(left.data(), right.data(), count, p);
        }
        match(core, p);
        require(p.output == 7.f, "Mix zero / Bypass / silence guard changed Output");
        core.reset();
        p = parameters(cases[0]);
        p.output = 7.f;
        match(core, p);
        require(p.output == 7.f, "reset retained old Quick Match history");
    }
    focus::Dynamics unity, changed;
    unity.prepare(float(rate)); changed.prepare(float(rate));
    auto p = parameters(cases[0]);
    p.threshold = 0.f; p.mix = 100.f; p.output = 0.f;
    float ul = .2f, ur = -.1f, cl = ul, cr = ur;
    unity.process(&ul, &ur, 1, p);
    p.output = -6.f;
    changed.process(&cl, &cr, 1, p);
    require(cl != 0.f && cr != 0.f && cl != ul && cr != ur,
            "Output response did not start on the event sample");
    // Above-ceiling input cannot be level matched by a legal Output setting.
    const Case unreachable{"unreachable-above-ceiling", 0, 1.2f, 0.f, 100.f, -30.f};
    focus::Dynamics limited;
    limited.prepare(float(rate));
    auto q = parameters(unreachable);
    std::array<float, 128> left{}, right{};
    for (std::size_t at = 0; at < std::size_t(rate)*5; at += 128) {
        const auto count = std::min(std::size_t(128), std::size_t(rate)*5-at);
        left.fill(1.2f); right.fill(1.2f);
        limited.process(left.data(), right.data(), count, q);
    }
    match(limited, q);
    require(q.output == 24.f, "unreachable target did not retain legal high endpoint");
}
}

int main() {
    try {
        std::cout << std::setprecision(17) << "{\"cases\":[";
        bool first = true;
        for (int rate : {48000, 96000}) {
            guardsAndOnset(rate);
            for (const auto& c : cases) {
                focus::Dynamics core;
                core.prepare(float(rate));
                const auto fixed = run(core, c, rate, false);
                core.reset();
                const auto reset = run(core, c, rate, false);
                focus::Dynamics alternate;
                alternate.prepare(float(rate));
                const auto irregular = run(alternate, c, rate, true);
                require(fixed.hash == reset.hash && fixed.output == reset.output, "reset stream differs");
                require(fixed.hash == irregular.hash && fixed.output == irregular.output, "partition stream differs");
                if (c.output == 18.f) require(fixed.initialClipped > 0, "clipping fixture did not clip");
                if (!first) std::cout << ',';
                first = false;
                std::cout << "{\"name\":\"" << c.name << "\",\"rate\":" << rate << ",\"hash\":" << fixed.hash
                          << ",\"initial_clipped_channel_samples\":" << fixed.initialClipped << ",\"clicks\":[";
                for (std::size_t i = 0; i < clicks.size(); ++i) {
                    const double recent = replay(c, rate, fixed.output[i], clicks[i]);
                    require(std::abs(recent) <= .1, "constant-selected-Output past EMA exceeds .1 dB");
                    if (i) std::cout << ',';
                    std::cout << "{\"output_db\":" << fixed.output[i] << ",\"recent_error_db\":" << recent
                              << ",\"future_error_db\":" << errorDb(fixed.futureInput[i], fixed.futureOutput[i]) << '}';
                }
                std::cout << "]}";
            }
        }
        std::cout << "],\"all_pass\":true,\"recent_checks\":24,\"reset_pairs\":8,\"partition_pairs\":8,"
                     "\"guard_checks\":6,\"unreachable_checks\":2,\"API_onset_zero\":true,"
                     "\"future_errors_are_diagnostic_only\":true}\n";
        return 0;
    } catch (const std::exception& error) {
        std::cerr << "Quick Match regression: " << error.what() << '\n';
        return 1;
    }
}
