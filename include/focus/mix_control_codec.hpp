#pragma once
#include <algorithm>
#include <cmath>
namespace focus {
// Wrapper public-normalized Mix interpretation; physical DSP stays continuous.
inline float nativeMixPercent(float normalized) noexcept {
    if(!std::isfinite(normalized)) return 100.f;
    const double percent=100.*double(std::clamp(normalized,0.f,1.f));
    return float(std::floor(percent+.5));
}
}
