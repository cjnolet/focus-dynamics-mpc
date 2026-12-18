#include <array>
#include <cstddef>
#include <cstring>

namespace {
std::array<std::array<double, 6>, 128> trace{};
std::size_t used = 0;
bool overflow = false;
}

extern "C" void w001_observe(double left, double right, double wetLeft,
                               double wetRight, double gain, double blend) noexcept {
    if (used >= trace.size()) { overflow = true; return; }
    trace[used++] = {left, right, wetLeft, wetRight, gain, blend};
}

extern "C" void w001_begin() noexcept { used = 0; overflow = false; }
extern "C" std::size_t w001_copy(double* output) noexcept {
    std::memcpy(output, trace.data(), used * sizeof(trace[0]));
    return used;
}
extern "C" int w001_overflow() noexcept { return overflow ? 1 : 0; }
