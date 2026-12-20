#pragma once
// Passive owned notification facts. No host route, scheduling, or audio delay.
#include "source_frequency_history.hpp"
namespace focus::controlDelivery {
enum class Trigger : unsigned { priority, frequency, shape, onOff, otherEntered };
struct EnteredBandUpdate {
    Trigger trigger;
    bool entered;
    unsigned batchOrder; // Caller-provided order metadata, never a timer.
    bool on;
    unsigned shape;
};
struct NotifyIntent {
    bool notify = false;
    float sourceFrameworkRaw = 0.f;
    bool touch = false, release = false;
    Trigger trigger = Trigger::priority;
    unsigned batchOrder = 0;
};
// Finite serial input precondition inherited from the pinned source contract.
// The complete frequency state is const. No setter, callback, delay, queue,
// coefficient update or On/Off/Shape admission is performed here.
inline NotifyIntent makeIntent(const source::FrequencyHistory& storedFrequency,
                               EnteredBandUpdate update,
                               bool gestureGuard167) noexcept {
    NotifyIntent intent;
    intent.trigger = update.trigger;
    intent.batchOrder = update.batchOrder;
    if (update.entered && storedFrequency.physicalHz < 55.) {
        intent.notify = true;
        intent.sourceFrameworkRaw = float(storedFrequency.frameworkState * double(float(.001)));
        intent.touch = intent.release = !gestureGuard167;
    }
    return intent;
}

}
