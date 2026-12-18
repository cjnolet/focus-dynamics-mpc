#include <algorithm>
#include <array>
#include <cmath>
#include <cstddef>
#include <cstdint>
#include <cstring>
#include <limits>
#define private public
#include <focus/dynamics.hpp>
#undef private
extern "C" {
double w015_timefactor(int band) {
    focus::Dynamics core;core.prepare(48000.f);
    return double(core.timeFactor[std::size_t(band)]);
}
float w015_table(float rate,int band,int index,int release) {
    focus::Dynamics core;core.prepare(rate);
    return release?core.releaseTable[std::size_t(band)][std::size_t(index)]:core.attackTable[std::size_t(band)][std::size_t(index)];
}
}
