#pragma once
#include <algorithm>
#include <cmath>
namespace focus {
// Native SDK logarithmic convention; keep one-Hz control quantization outside DSP.
inline float nativePriorityFrequency(float normalized) noexcept {
    if(!std::isfinite(normalized)) return 1000.f;
    const double n=double(std::clamp(normalized,0.f,1.f));
    const double value=20.*std::pow(1000.,n);
    const double integer=std::floor(value);
    return float(integer+std::floor((value-integer)+.5));
}
}
