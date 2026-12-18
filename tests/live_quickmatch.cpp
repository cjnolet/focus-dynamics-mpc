#include <focus/dynamics.hpp>
#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>
#include <cstring>
#include <iomanip>
#include <iostream>
#include <stdexcept>
#include <string>
#include <vector>

namespace {
constexpr double pi = 3.1415926535897932384626433832795;
constexpr std::array<int, 3> clicks{{5, 7, 9}};
std::vector<std::string> failures;
void check(bool condition, const std::string& message) {
    if (!condition) failures.push_back(message);
}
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
    check(sameOtherControls(before, p), "Quick Match changed a control other than Output");
    require(std::isfinite(p.output) && p.output >= -30.f && p.output <= 24.f, "illegal Output");
}
struct Case {
    const char* name;
    int signal;
    float level, threshold, mix, output;
    int history = 0, leadMs = 0;
};
constexpr std::array<Case, 12> cases{{
    {"partial-mix-dc", 0, .1f, -24.f, 35.f, -6.f},
    {"clip-boundary-dc92", 0, .92f, -1.6f, 100.f, 18.f},
    {"clip-boundary-dc94", 0, .94f, -1.6f, 100.f, 18.f},
    {"stereo-multitone-bursts", 1, 0.f, -18.f, 100.f, 18.f},
    {"threshold-lead50ms", 2, 0.f, -12.f, 100.f, -6.f, 1, 50},
    {"threshold-lead600ms", 2, 0.f, -12.f, 100.f, -6.f, 1, 600},
    {"autogain-lead50ms", 2, 0.f, -30.f, 100.f, -6.f, 2, 50},
    {"autogain-lead600ms", 2, 0.f, -30.f, 100.f, -6.f, 2, 600},
    {"knee-threshold-lead50ms", 2, 0.f, -18.f, 100.f, -6.f, 3, 50},
    {"knee-threshold-lead600ms", 2, 0.f, -18.f, 100.f, -6.f, 3, 600},
    {"priority-tilt-mix-lead50ms", 2, 0.f, -24.f, 35.f, -6.f, 4, 50},
    {"priority-tilt-mix-lead600ms", 2, 0.f, -24.f, 35.f, -6.f, 4, 600}
}};
focus::Parameters parameters(const Case& c) {
    focus::Parameters p;
    p.threshold = c.threshold;
    p.auto_gain = c.history == 3;
    p.output = c.output;
    p.speed = c.history ? 23.7f : 10.f;
    p.knee = c.history == 4 ? focus::Knee::Soft : focus::Knee::Hard;
    p.mix = c.mix;
    p.priority_on_off = c.history == 4;
    if (c.history == 4) { p.tilt = -4.f; p.priority_freq = 320.f; }
    return p;
}
std::size_t eventFrame(const Case& c, int rate) {
    return c.history ? std::size_t(rate) * (5000 - c.leadMs) / 1000 : 0;
}
void applyEvent(const Case& c, focus::Parameters& p) {
    // Shared by the real button stream, endpoints and every selected replay.
    // This function never writes Output or removes the earlier control history.
    if (c.history == 1) p.threshold = -30.f;
    if (c.history == 2) p.auto_gain = true;
    if (c.history == 3) { p.threshold = -30.f; p.knee = focus::Knee::Soft; }
    if (c.history == 4) { p.priority = 12.f; p.tilt = 6.f; p.mix = 81.f; }
}
std::size_t blockSize(const Case& c, int rate, std::size_t at,
                      std::size_t end, std::size_t requested) {
    auto count = std::min(requested, end-at);
    const auto event = eventFrame(c, rate);
    if (event > at) count = std::min(count, event-at);
    // All clicks and all future-window edges are declared processing bounds.
    for (int second = 5; second <= 11; ++second) {
        const auto boundary = std::size_t(rate)*second;
        if (boundary > at) count = std::min(count, boundary-at);
    }
    require(count > 0, "empty processing block");
    return count;
}
void sample(const Case& c, int rate, std::size_t n, float& left, float& right) {
    if (c.signal == 0) { left = right = c.level; return; }
    const double t = double(n) / rate;
    if (c.signal == 2) {
        // Indexwise quiet stereo multitone. Absolute peak bounds: .405 / .36.
        left = float(.22*std::sin(2*pi*67.13*t+.13) + .13*std::sin(2*pi*743.27*t+.41) +
                     .055*std::sin(2*pi*5831.19*t+.73));
        right = float(.18*std::sin(2*pi*89.71*t+.31) + .11*std::sin(2*pi*1291.63*t+.61) +
                      .07*std::sin(2*pi*9193.41*t+.97));
        require(std::abs(left) <= .405001f && std::abs(right) <= .360001f,
                "history signal exceeds its declared bound");
        return;
    }
    // The original W039 fixed periodic stereo burst signal, unchanged.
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
    for (unsigned shift = 0; shift < 32; shift += 8)
        hash = (hash ^ ((bits >> shift) & 255u)) * 1099511628211ULL;
    return hash;
}
struct Stream {
    std::array<float, 3> output{};
    std::array<double, 3> futureInput{}, futureOutput{};
    std::array<std::size_t, 3> futureClipped{}, futureLegacyClipped{};
    std::uint64_t hash = 14695981039346656037ULL;
    std::size_t initialClipped = 0, historyEvents = 0;
};
Stream run(focus::Dynamics& core, const Case& c, int rate, bool irregular) {
    check(core.latencySamples() == 0 && focus::Dynamics::latencyForSampleRate(float(rate)) == 0,
          "reported latency changed");
    auto p = parameters(c);
    core.process(nullptr, nullptr, 0, p);
    Stream result;
    std::array<float, 128> left{}, right{};
    constexpr std::array<std::size_t, 6> partition{{1, 37, 113, 128, 19, 64}};
    std::size_t position = 0, block = 0, click = 0;
    const std::size_t total = std::size_t(rate) * 11;
    while (position < total) {
        if (c.history && position == eventFrame(c, rate)) {
            applyEvent(c, p);
            ++result.historyEvents;
        }
        const auto count = blockSize(c, rate, position, total,
            irregular ? partition[block++ % partition.size()] : 128);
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
            const auto clipped = (std::abs(left[i]) >= .989999f) + (std::abs(right[i]) >= .989999f);
            if (position+i < std::size_t(rate)*5) result.initialClipped += clipped;
            const auto second = (position+i) / std::size_t(rate);
            if (second == 6 || second == 8 || second == 10) {
                const auto window = (second-6)/2;
                result.futureOutput[window] += power(left[i], right[i]);
                result.futureClipped[window] += clipped;
                result.futureLegacyClipped[window] +=
                    (std::abs(left[i]) >= .99f) + (std::abs(right[i]) >= .99f);
            }
        }
        position += count;
        if (click < clicks.size() && position == std::size_t(rate)*clicks[click]) {
            match(core, p);
            result.output[click++] = p.output;
        }
    }
    require(click == 3, "missing actual clicks");
    check(result.historyEvents == std::size_t(c.history != 0), "missing or duplicated history event");
    return result;
}
std::array<double, 3> replay(const Case& c, int rate, float chosen, int stopSecond) {
    // Constant selected Output from reset; preserve EVERY non-Output event.
    // No DSP meter access, button call, fitted gain, priming or future repair.
    focus::Dynamics core;
    core.prepare(float(rate));
    auto p = parameters(c);
    p.output = chosen;
    Meter input(rate), output(rate);
    std::array<double, 3> errors{};
    std::array<float, 128> left{}, right{};
    const std::size_t end = std::size_t(rate)*stopSecond;
    std::size_t at = 0, checkpoint = 0, events = 0;
    while (at < end) {
        if (c.history && at == eventFrame(c, rate)) { applyEvent(c, p); ++events; }
        require(p.output == chosen, "history changed constant replay Output");
        const auto count = blockSize(c, rate, at, end, 128);
        for (std::size_t i = 0; i < count; ++i) {
            sample(c, rate, at+i, left[i], right[i]);
            input.add(left[i], right[i]);
        }
        core.process(left.data(), right.data(), count, p);
        for (std::size_t i = 0; i < count; ++i) {
            require(std::isfinite(left[i]) && std::isfinite(right[i]), "nonfinite replay audio");
            output.add(left[i], right[i]);
        }
        at += count;
        if (checkpoint < clicks.size() && at == std::size_t(rate)*clicks[checkpoint])
            errors[checkpoint++] = errorDb(input.value, output.value);
    }
    require(events == std::size_t(c.history != 0), "replay lost non-Output history");
    return errors;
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
        check(p.output == 7.f, "Mix zero / Bypass / silence guard changed Output");
        core.reset();
        p = parameters(cases[0]);
        p.output = 7.f;
        match(core, p);
        check(p.output == 7.f, "reset retained old Quick Match history");
    }
    focus::Dynamics unity, changed;
    unity.prepare(float(rate)); changed.prepare(float(rate));
    auto p = parameters(cases[0]);
    p.threshold = 0.f; p.mix = 100.f; p.output = 0.f;
    float ul = .2f, ur = -.1f, cl = ul, cr = ur;
    unity.process(&ul, &ur, 1, p);
    p.output = -6.f;
    changed.process(&cl, &cr, 1, p);
    check(cl != 0.f && cr != 0.f && cl != ul && cr != ur,
          "Output response did not start on the event sample");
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
    check(q.output == 24.f, "unreachable target did not retain legal high endpoint");
}
}

