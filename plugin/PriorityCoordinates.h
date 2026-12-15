#pragma once
#include <algorithm>
#include <cmath>

namespace focus_ui {
// Graph coordinates: left/right 20 Hz/20 kHz, top/bottom +18/-18 dB.
inline float frequencyAt(float x) noexcept {
    return 20.f * std::pow(1000.f, std::clamp(x, 0.f, 1.f));
}
inline float frequencyPosition(float hz) noexcept {
    return std::log(std::clamp(hz, 20.f, 20000.f) / 20.f) / std::log(1000.f);
}
inline float gainAt(float y) noexcept { return 18.f - 36.f * std::clamp(y, 0.f, 1.f); }
inline float gainPosition(float db) noexcept { return (18.f - std::clamp(db, -18.f, 18.f)) / 36.f; }
}
