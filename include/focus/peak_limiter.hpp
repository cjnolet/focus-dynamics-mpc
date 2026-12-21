#pragma once
#include <dsp_lab/runtime_limiter.hpp>
namespace focus {
// Compatibility name for the archived Standard limiter (64*scale sample delay).
// The Live engine does not instantiate this processor; its latency remains zero.
using PeakLimiter = dsp_lab::runtime::PeakLimiter<>;
}
