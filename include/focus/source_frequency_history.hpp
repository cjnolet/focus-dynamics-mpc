#pragma once
// Original owned scalar prototype. Source-state coordinates are NOT the native
// SDK logarithmic coordinates. No plugin, audio, scheduling or serialized state.
#include <cmath>
#include <cstdlib>
#include <cctype>

namespace focus::controlDelivery::source {
inline double clampState(double s) noexcept {
    if (s > 1000.) return 1000.;
    if (s < 0.) return 0.;
    return s; // Preserve -0 from a public binary32 value.
}
inline double stateFromRaw(float raw) noexcept { return clampState(double(raw) * 1000.); }
inline bool shellSuppressed(double before, double after) noexcept {
    return std::abs(after - before) < .01;
}
inline bool physicalCallback(double before, double after) noexcept {
    return std::abs(after - before) >= 1.e-10;
}
inline double sourceInverse(double hz) noexcept {
    double v = std::log(hz * .005) / 3.2188758248682006;
    double low = std::fmin(v, 0.) * .6989700043360193;
    double mid = v < 0. ? 0. : std::fmin(v, 1.);
    double high = v > 1. ? (v - 1.) * 1.1609640474436815 : 0.;
    return clampState(((high + (low + mid)) * .5 + .25) * 1000.);
}
inline double sourceForward(double state) noexcept {
    double v = clampState(state) * .001 - .25; v = v + v;
    double low = std::fmin(v, 0.) * .715338279036696; low = low + low;
    double mid = v < 0. ? 0. : std::fmin(v, 1.);
    double exponent = mid + low;
    double high = (v - 1.) * .4306765580733929; high = high + high;
    exponent = (v > 1. ? high : 0.) + exponent;
    const double continuous = std::pow(25., exponent) * 200.;
    const double integer = std::floor(continuous);
    return integer + std::floor((continuous - integer) + .5);
}
struct Drain {
    bool entered = false, dispatched = false, frameworkChanged = false;
    bool retainedPhysical = false, callback = false;
};
struct Notice {
    bool emitted = false;
    float raw = 0.f;
    bool touch = false, release = false;
};
class FrequencyHistory {
public:
    // Initialization fixture only; no reset/restore caller policy is inferred.
    explicit FrequencyHistory(double hz = 1000.) noexcept
        : publicRaw(float(sourceInverse(hz) / 1000.)),
          shellState(sourceInverse(hz)), frameworkState(shellState),
          physicalHz(hz), coefficientHz(std::fmax(hz, 55.)) {}

    // Public cache writes are dirty even when equal. Nonfinite policy is owned:
    // reject before every cache/history mutation, rather than emulate NaN paths.
    bool writeRaw(float raw) noexcept {
        if (!std::isfinite(raw)) return false;
        publicRaw = raw; dirty = true; return true;
    }
    // Strict numeric text, optional ASCII whitespace, C numeric locale. This
    // models an explicit Hz->source-raw conversion, not a vendor parser clone.
    bool writeText(const char* text) noexcept {
        char* end = nullptr;
        const double hz = std::strtod(text, &end);
        if (end == text || !std::isfinite(hz) || hz <= 0.) return false;
        while (*end && std::isspace(static_cast<unsigned char>(*end))) ++end;
        if (*end) return false;
        return writeRaw(float(sourceInverse(hz) / 1000.));
    }
    // Non-dirty feedback changes only the public cache. A pre-existing dirty
    // bit remains dirty, matching exchange-value semantics rather than clearing.
    bool cacheOnly(float raw) noexcept {
        if (!std::isfinite(raw)) return false;
        publicRaw = raw; return true;
    }
    Drain drain() noexcept {
        Drain result;
        if (!dirty) return result;
        result.entered = true; dirty = false;
        const double next = stateFromRaw(publicRaw);
        if (shellSuppressed(shellState, next)) return result;
        result.dispatched = true; shellState = next;
        if (next == frameworkState) return result;
        result.frameworkChanged = true; frameworkState = next;
        const double before = physicalHz;
        result.retainedPhysical = sourceInverse(before) == next;
        if (!result.retainedPhysical) physicalHz = sourceForward(next);
        result.callback = physicalCallback(before, physicalHz);
        if (result.callback) coefficientHz = std::fmax(physicalHz, 55.);
        return result;
    }
    // Called when a band updater is entered, whatever ordinary control caused
    // entry. It supplies data only; a public host chooses feedback delivery.
    Notice bandNotice(bool suppressGesture) const noexcept {
        Notice n;
        if (std::fmax(physicalHz, 55.) == physicalHz) return n;
        n.emitted = true;
        n.raw = float(frameworkState * double(float(.001)));
        n.touch = n.release = !suppressGesture;
        return n;
    }

    float publicRaw;
    double shellState, frameworkState, physicalHz, coefficientHz;
    bool dirty = false;
};
}
