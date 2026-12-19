#pragma once
#include <juce_audio_processors/juce_audio_processors.h>
#include <focus/history_publication.hpp>
#include <focus/exact_vst3_delivery.hpp>
#include <atomic>
namespace h062 {
// ONE serialized nonreentrant control actor; ONE audio reader. No epoch wrap.
// The control mirror is never read by audio. Each audio callback takes at most
// one publication pin and may retain an older COMPLETE three-axis snapshot.
class HistoryGroup {
public:
 HistoryGroup(){for(int a=0;a<3;++a)current.history[a]=h007::reset(a,current.publicRaw[a]);publication.resetQuiescent(current);}
 bool write(int axis,float normalized)noexcept{
  const auto status=publication.apply(axis,normalized,normalized);
  if(status!=h031::Applied::Accepted)return false;
  h007::write(current.history[axis],axis,normalized);current.publicRaw[axis]=normalized;
  for(int a=0;a<3;++a)current.history[a].raw=current.publicRaw[a];++current.epoch;return true;
 }
 const h031::Snapshot& controlSnapshot()const noexcept{return current;}
 bool tryAudio(h031::Publication<1>::Pin& pin)noexcept{return publication.tryPin(0,pin);}
 void restoreQuiescent(h031::Snapshot s)noexcept{publication.resetQuiescent(s);s.epoch=0;current=s;}
private:h031::Publication<1> publication;h031::Snapshot current{};
};
}
namespace h057 {
class HistoryParameter final : public juce::RangedAudioParameter, public focus_vst3::ExactNormalizedDelivery {
public:
 HistoryParameter(const char* id,const char* name,juce::NormalisableRange<float> r,float initial,const char* suffix,int a,h062::HistoryGroup& g)
  :RangedAudioParameter(juce::ParameterID{id,1},name,juce::AudioProcessorParameterWithIDAttributes{}),range(std::move(r)),initialPlain(initial),unit(suffix),axis(a),group(g){raw.store(convertTo0to1(initial));}
 const juce::NormalisableRange<float>& getNormalisableRange()const override{return range;}
 float getValue()const override{return raw.load(std::memory_order_relaxed);}
 float getDefaultValue()const override{return convertTo0to1(initialPlain);}
 int getNumSteps()const override{return juce::AudioProcessorParameterWithID::getNumSteps();}
 void setValue(float n)override{if(!std::isfinite(n))return;n=juce::jlimit(0.f,1.f,n);if(!group.write(axis,n))return;raw.store(n,std::memory_order_relaxed);++externalWrites;}
 juce::String getText(float n,int)const override{return juce::String(convertFrom0to1(n),unit=="%"?0:1)+" "+unit;}
 // Text entry is a normalized ingress, separate from the slider's legal-step
 // conversion. Preserve the source text normalizer before history suppression.
 float getValueForText(const juce::String& text)const override {
  const auto* begin=text.toRawUTF8();char* end=nullptr;
  const double parsed=std::strtod(begin,&end);
  if(end!=begin && (!std::isfinite(parsed)||!std::isfinite(float(parsed))))return getValue();
  float normalized=0.f;
  if(h007::textRaw(axis,begin,normalized))return normalized;
  // Unhandled tokens retain the existing float/range fallback without snap.
  // Keep JUCE's existing prefix fallback when the token is not a clean number.
  auto* tail=end;while(*tail==' '||*tail=='\t'||*tail=='\r'||*tail=='\n'||*tail=='\f'||*tail=='\v')++tail;
  const float plain=end!=begin && !*tail?float(parsed):text.getFloatValue();
  if(!std::isfinite(plain))return getValue();
  return range.convertTo0to1(plain);
 }
 float effective()const noexcept{return float(controlHistory().held);}// control actor diagnostics only
 const h007::Delivery& controlHistory()const noexcept{return group.controlSnapshot().history[axis];}
 std::uint64_t writeEpoch()const noexcept{return externalWrites;}
 void restoreRawQuiescent(float n)noexcept{raw.store(n,std::memory_order_relaxed);}
private:juce::NormalisableRange<float> range;float initialPlain;juce::String unit;int axis;h062::HistoryGroup& group;std::atomic<float>raw{};std::uint64_t externalWrites=0;
 static_assert(std::atomic<float>::is_always_lock_free);
};
}
