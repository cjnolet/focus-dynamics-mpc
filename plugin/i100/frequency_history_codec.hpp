#pragma once
// Compatibility names for the shared, format-neutral control codec.
#include <focus/source_frequency_history.hpp>
namespace i005 {
using focus::controlDelivery::source::clampState;
using focus::controlDelivery::source::stateFromRaw;
using focus::controlDelivery::source::shellSuppressed;
using focus::controlDelivery::source::physicalCallback;
using focus::controlDelivery::source::sourceInverse;
using focus::controlDelivery::source::sourceForward;
using focus::controlDelivery::source::Drain;
using focus::controlDelivery::source::Notice;
using focus::controlDelivery::source::FrequencyHistory;
}
