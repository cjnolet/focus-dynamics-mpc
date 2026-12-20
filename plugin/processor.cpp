#include <juce_audio_utils/juce_audio_utils.h>
#include <focus/dynamics.hpp>
#include <focus/control_delivery.hpp>
#include <focus/speed_control_codec.hpp>
#include <atomic>
#include <focus/desktop_output_parameter.hpp>
#include <focus/desktop_xml_state_v2.hpp>
#include <focus/trim_publication.hpp>
#include <focus/button_output_codec.hpp>
#include <cstring>
#include <limits>
#include <focus/history_parameter.hpp>
#include <focus/desktop_history_state.hpp>

#if defined(FOCUS_I090_PRIVATE_HYPOTHESIS_DIRECT_PERFORM_EDIT) && FOCUS_I090_PRIVATE_HYPOTHESIS_DIRECT_PERFORM_EDIT
#include "i090_private_feedback.hpp"
#else
// I090_EMPTY_DEFAULT
#endif
namespace h040 {
// The desktop parameter keeps JUCE's public continuous physical/normalised law.
// Audio re-enters the source public-text law, whose normalised channel is float.
inline float sourceSpeedNormalized(float physical) noexcept {
 const double state=std::log(double(physical))/std::log(std::pow(400.,.001));
 return float(std::clamp(state/1000.,0.,1.));
}
}
namespace {
// Exact H002/main parameter layout, except the explicit output-only branch.
using State = juce::AudioProcessorValueTreeState;
State::ParameterLayout layout(h062::HistoryGroup& historyGroup) {
    State::ParameterLayout result;
    auto continuous = [&](const char* id, const char* name, float low, float high,
                          float step, float initial, const char* unit, float centre = 0.f) {
        juce::NormalisableRange<float> range(low, high, step);
        if (centre > low && centre < high) range.setSkewForCentre(centre);
        const bool continuousSpeed = step == 0.f && std::strcmp(id, "speed") == 0;
        if (step > 0.f || continuousSpeed) {
            // Keep JUCE's conversion and snap ordinal, then represent each
            // advertised decimal step by its nearest binary32 value.
            const auto originalRange = range;
            const double decimalScale = continuousSpeed ? 100. : (step == .01f ? 100. : (step == .1f ? 10. : 1.));
            range = juce::NormalisableRange<float>(
                low, high,
                [originalRange](float, float, float normalised) {
                    return originalRange.convertFrom0to1(normalised);
                },
                [originalRange](float, float, float plain) {
                    return originalRange.convertTo0to1(plain);
                },
                [originalRange, decimalScale, continuousSpeed](float, float, float plain) {
                    const float snapped = originalRange.snapToLegalValue(plain);
                    const float canonical = float(std::round(double(snapped) * decimalScale) / decimalScale);
                    if (continuousSpeed) {
                        // Preserve established decimal settings through the
                        // float normalised channel without stepping off-grid values.
                        const double bound = 8. * double(std::numeric_limits<float>::epsilon())
                                           * std::max(1., std::abs(double(snapped)));
                        if (std::abs(double(canonical) - double(snapped)) > bound) return snapped;
                    }
                    return canonical;
                });
            range.interval = originalRange.interval;
            range.skew = originalRange.skew;
            range.symmetricSkew = originalRange.symmetricSkew;
        }
        const int historyAxis=std::strcmp(id,"priority")==0?0:(std::strcmp(id,"tilt")==0?1:(std::strcmp(id,"mix")==0?2:-1));
        if(historyAxis>=0){result.add(std::make_unique<h057::HistoryParameter>(id,name,range,initial,unit,historyAxis,historyGroup));return;}
        if (std::strcmp(id, "output") == 0) {
            result.add(std::make_unique<h038::DesktopOutputParameter>(range, initial));
            return;
        }
        result.add(std::make_unique<juce::AudioParameterFloat>(
            juce::ParameterID{id, 1}, name, range, initial,
            juce::AudioParameterFloatAttributes()
                .withStringFromValueFunction([suffix = juce::String(unit), thresholdParameter = juce::String(id) == "threshold"](float value, int) {
                    if (thresholdParameter) value = focus::quantizeThresholdDb(value);
                    return juce::String(value, suffix == "ms" ? 2 : (suffix == "Hz" || suffix == "%" ? 0 : 1))
                         + " " + suffix;
                })
                .withValueFromStringFunction([thresholdParameter = juce::String(id) == "threshold"](const juce::String& text) {
                    const auto value = text.getFloatValue();
                    return thresholdParameter ? focus::quantizeThresholdDb(value) : value;
                })));
    };
    auto choice = [&](const char* id, const char* name, juce::StringArray values, int initial) {
        result.add(std::make_unique<juce::AudioParameterChoice>(
            juce::ParameterID{id, 1}, name, values, initial));
    };
    result.add(std::make_unique<juce::AudioParameterBool>(juce::ParameterID{"bypass", 1}, "Bypass", false));
    // Quantize the effective Threshold in the shared DSP so every host uses the same tie rule.
    continuous("threshold", "Threshold", -48, 0, 0.f, 0, "dB");
    choice("auto_gain", "Auto Gain", {"Manual ", "Auto "}, 1);
    continuous("output", "Output", -30, 24, .1f, 0, "dB");
    continuous("speed", "Speed", 1, 400, 0.f, 10, "ms", 10);
    choice("knee", "Knee", {"Hard ", "Soft "}, 1);
    continuous("priority", "Priority", -18, 18, .1f, 0, "dB");
    continuous("tilt", "Tilt", -12, 12, .1f, 0, "dB");
    continuous("mix", "Mix", 0, 100, 1, 100, "%");
    continuous("priority_freq", "Priority Freq", 20, 20000, 1, 1000, "Hz", 1000);
    choice("priority_type", "Priority Type", {"Bell ", "Lo-Shelf ", "Hi-Shelf "}, 0);
    choice("priority_on_off", "Priority On/Off", {"Off ", "On "}, 1);
    return result;
}


#if defined(FOCUS_I090_PRIVATE_HYPOTHESIS_DIRECT_PERFORM_EDIT) && FOCUS_I090_PRIVATE_HYPOTHESIS_DIRECT_PERFORM_EDIT
class Processor final : public juce::AudioProcessor, public juce::VST3ClientExtensions, public i090::Provider {
#else
class Processor final : public juce::AudioProcessor {
#endif
public:
 Processor():AudioProcessor(BusesProperties().withInput("Input",juce::AudioChannelSet::stereo(),true).withOutput("Output",juce::AudioChannelSet::stereo(),true)),state(*this,nullptr,"FocusDynamics",layout(historyGroup)){
  const auto& ids=focus::controlDelivery::parameterIds;
  for(unsigned i=0;i<12;++i)values[i]=state.getRawParameterValue(ids[i]);output=static_cast<h038::DesktopOutputParameter*>(state.getParameter("output"));audioOutput=output->controlRecord();history[0]=static_cast<h057::HistoryParameter*>(state.getParameter("priority"));history[1]=static_cast<h057::HistoryParameter*>(state.getParameter("tilt"));history[2]=static_cast<h057::HistoryParameter*>(state.getParameter("mix"));
#if defined(FOCUS_I090_PRIVATE_HYPOTHESIS_DIRECT_PERFORM_EDIT) && FOCUS_I090_PRIVATE_HYPOTHESIS_DIRECT_PERFORM_EDIT
  std::array<juce::RangedAudioParameter*,12> parameters{};for(unsigned i=0;i<12;++i)parameters[i]=state.getParameter(ids[i]);i090Image.initialise(parameters);
#else
// I090_EMPTY_DEFAULT
#endif
 }
#if defined(FOCUS_I090_PRIVATE_HYPOTHESIS_DIRECT_PERFORM_EDIT) && FOCUS_I090_PRIVATE_HYPOTHESIS_DIRECT_PERFORM_EDIT
 juce::VST3ClientExtensions* getVST3ClientExtensions()override{return this;}
 void setIComponentHandler(Steinberg::FUnknown* handler)override{i090Handlers.replaceUnknown(handler);}
 void i090CaptureOriginalInput(const i090::InputBatch& batch)noexcept override{i090Image.capture(batch);}
 void i090FreezeCurrentDelivery()noexcept override{
  i090Current=i090ConsumeOrdinaryDelivery();i090CurrentReady=true;
  i090Image.makeSourceNotices();
 }
 void i090DispatchPrivate(const i090::ActualControllerAccess& controller)noexcept override{
  if(!i090Image.supported())return;
  auto* frequency=state.getParameter("priority_freq");
  for(unsigned n=0;n<i090Image.noticeCount();++n){
   const auto notice=i090Image.notice(n); // copy; host reentrancy never aliases source model
   i090LastDelivery=i090::dispatchPrivateHypothesisDirectPerformEdit(i090Handlers,controller,*frequency,notice.intent,notice.history,true);
  }
 }

#else
// I090_EMPTY_DEFAULT
#endif
 const juce::String getName()const override{return "Focus DX";}
 bool acceptsMidi()const override{return false;}bool producesMidi()const override{return false;}double getTailLengthSeconds()const override{return 1.;}
 int getNumPrograms()override{return 1;}int getCurrentProgram()override{return 0;}void setCurrentProgram(int)override{}const juce::String getProgramName(int)override{return "Full Reset";}void changeProgramName(int,const juce::String&)override{}
 bool isBusesLayoutSupported(const BusesLayout& b)const override{return b.getMainInputChannelSet()==juce::AudioChannelSet::stereo()&&b.getMainOutputChannelSet()==juce::AudioChannelSet::stereo();}
 void prepareToPlay(double r,int)override{rate=float(r);dsp.prepare(rate);setLatencySamples(dsp.latencySamples());initializeLifecycle();}
 void releaseResources()override{}void reset()override{dsp.reset();initializeLifecycle();}
 juce::AudioProcessorParameter*getBypassParameter()const override{return state.getParameter("bypass");}
 void processBlock(juce::AudioBuffer<float>& b,juce::MidiBuffer&)override{processAudio(b,false);}
 void processBlockBypassed(juce::AudioBuffer<float>& b,juce::MidiBuffer&)override{processAudio(b,true);}
 focus::Parameters requested()const noexcept{
  focus::Parameters p;p.bypass=value(0)>.5f;p.threshold=value(1);p.auto_gain=value(2)>.5f;p.output=output->convertFrom0to1(audioOutput.normalized);p.speed=value(4);p.knee=value(5)>.5f?focus::Knee::Soft:focus::Knee::Hard;p.priority=float(audioHistory.history[0].held);p.tilt=float(audioHistory.history[1].held);p.mix=float(audioHistory.history[2].held);p.priority_freq=value(9);p.priority_type=focus::PriorityType(juce::jlimit(0,2,int(value(10))));p.priority_on_off=value(11)>.5f;return p;
 }
 void processAudio(juce::AudioBuffer<float>& b,bool forceBypass){
  juce::ScopedNoDenormals denormals;if(b.getNumChannels()!=2){b.clear();return;}
#if defined(FOCUS_I090_PRIVATE_HYPOTHESIS_DIRECT_PERFORM_EDIT) && FOCUS_I090_PRIVATE_HYPOTHESIS_DIRECT_PERFORM_EDIT
  auto p=i090CurrentReady?i090Current:i090ConsumeOrdinaryDelivery();i090CurrentReady=false;
  p.bypass=p.bypass||forceBypass;auto image=p;
#else
  h038::DesktopOutputParameter::Record observed;if(output->tryAudio(observed))audioOutput=observed;
  {h031::Publication<1>::Pin pin;if(historyGroup.tryAudio(pin))audioHistory=pin.value();}
  if(audioOutput.resetEpoch!=consumedReset){dsp.resetQuickMatchRatio();consumedReset=audioOutput.resetEpoch;++resetCount;}
  dsp.restoreQuickMatchOutputState(output->convertFrom0to1(audioOutput.normalized),audioOutput.effectiveDb);
  auto p=requested();p.speed=speedControl.fromNormalized(h040::sourceSpeedNormalized(p.speed));p.bypass=p.bypass||forceBypass;auto image=p;
#endif
  if(p.bypass){image=delivered;image.bypass=true;}else{delivered=p;deliveredOutput={audioOutput.effectiveDb};}
  dsp.process(b.getWritePointer(0),b.getWritePointer(1),std::size_t(b.getNumSamples()),image,deliveredOutput);
  focus::TrimPublication::Snapshot s;double proposal=0;s.valid=dsp.previewQuickMatch64(p,proposal);s.trim=dsp.quickMatchOffsetDb();s.processed=p;s.blockEpoch=++blockEpoch;trim.publish(s);
 }
 // Each distinct invocation commits separately, even with no intervening audio.
 void applyQuickMatch(){focus::TrimPublication::Pin pin;if(trim.tryPin(pin))cache=pin.value();if(cache.valid&&std::isfinite(cache.trim))output->commitClick(focus::buttonOutputTarget(output->controlRecord().effectiveDb+cache.trim));}
 bool drainOutputNotifications(){return output->drainNotification();}
 bool hasEditor()const override{return true;}juce::AudioProcessorEditor*createEditor()override;
 void getStateInformation(juce::MemoryBlock& data)override{juce::ValueTree tree;if(h062::desktopHistory::save(state,*output,historyGroup.controlSnapshot(),tree).ok)if(auto xml=tree.createXml())copyXmlToBinary(*xml,data);}
 void setStateInformation(const void*data,int bytes)override{
  lastStateAccepted=false;if(!data||bytes<10)return;const auto*p=static_cast<const unsigned char*>(data);const auto magic=juce::ByteOrder::littleEndianInt(p),n=juce::ByteOrder::littleEndianInt(p+4);
  if(magic!=0x21324356u||n==0||n>65536||std::uint64_t(n)+9!=std::uint64_t(bytes)||p[8+n]!=0||std::memchr(p+8,0,n))return;
  juce::ValueTree parsed;if(!h062::desktopHistory::parseXml(juce::String::fromUTF8(reinterpret_cast<const char*>(p+8),int(n)),parsed).ok)return;
  h062::desktopHistory::Staged complete;if(!h062::desktopHistory::stage(parsed,state,complete).ok)return;const auto& staged=complete.base;
  // Entire schema validated before any mutation. External lifecycle quiescence
  // includes APVTS callbacks; allocation/callback exceptions are not rollback.
  state.replaceState(staged.ordinary);h038::DesktopOutputParameter::Record restored;
  const bool ok=output->tryRestoreQuiescent(staged.normalized,staged.effectiveDb,staged.origin,restored);
  if(!ok)return;historyGroup.restoreQuiescent(complete.history);for(int a=0;a<3;++a)history[a]->restoreRawQuiescent(complete.history.publicRaw[a]);initializeLifecycle();
#if defined(FOCUS_I090_PRIVATE_HYPOTHESIS_DIRECT_PERFORM_EDIT) && FOCUS_I090_PRIVATE_HYPOTHESIS_DIRECT_PERFORM_EDIT
  std::array<juce::RangedAudioParameter*,12> restoredParameters{};
  for(unsigned i=0;i<12;++i)restoredParameters[i]=state.getParameter(focus::controlDelivery::parameterIds[i]);
  i090Image.initialiseCanonical(restoredParameters,historyGroup.controlSnapshot().history[0]);
#endif
  lastStateAccepted=true;
 }
 // Owned read-only diagnostic seams: caller must be the control actor/quiescent.
 h038::DesktopOutputParameter::Record outputRecord()const{return output->controlRecord();}
 focus::TrimPublication::Snapshot cached()const{return cache;}
 std::uint64_t resets()const{return resetCount;}std::uint64_t consumed()const{return consumedReset;}
 bool stateAccepted()const{return lastStateAccepted;}State&parameters(){return state;}
 h031::Snapshot historySnapshot()const{return historyGroup.controlSnapshot();}
 h031::Snapshot audioHistorySnapshot()const{return audioHistory;}
private:
#if defined(FOCUS_I090_PRIVATE_HYPOTHESIS_DIRECT_PERFORM_EDIT) && FOCUS_I090_PRIVATE_HYPOTHESIS_DIRECT_PERFORM_EDIT
 focus::Parameters i090ConsumeOrdinaryDelivery(){
  h038::DesktopOutputParameter::Record observed;if(output->tryAudio(observed))audioOutput=observed;
  {h031::Publication<1>::Pin pin;if(historyGroup.tryAudio(pin))audioHistory=pin.value();}
  if(audioOutput.resetEpoch!=consumedReset){dsp.resetQuickMatchRatio();consumedReset=audioOutput.resetEpoch;++resetCount;}
  dsp.restoreQuickMatchOutputState(output->convertFrom0to1(audioOutput.normalized),audioOutput.effectiveDb);
  auto p=requested();p.speed=speedControl.fromNormalized(h040::sourceSpeedNormalized(p.speed));  if(i090Image.supported())i090Image.overlayFrequency(p);
  return p;
 }
 i090::HandlerSlot i090Handlers;i090::IncomingImage i090Image;
 focus::Parameters i090Current{};bool i090CurrentReady=false;
 i090::Delivery i090LastDelivery{};

#else
// I090_EMPTY_DEFAULT
#endif
 void initializeLifecycle(){audioHistory=historyGroup.controlSnapshot();speedControl.reset();delivered={};deliveredOutput={};trim.reset();cache={};blockEpoch=0;audioOutput=output->controlRecord();consumedReset=audioOutput.resetEpoch;resetCount=0;dsp.restoreQuickMatchOutputState(output->convertFrom0to1(audioOutput.normalized),audioOutput.effectiveDb);}
 float value(unsigned i)const noexcept{return values[i]->load(std::memory_order_relaxed);}
 h062::HistoryGroup historyGroup;h031::Snapshot audioHistory{};State state;std::array<h057::HistoryParameter*,3>history{};std::array<std::atomic<float>*,12>values{};h038::DesktopOutputParameter*output=nullptr;focus::Dynamics dsp;focus::NativeSpeedControlCodec speedControl;focus::TrimPublication trim;focus::TrimPublication::Snapshot cache{};h038::DesktopOutputParameter::Record audioOutput{};focus::Parameters delivered{};focus::Dynamics::DeliveredOutputTarget deliveredOutput{};float rate=48000;std::uint64_t consumedReset=0,resetCount=0;std::uint32_t blockEpoch=0;bool lastStateAccepted=false;
};

class Editor final : public juce::AudioProcessorEditor, private juce::Timer {
public:
    explicit Editor(Processor& owner) : AudioProcessorEditor(owner), processor(owner), controls(owner) {
        title.setText("FreqHeads | Focus DX", juce::dontSendNotification);
        title.setJustificationType(juce::Justification::centredLeft);
        addAndMakeVisible(title);
        match.setButtonText("Quick Match");
        match.onClick = [&owner] { owner.applyQuickMatch(); };
        addAndMakeVisible(match);
        addAndMakeVisible(controls);
        setSize(580, 560);
        setResizable(true, true);
        setResizeLimits(480, 420, 1000, 1000);
        startTimerHz(30);
    }
    void paint(juce::Graphics& g) override { g.fillAll(juce::Colour(0xff202428)); }
    void resized() override {
        auto area = getLocalBounds().reduced(12);
        auto header = area.removeFromTop(40);
        match.setBounds(header.removeFromRight(120).reduced(0, 4));
        title.setBounds(header);
        area.removeFromTop(8);
        controls.setBounds(area);
    }
private:
    void timerCallback() override { processor.drainOutputNotifications(); }
    Processor& processor;
    juce::Label title;
    juce::TextButton match;
    juce::GenericAudioProcessorEditor controls;
};

juce::AudioProcessorEditor* Processor::createEditor() { return new Editor(*this); }
}

juce::AudioProcessor* JUCE_CALLTYPE createPluginFilter() { return new Processor(); }
