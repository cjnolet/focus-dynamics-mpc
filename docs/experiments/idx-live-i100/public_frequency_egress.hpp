#pragma once
// Owned research adapter, default OFF. INTEGER source histories only.
#ifndef FOCUS_I093_ENABLE_FREQ_EGRESS
#define FOCUS_I093_ENABLE_FREQ_EGRESS 0
#endif
#include <juce_audio_processors_headless/juce_audio_processors_headless.h>
#include "frequency_history_codec.hpp"
#include <cmath>
namespace i093 {
inline constexpr bool enabled = FOCUS_I093_ENABLE_FREQ_EGRESS != 0;
struct IntegerHistoryFacts { bool completeObservedIntegerHistory = false; };
struct UnsupportedQualifications {
 bool fractionalHistory=false, lifecycle=false, runtimeRoute=false;
 bool publicOffset=false, coalescing=false, actualPluginRuntime=false;
};
enum class Reject { none, disabled, unqualifiedHistory, invalidRaw,
                    invalidHeldPhysical, historyMismatch, notRepresentable };
struct Projection {
 bool accepted=false; Reject rejection=Reject::disabled;
 float originalSourceRaw=0.f;
 double decodedSourceState=0., decodedPhysicalHz=0., heldPhysicalHz=0.;
 float juceIngressNormalized=0.f, parameterRoundtripHz=0.f;
};
inline Projection projectNotice(float sourceRaw, double heldPhysicalHz,
 const juce::RangedAudioParameter& parameter, IntegerHistoryFacts facts={}) noexcept {
 Projection p;p.originalSourceRaw=sourceRaw;p.heldPhysicalHz=heldPhysicalHz;
 if (!enabled) return p;
 if (!facts.completeObservedIntegerHistory) {p.rejection=Reject::unqualifiedHistory;return p;}
 if (!std::isfinite(sourceRaw)||sourceRaw<0.f||sourceRaw>1.f) {p.rejection=Reject::invalidRaw;return p;}
 if (!std::isfinite(heldPhysicalHz)||std::floor(heldPhysicalHz)!=heldPhysicalHz
     ||heldPhysicalHz<parameter.getNormalisableRange().start
     ||heldPhysicalHz>parameter.getNormalisableRange().end) {p.rejection=Reject::invalidHeldPhysical;return p;}
 p.decodedSourceState=i005::stateFromRaw(sourceRaw);
 p.decodedPhysicalHz=i005::sourceForward(p.decodedSourceState);
 if (p.decodedPhysicalHz!=heldPhysicalHz) {p.rejection=Reject::historyMismatch;return p;}
 p.juceIngressNormalized=parameter.convertTo0to1(float(p.decodedPhysicalHz));
 p.parameterRoundtripHz=parameter.convertFrom0to1(p.juceIngressNormalized);
 if (!std::isfinite(p.juceIngressNormalized)||p.parameterRoundtripHz!=heldPhysicalHz) {
   p.rejection=Reject::notRepresentable;return p;
 }
 p.accepted=true;p.rejection=Reject::none;return p;
}
struct Readback {
 double controllerCachedNormalized=0.;
 float parameterNormalized=0.f, parameterPhysicalHz=0.f;
 bool controllerCacheEqualsIngress=false, parameterMatchesTarget=false;
};
// Pass the actual SDK controller.getParamNormalized result. Observe only.
inline Readback observeReadback(const Projection& p,
 const juce::RangedAudioParameter& parameter, double actualControllerCachedNormalized) noexcept {
 Readback r;r.controllerCachedNormalized=actualControllerCachedNormalized;
 r.parameterNormalized=parameter.getValue();
 r.parameterPhysicalHz=parameter.convertFrom0to1(r.parameterNormalized);
 r.controllerCacheEqualsIngress=p.accepted&&actualControllerCachedNormalized==double(p.juceIngressNormalized);
 r.parameterMatchesTarget=p.accepted&&r.parameterPhysicalHz==p.heldPhysicalHz;
 return r;
}
}
