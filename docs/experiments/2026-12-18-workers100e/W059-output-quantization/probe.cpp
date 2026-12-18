#include <algorithm>
#include <array>
#include <cmath>
#include <cstddef>
#include <cstdint>
#include <cstring>
#include <limits>
#define private public
#include "focus/dynamics.hpp"
#undef private

static float quantize(float value) {
    value = std::clamp(value, -30.f, 24.f);
    return float(std::copysign(std::floor(std::abs(double(value))*10.+.5)/10., double(value)));
}

extern "C" float w059_quantize(float value) { return quantize(value); }

extern "C" float w059_target(float threshold, int automatic, float output, int soft, int mode) {
    static focus::LiveDynamics core;
    static bool prepared = false;
    if (!prepared) { core.prepare(48000.f); prepared = true; }
    threshold = focus::quantizeThresholdDb(threshold);
    output = std::clamp(output, -30.f, 24.f);
    const float makeup = automatic ? std::max(0.f, soft ?
        (-threshold-2.4f)/4.14f : (-threshold-14.4f)/3.05f) : 0.f;
    // mode 1 is the sole primary law. mode 2 is diagnostic only.
    if (mode == 1) output = quantize(output);
    float db = output+makeup;
    if (mode == 2) {
        // Combined target is not clamped back into the Output knob domain.
        db = float(std::copysign(std::floor(std::abs(double(db))*10.+.5)/10., double(db)));
    }
    return core.amplitudeFromDb(db);
}

extern "C" double w059_process_target(float threshold, int automatic, float output, int soft) {
    focus::LiveDynamics core;
    core.prepare(48000.f);
    focus::Parameters p;
    p.threshold = threshold;
    p.auto_gain = automatic != 0;
    p.output = quantize(output);
    p.knee = soft ? focus::Knee::Soft : focus::Knee::Hard;
    float left = 0.f, right = 0.f;
    core.process(&left, &right, 1, p);
    return 1.+(core.gain-1.)/core.controlSmoothing;
}
