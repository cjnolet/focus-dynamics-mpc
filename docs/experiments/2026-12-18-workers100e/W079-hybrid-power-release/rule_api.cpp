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
extern "C" double w079_update(double old,double instantaneous,float attack,float release) {
    return focus::Dynamics::updateDetectorEnvelope(old,instantaneous,attack,release);
}
