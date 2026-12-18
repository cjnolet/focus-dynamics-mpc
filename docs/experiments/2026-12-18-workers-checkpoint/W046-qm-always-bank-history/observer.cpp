#include <algorithm>
#include <array>
#include <cmath>
#include <complex>
#include <cstddef>
#include <cstdint>
#include <cstring>
#include <limits>
#include <focus/live_analysis.hpp>
#include <focus/live_shelf.hpp>
// Read-only access. W026 headers and its already-built audio library are unchanged.
#define private public
#include <focus/dynamics.hpp>
#undef private

namespace {
std::uint64_t fpcr() noexcept {
    std::uint64_t value;
    asm volatile("mrs %0, fpcr" : "=r"(value));
    return value;
}
void fpcr(std::uint64_t value) noexcept {
    asm volatile("msr fpcr, %0" : : "r"(value));
}
}

extern "C" {
void w028_process(void* function, void* handle, float* left, float* right,
                  std::size_t count, const float* controls, std::uint64_t* states) {
    states[0] = fpcr();
    fpcr(states[0] | (std::uint64_t(1) << 24));
    states[1] = fpcr();
    reinterpret_cast<void (*)(void*, float*, float*, std::size_t, const float*)>(function)
        (handle, left, right, count, controls);
    fpcr(states[0]);
    states[2] = fpcr();
}

void w028_statistics(const void* handle, double* values) {
    const auto& core = *static_cast<const focus::Dynamics*>(handle);
    const double result[] = {core.inputPower, core.outputPower, core.wetPower,
                            core.dryWetPower, core.blend, core.gain};
    std::memcpy(values, result, sizeof(result));
}

// Independent raw-float meter. No core field is read and no audio is modified.
// EMA states 0..7; ordinary prefix energy sums 8..11. Counters are channel samples.
void w028_meter(const float* input, const float* output, std::size_t count,
                double alpha, double* state, std::uint64_t* counts) {
    for (std::size_t i = 0; i < count; ++i) {
        double pi = 0., po = 0., pc = 0., bi = 0., be = 0., ic = 0., ci = 0.;
        for (std::size_t channel = 0; channel < 2; ++channel) {
            const double x = input[2*i+channel], y = output[2*i+channel];
            const double xx = x*x, yy = y*y;
            const bool clipped = std::abs(y) >= .989999;
            const bool burst = std::abs(x) >= 1.;
            pi += .5*xx; po += .5*yy;
            if (clipped) { pc += .5*yy; ic += .5*xx; ci += .5; ++counts[1]; }
            if (burst) { bi += .5; be += .5*xx; ++counts[2]; }
            ++counts[0];
        }
        const double value[] = {pi, po, pc, bi, be, pi*pi, ic, ci};
        for (std::size_t j = 0; j < 8; ++j) state[j] += alpha*(value[j]-state[j]);
        state[8] += 2.*pi; state[9] += 2.*po;
        state[10] += 2.*pc; state[11] += 2.*be;
    }
}
}