int main() {
    try {
        std::cout << std::setprecision(17) << "{\"cases\":[";
        bool first = true;
        std::size_t recentFailures = 0, futureFailures = 0, unreachable = 0;
        for (int rate : {48000, 96000}) {
            for (const auto& c : cases) {
                // Independent endpoints finish before ANY button call for this
                // case. A missing bracket remains a failure, never a dropped case.
                const auto low = replay(c, rate, -30.f, 9);
                const auto high = replay(c, rate, 24.f, 9);
                focus::Dynamics core;
                core.prepare(float(rate));
                const auto fixed = run(core, c, rate, false);
                core.reset();
                const auto reset = run(core, c, rate, false);
                focus::Dynamics alternate;
                alternate.prepare(float(rate));
                const auto irregular = run(alternate, c, rate, true);
                check(fixed.hash == reset.hash && fixed.output == reset.output, "reset stream differs");
                check(fixed.hash == irregular.hash && fixed.output == irregular.output, "partition stream differs");
                if (c.output == 18.f) check(fixed.initialClipped > 0, "clipping fixture did not clip");
                if (!first) std::cout << ',';
                first = false;
                std::cout << "{\"name\":\"" << c.name << "\",\"rate\":" << rate << ",\"hash\":" << fixed.hash
                          << ",\"history_event_frame\":" << eventFrame(c, rate)
                          << ",\"initial_clipped_channel_samples\":" << fixed.initialClipped << ",\"clicks\":[";
                for (std::size_t i = 0; i < clicks.size(); ++i) {
                    const bool bracketed = low[i] <= 0. && high[i] >= 0.;
                    if (!bracketed) ++unreachable;
                    check(bracketed, std::string(c.name) + " missing independent endpoint bracket");
                    const double recent = replay(c, rate, fixed.output[i], clicks[i])[i];
                    const double future = errorDb(fixed.futureInput[i], fixed.futureOutput[i]);
                    if (std::abs(recent) > .1) ++recentFailures;
                    if (std::abs(future) > .1) ++futureFailures;
                    check(std::abs(recent) <= .1, std::string(c.name) + " constant-selected-Output past EMA exceeds .1 dB");
                    if (i) std::cout << ',';
                    std::cout << "{\"output_db\":" << fixed.output[i] << ",\"endpoint_low_db\":" << low[i]
                              << ",\"endpoint_high_db\":" << high[i] << ",\"bracketed\":" << (bracketed ? "true" : "false")
                              << ",\"recent_error_db\":" << recent << ",\"future_error_db\":" << future
                              << ",\"future_clipped_ge_0p989999\":" << fixed.futureClipped[i]
                              << ",\"future_clipped_ge_0p99\":" << fixed.futureLegacyClipped[i] << '}';
                }
                std::cout << "]}" << std::flush;
            }
            guardsAndOnset(rate);
        }
        std::cout << "],\"all_pass\":" << (failures.empty() ? "true" : "false")
                  << ",\"recent_checks\":72,\"recent_failures\":" << recentFailures
                  << ",\"future_diagnostic_failures\":" << futureFailures << ",\"unreachable_checks\":" << unreachable
                  << ",\"reset_pairs\":24,\"partition_pairs\":24,\"guard_checks\":6,\"unreachable_guard_checks\":2,"
                     "\"API_onset_zero_checked\":true,\"future_errors_are_diagnostic_only\":true,\"failures\":[";
        for (std::size_t i = 0; i < failures.size(); ++i) {
            if (i) std::cout << ',';
            std::cout << '"' << failures[i] << '"';
        }
        std::cout << "]}\n";
        return failures.empty() ? 0 : 1;
    } catch (const std::exception& error) {
        std::cerr << "Quick Match regression setup/runtime: " << error.what() << '\n';
        return 2;
    }
}
