#pragma once
#include <juce_audio_processors/juce_audio_processors.h>
#include "h033_bounded_token_authority.hpp" // enum only; no recycled token authorizes reset
#include <array>
namespace h038 {
using Origin=h033::Origin;
// ONE serialized, non-reentrant control actor, ONE audio reader. Lifecycle and
// save/restore quiescent. Public setter never waits, spins, allocates or drops.
// Current+one hazard exclude <=2 of 3 slots; single writer always finds a slot.
class DesktopOutputParameter final: public juce::RangedAudioParameter {
public:
 struct Record {float normalized=0;double effectiveDb=0;Origin origin=Origin::Manual;std::uint64_t resetEpoch=0,manualEpoch=0;};
 explicit DesktopOutputParameter(juce::NormalisableRange<float> r,float initial=0):RangedAudioParameter(juce::ParameterID{"output",1},"Output",juce::AudioProcessorParameterWithIDAttributes{}),range(std::move(r)),initialPlain(initial){ current.normalized=convertTo0to1(initial);current.effectiveDb=manualDb(current.normalized);for(auto& x:slots)x=current;getter.store(current.normalized); }
 const juce::NormalisableRange<float>& getNormalisableRange()const override{return range;}
 float getValue()const override{return getter.load(std::memory_order_seq_cst);}
 float getDefaultValue()const override{return convertTo0to1(initialPlain);}
 int getNumSteps()const override{return juce::AudioProcessorParameterWithID::getNumSteps();}
 void setValue(float n)override{if(std::isnan(n))n=getDefaultValue();current.normalized=canonicalNorm(n);current.effectiveDb=manualDb(current.normalized);current.origin=Origin::Manual;++current.manualEpoch;pending=false;publish();}
 float canonicalNorm(float n)const noexcept{return convertTo0to1(convertFrom0to1(n));}
 static double canonicalDb(float p)noexcept{const double x=double(p),w=std::floor(x);return w+.1*std::floor((x-w)*10.+.5);}
 double manualDb(float n)const noexcept{return canonicalDb(convertFrom0to1(n));}
 float exactNorm(double db)const noexcept{return convertTo0to1(float(db));}
 juce::String getText(float n,int)const override{return juce::String(convertFrom0to1(n),1)+" dB";}
 float getValueForText(const juce::String& t)const override{return convertTo0to1(t.getFloatValue());}
 const Record& controlRecord()const noexcept{return current;}// control actor only
 bool commitClick(double db)noexcept{if(!std::isfinite(db)||db< -60.||db>12.||current.resetEpoch==UINT64_MAX)return false;current.normalized=exactNorm(db);current.effectiveDb=db;current.origin=Origin::QuickMatch;++current.resetEpoch;pending=true;publish();return true;}
 bool tryAudio(Record& out)const noexcept{const auto s=active.load();hazard.store(s);if(active.load()!=s){hazard.store(vacant);return false;}out=slots[s];hazard.store(vacant);return true;}
 // Serialized control save sees its current complete record; no audio state.
 bool tryValueSnapshot(unsigned,Record& out)const noexcept{out=current;return true;}
 bool tryRestoreQuiescent(float n,double db,Origin o,Record& out)noexcept{
  if(!std::isfinite(n)||n<0||n>1||!std::isfinite(db)||db< -60||db>12||bits(canonicalNorm(n))!=bits(n))return false;
  if(o!=Origin::Manual&&o!=Origin::QuickMatch&&o!=Origin::RestoredQuickMatch)return false;
  if(o==Origin::Manual?doubleBits(db)!=doubleBits(manualDb(n)):bits(n)!=bits(exactNorm(db)))return false;
  current.normalized=n;current.effectiveDb=db;current.origin=o==Origin::Manual?o:Origin::RestoredQuickMatch;pending=false;publish();out=current;return true;
 }
 // Explicit permitted-control-thread pump. Coalesces to latest click; manual
 // ingress cancels pending. Callback reentry is EXCLUDED, not silently rescued.
 bool drainNotification(){if(!pending)return false;pending=false;beginChangeGesture();sendValueChangedMessageToListeners(current.normalized);endChangeGesture();return true;}
private:
 static constexpr unsigned vacant=~0u;
 static std::uint32_t bits(float x)noexcept{std::uint32_t n;std::memcpy(&n,&x,4);return n;}
 static std::uint64_t doubleBits(double x)noexcept{std::uint64_t n;std::memcpy(&n,&x,8);return n;}
 void publish()noexcept{const auto c=active.load(),h=hazard.load();for(unsigned s=0;s<3;++s)if(s!=c&&s!=h){slots[s]=current;active.store(s);getter.store(current.normalized);return;}}
 static_assert(std::atomic<unsigned>::is_always_lock_free&&std::atomic<float>::is_always_lock_free);
 juce::NormalisableRange<float> range;float initialPlain;Record current{};std::array<Record,3>slots{};std::atomic<unsigned>active{0};mutable std::atomic<unsigned>hazard{vacant};std::atomic<float>getter{};bool pending=false;
};
}
