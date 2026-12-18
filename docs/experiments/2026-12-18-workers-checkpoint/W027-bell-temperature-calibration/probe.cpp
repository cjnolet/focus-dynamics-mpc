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

extern "C" void* w027_new(float rate) {
    auto* p = new focus::LiveDynamics;
    p->prepare(rate);
    return p;
}
extern "C" void w027_free(void* h) { delete static_cast<focus::LiveDynamics*>(h); }
extern "C" void w027_curve(void* h, int type, int on, float priority, float tilt,
                           float frequency, float* out) {
    focus::Parameters p;
    p.priority_type = static_cast<focus::PriorityType>(type);
    p.priority_on_off = on != 0;
    p.priority = priority;
    p.tilt = tilt;
    p.priority_freq = frequency;
    auto* core = static_cast<focus::LiveDynamics*>(h);
    core->updateCurve(p);
    std::copy(core->curveAmplitude.begin(), core->curveAmplitude.end(), out);
}
