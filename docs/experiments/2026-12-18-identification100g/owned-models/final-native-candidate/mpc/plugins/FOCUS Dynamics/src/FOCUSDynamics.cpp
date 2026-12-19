// Shared FOCUS core -> IDX-compatible threshold/priority dynamics -> output.
// Output is parameter zero so the MPC's load-time parameter nudge is harmless.
// Audio controls retain their IDX names, physical units and defaults.
#include "mpc_plugin.h"
#include "../../../../include/focus/dynamics.hpp"
#include "../../../../include/focus/speed_control_codec.hpp"
#include "../../../../include/focus/frequency_control_codec.hpp"
#include "../../../../include/focus/mix_control_codec.hpp"
#include "../../../../include/focus/native_db_text_codec.hpp"
#include "../../../../include/focus/button_output_codec.hpp"
#include <cstdio>
#include "../../../../include/focus/spectrum_analyzer.hpp"
#include "../../../../include/focus/quick_match_authority.hpp"
#include "../../../../include/focus/quick_match_state.hpp"
#include "../../../../include/focus/committed_output.hpp"
#include "../../../../include/focus/state_ingress.hpp"
#include <atomic>
#include <chrono>
#include <cstdint>
#include <thread>

#if defined(FOCUS_G027_TEST)
extern void focus_g027_output_boundary(int);
#endif
class FOCUSDynamics final : public mpc::Plugin {
public:
    enum { Output, Threshold, AutoGain, Speed, Knee, Priority, Tilt, Mix,
           PriorityFreq, PriorityType, PriorityOn, Bypass, QuickMatch, OutL, OutR, CurveStart, CurvePoints=184,
           SpectrumMode=CurveStart+CurvePoints, SpectrumPoints=focus::SpectrumAnalyzer::points,
           InputSpectrumStart=SpectrumMode+1, OutputSpectrumStart=InputSpectrumStart+SpectrumPoints,
           InputGain=OutputSpectrumStart+SpectrumPoints, InL, InR, Count };
    static mpc::PluginInfo makeInfo() {
        mpc::PluginInfo info;
        info.name="FOCUS Dynamics"; info.vendor="FreqHeads";
        info.uniqueId=MPC_FOURCC('F','Q','s','g');
        info.version=505; info.isInstrument=false; info.numInputs=2; info.numOutputs=2;
        info.latencySamples=0;info.tailSamples=44100;
        return info;
    }
    FOCUSDynamics() : mpc::Plugin(makeInfo()) {
        using namespace mpc;
        addParam(floatParam("output","Output",-30,24,0,"dB",1));
        addParam(floatParam("threshold","Threshold",-48,0,0,"dB",1));
        addParam(choiceParam("auto_gain","Auto Gain",{"Manual ","Auto "},1));
        addParam(logParam("speed","Speed",1,400,10,"ms",1));
        addParam(choiceParam("knee","Knee",{"Hard ","Soft "},1));
        addParam(floatParam("priority","Priority",-18,18,0,"dB",1));
        addParam(floatParam("tilt","Tilt",-12,12,0,"dB",1));
        addParam(floatParam("mix","Mix",0,100,100,"%",0));
        addParam(logParam("priority_freq","Priority Freq",20,20000,1000,"Hz",0));
        addParam(choiceParam("priority_type","Priority Type",{"Bell ","Lo-Shelf ","Hi-Shelf "},0));
        addParam(choiceParam("priority_on_off","Priority On/Off",{"Off ","On "},1));
        addParam(boolParam("bypass","Bypass",false));
        auto match=boolParam("quick_match","Quick Match",false);
        match.automatable=false;
        addParam(match);
        auto meterL=floatParam("out_l","Out L",-60,6,-60,"dBFS",1);
        auto meterR=floatParam("out_r","Out R",-60,6,-60,"dBFS",1);
        meterL.automatable=meterR.automatable=false;
        addParam(meterL);addParam(meterR);
        for(int i=0;i<CurvePoints;++i) {
            const auto id="ui_curve_"+std::to_string(i), name="UI Curve "+std::to_string(i);
            auto point=floatParam(id.c_str(),name.c_str(),-18,18,0,"dB",2);
            point.automatable=false;addParam(point);
        }
        auto spectrumMode=choiceParam("spectrum_mode","Spectrum Mode",{"Off ","Live ","Freeze "},0);
        spectrumMode.automatable=false;addParam(spectrumMode);
        for(int channel=0;channel<2;++channel) for(int i=0;i<SpectrumPoints;++i) {
            const auto id=std::string(channel?"ui_out_spectrum_":"ui_in_spectrum_")+std::to_string(i);
            const auto name=std::string(channel?"UI Out Spectrum ":"UI In Spectrum ")+std::to_string(i);
            auto monitor=floatParam(id.c_str(),name.c_str(),-72,0,-72,"dBFS",1);
            monitor.automatable=false;addParam(monitor);
        }
        addParam(floatParam("input_gain","Input",-30,24,0,"dB",1));
        auto inL=floatParam("in_l","In L",-60,6,-60,"dBFS",1);
        auto inR=floatParam("in_r","In R",-60,6,-60,"dBFS",1);
        inL.automatable=inR.automatable=false;addParam(inL);addParam(inR);
        addProgram("Full Reset",{0,0,1,10,1,0,0,100,1000,0,1,0,0});
        addProgram("Gentle Control",{0,-12,1,20,1,0,0,100,1000,0,1,0,0});
        addProgram("Bus Focus",{0,-24,1,10,1,0,0,75,1000,0,1,0,0});
        addProgram("Fast Hard",{0,-18,1,3,0,0,0,100,1000,0,1,0,0});
        outputAuthority.hostWrite(mpc::Plugin::getNormalised(Output),mpc::Plugin::get(Output));
        matchAuthority.outputWritten();audioOutput=outputAuthority.read(1);
        // Notify the host at UI rate, outside the real-time audio callback.
        meterThread=std::thread([this] {
            while(!stopMeters.load(std::memory_order_acquire)) {
                std::this_thread::sleep_for(std::chrono::milliseconds(33));
                if(stopMeters.load(std::memory_order_acquire)) break;
                bool changed=publishCurve();
                changed=publishSpectra() || changed;
                if(metersDirty.exchange(false,std::memory_order_acq_rel)) {
                    notifyHostParameterChanged(OutL);notifyHostParameterChanged(OutR);
                    notifyHostParameterChanged(InL);notifyHostParameterChanged(InR);
                    changed=true;
                }
                const auto matchChanges=publishMatchNotifications();
                if(changed || matchChanges)requestDisplayUpdate();
            }
        });
    }
    ~FOCUSDynamics() override {
        stopMeters.store(true,std::memory_order_release);
        if(meterThread.joinable())meterThread.join();
    }
    // Owned calls hide nonvirtual SDK accessors. SDK internals still use their
    // mirror; public hooks, formatValue and saveExtraState cover those read paths.
    float getNormalised(int i) const {
        return i==Output?outputAuthority.read(1).normalized:mpc::Plugin::getNormalised(i);
    }
    float get(int i) const {return param(i).toPlain(getNormalised(i));}
    void setNormalised(int i,float n) {
        if(i!=Output){mpc::Plugin::setNormalised(i,n);return;}
        n=mpc::clamp(n,0.f,1.f);
        outputAuthority.hostWrite(n,param(Output).toPlain(n));matchAuthority.outputWritten();
        focus::QuickMatchAuthority::OwnedWrite owned(this);
        mpc::Plugin::setNormalised(i,n); // exact ingress n, mirror only
    }
    void set(int i,float plain) {
        if(i>=0 && i<numParams())setNormalised(i,param(i).toNormalised(plain));
    }
    void notifyHostParameterChanged(int i) {
        if(host_ && effect_)host_(effect_,audioMasterAutomate,i,0,nullptr,i==Output?outputAuthority.read(2).normalized:getNormalised(i));
    }
    void parameterChanged(int index,float plain) override {
        if(focus::QuickMatchAuthority::isOwned(this))return;
        if(index==Output) {
            // Serialized direct SDK program/state/string setters have just
            // stored this exact raw n. QM NEVER writes this SDK mirror.
            outputAuthority.hostWrite(mpc::Plugin::getNormalised(Output),plain);
            matchAuthority.outputWritten();
        }
        if(index==QuickMatch)matchAuthority.buttonWritten(plain>=.5f);
    }
    void saveExtraState(std::vector<std::uint8_t>& out) override {
        out.clear();const auto record=outputAuthority.read(1);
        if(stateBuffer_.size()<27 || std::memcmp(stateBuffer_.data(),"MPCP",4) ||
           stateBuffer_[4]!=2 || stateBuffer_[12]!=6 || std::memcmp(stateBuffer_.data()+13,"output",6))return;
        auto put=[&](std::size_t at,float x){std::uint32_t n;std::memcpy(&n,&x,4);for(int i=0;i<4;++i)stateBuffer_[at+i]=std::uint8_t(n>>(8*i));};
        put(19,param(Output).toPlain(record.normalized));put(23,record.normalized);
        if(record.exactOrigin())focus::QuickMatchState::encode({record.normalized,record.effectiveDb},out);
    }
    void loadExtraState(const std::uint8_t* data,std::size_t size) override {
        const auto record=outputAuthority.read(1);focus::QuickMatchState::Value v;
        const bool exact=focus::QuickMatchState::decode(data,size,v) &&
            focus::QuickMatchState::sameNormalized(v.normalized,record.normalized) &&
            focus::QuickMatchState::sameNormalized(param(Output).toNormalised(float(v.exactDb)),record.normalized);
        focus::CommittedOutput::Record committed;
        if(exact)outputAuthority.restoreExact(record,v.exactDb,committed);
        else if(size==0)outputAuthority.restoreManual(record,param(Output).toPlain(record.normalized),committed);
        // Invalid nonempty payload never reaches this hook through G018 ingress.
    }
    static AEffect* installOutputIngress(AEffect* e) noexcept {
        if(e){auto* p=static_cast<FOCUSDynamics*>(e->object);
            p->originalDispatcher=e->dispatcher;p->originalSet=e->setParameter;p->originalGet=e->getParameter;
            e->dispatcher=&ingressDispatcher;e->setParameter=&ingressSet;e->getParameter=&ingressGet;}
        return e;
    }
private:
    AEffectDispatcherProc originalDispatcher=nullptr;
    AEffectSetParameterProc originalSet=nullptr;
    AEffectGetParameterProc originalGet=nullptr;
    static void ingressSet(AEffect* e,VstInt32 i,float n) {
        auto* p=static_cast<FOCUSDynamics*>(e->object);
        if(i==Output)p->setNormalised(i,n);else p->originalSet(e,i,n);
    }
    static float ingressGet(AEffect* e,VstInt32 i) {
        auto* p=static_cast<FOCUSDynamics*>(e->object);
        return i==Output?p->outputAuthority.read(3).normalized:p->originalGet(e,i);
    }
    static VstIntPtr ingressDispatcher(AEffect* e,VstInt32 opcode,VstInt32 index,VstIntPtr value,void* ptr,float opt) {
        auto* p=static_cast<FOCUSDynamics*>(e->object);const auto original=p->originalDispatcher;
        if(opcode==effString2Parameter && focus::NativeDbTextCodec::applies(index)) {
            double effective=0.;
            if(focus::NativeDbTextCodec::convert(index,static_cast<const char*>(ptr),effective)) {
                char canonical[64];
                const int count=std::snprintf(canonical,sizeof(canonical),"%.17g",effective);
                if(count>0 && std::size_t(count)<sizeof(canonical))
                    return original(e,opcode,index,value,canonical,opt);
            }
        }
        if(opcode!=effSetChunk)return original(e,opcode,index,value,ptr,opt);
        if(!ptr || value<16 || static_cast<std::uintmax_t>(value)>focus::StateIngress::maxBytes)return 0;
        std::vector<std::uint8_t> staged;
        try{auto* b=static_cast<const std::uint8_t*>(ptr);staged.assign(b,b+static_cast<std::size_t>(value));}catch(...){return 0;}
        focus::StateIngress::Result parsed;
        if(!focus::StateIngress::validate(staged.data(),staged.size(),*p,parsed))return 0;
        const auto loaded=original(e,opcode,index,value,staged.data(),opt);
        if(loaded && parsed.extraBytes==0)p->loadExtraState(nullptr,0);
        return loaded;
    }
public:
    bool formatValue(int index,float plain,std::string& out) override {
        if(index==Output){out=param(index).display(get(Output));return true;}
        if(index!=Threshold)return false;
        out=param(index).display(focus::quantizeThresholdDb(plain));return true;
    }
    void prepare(double sampleRate,int) override {
        rate=static_cast<float>(sampleRate);speedControl.reset();deliveredControls=focus::Parameters{};deliveredOutput={}; dsp.prepare(rate);spectrum.setSampleRate(rate);
        setLatency(dsp.latencySamples());inputSmoothing=1.-std::exp(-1./(.02*double(rate)));inputAmplitude=1.;
        matchCorrection.store(0.f,std::memory_order_relaxed);
        resetMatchAuthority();restoreMatchState();resetMeters();
    }
    void reset() override {
        dsp.reset();speedControl.reset();deliveredControls=focus::Parameters{};deliveredOutput={};inputAmplitude=1.; matchCorrection.store(0.f,std::memory_order_relaxed);
        resetMatchAuthority();restoreMatchState();resetMeters();
    }
    void process(mpc::ProcessContext& ctx) override {
        if(ctx.numOutputs<2 || !ctx.outputs[0] || !ctx.outputs[1]) return;
        auto* left=ctx.outputs[0]; auto* right=ctx.outputs[1];
        focus::CommittedOutput::Record observed;
        if(outputAuthority.tryRead(0,observed))audioOutput=observed;
        auto outputAtEntry=audioOutput;
        const auto matchTicket=matchAuthority.ticket();
        const float outputNormAtEntry=outputAtEntry.normalized;
        appliedOutputGeneration=outputAtEntry.hostWriteEpoch;
        // Audio uses the exact same committed target regardless of origin.
        dsp.restoreQuickMatchOutputState(param(Output).toPlain(outputAtEntry.normalized),outputAtEntry.effectiveDb);

        const float inputDb=get(InputGain);
        // A zero-dB value must survive the SDK's normalized float roundtrip.
        const float safeDb=std::isfinite(inputDb) && std::abs(inputDb)>54.f*std::numeric_limits<float>::epsilon()?std::clamp(inputDb,-30.f,24.f):0.f;
        const double target=safeDb==0.f?1.:std::pow(10.,double(safeDb)/20.);
        const bool bypass=getBool(Bypass);float inputPeaks[2]={0,0};
        for(int i=0;i<ctx.numFrames;++i) {
            const float l=ctx.numInputs>0 && ctx.inputs[0]?ctx.inputs[0][i]:0.f;
            const float r=ctx.numInputs>1 && ctx.inputs[1]?ctx.inputs[1][i]:l;
            inputAmplitude+=(target-inputAmplitude)*inputSmoothing;
            if(std::abs(target-inputAmplitude)<1e-12)inputAmplitude=target;
            const float gain=bypass?1.f:float(inputAmplitude);
            left[i]=(std::isfinite(l)?l:0.f)*gain;right[i]=(std::isfinite(r)?r:0.f)*gain;
            inputPeaks[0]=std::max(inputPeaks[0],std::abs(left[i]));
            inputPeaks[1]=std::max(inputPeaks[1],std::abs(right[i]));
        }
        focus::Parameters p;
        p.output=param(Output).toPlain(outputNormAtEntry);p.threshold=get(Threshold);p.auto_gain=getInt(AutoGain)==1;
        p.speed=speedControl.fromNormalized(getNormalised(Speed));p.knee=getInt(Knee)==1?focus::Knee::Soft:focus::Knee::Hard;
        p.priority=get(Priority);p.tilt=get(Tilt);p.mix=focus::nativeMixPercent(getNormalised(Mix));p.priority_freq=focus::nativePriorityFrequency(getNormalised(PriorityFreq));
        p.priority_type=static_cast<focus::PriorityType>(getInt(PriorityType));
        p.priority_on_off=getInt(PriorityOn)==1;p.bypass=getBool(Bypass);
        // Consume the parked public momentary action using the preceding observer image.
        const auto actionControls=p;
        if(getBool(QuickMatch)) {
            if(matchAuthority.canConsume(matchTicket) && std::isfinite(p.output)) {
                double exact=outputAtEntry.effectiveDb;
                const bool proposal=dsp.previewQuickMatch64(actionControls,exact);
                if(proposal)exact=focus::buttonOutputTarget(exact);
                const float wanted=param(Output).toNormalised(float(exact));
                focus::CommittedOutput::Record committedAuthority;
                const bool eligible=proposal && outputAtEntry.hostWriteEpoch==matchTicket.output && matchAuthority.stillCurrent(matchTicket);
#if defined(FOCUS_G027_TEST)
                focus_g027_output_boundary(0);
#endif
                if(eligible && outputAuthority.quickMatch(outputAtEntry,wanted,exact,committedAuthority)) {
#if defined(FOCUS_G027_TEST)
                    focus_g027_output_boundary(1);
#endif
                    // Record already includes origin and exact target. No second
                    // publisher, mirror write or state repair transaction follows.
                    auto consumed=actionControls;dsp.applyQuickMatch(consumed);
                    dsp.restoreQuickMatchOutputState(param(Output).toPlain(wanted),exact);
                    appliedOutputGeneration=committedAuthority.hostWriteEpoch;
                    if(!actionControls.bypass){deliveredControls=actionControls;
                        deliveredControls.output=param(Output).toPlain(wanted);deliveredOutput={exact};}
                    if(matchAuthority.sameRequest(matchTicket)) {
                        float down=1.f;values_[QuickMatch]->compare_exchange_strong(down,0.f,std::memory_order_acq_rel,std::memory_order_acquire);
                        matchAuthority.consumed(matchTicket);
                    }
                    matchNotifications.fetch_or(MatchReset | (wanted!=outputNormAtEntry?MatchOutput:0),std::memory_order_release);
                    outputAtEntry=committedAuthority;audioOutput=committedAuthority;
                    p.output=param(Output).toPlain(wanted);
                }else if(matchAuthority.sameRequest(matchTicket)) {
                    // A momentary request gets one attempt, including blocked proposals.
                    float down=1.f;values_[QuickMatch]->compare_exchange_strong(down,0.f,std::memory_order_acq_rel,std::memory_order_acquire);
                    matchAuthority.consumed(matchTicket);
                    matchNotifications.fetch_or(MatchReset,std::memory_order_release);
                }
            }else if(matchAuthority.sameRequest(matchTicket)) {
                float down=1.f;values_[QuickMatch]->compare_exchange_strong(down,0.f,std::memory_order_acq_rel,std::memory_order_acquire);
                matchAuthority.consumed(matchTicket);
                matchNotifications.fetch_or(MatchReset,std::memory_order_release);
            }
        }
        // Ordinary bypass holds the last active resolved image, including64-bit
        // Output even if a later requested host write replaces current authority.
        focus::Parameters delivered=p;
        if(bypass){delivered=deliveredControls;delivered.bypass=true;}
        else {deliveredControls=p;deliveredOutput={outputAtEntry.effectiveDb};}
        const bool capture=getInt(SpectrumMode)==1 && spectrum.beginInput(left,right,static_cast<std::size_t>(ctx.numFrames));
        dsp.process(left,right,static_cast<std::size_t>(ctx.numFrames),delivered,deliveredOutput);
        if(capture)spectrum.finishOutput(left,right);
        float peaks[2]={0,0};
        for(int i=0;i<ctx.numFrames;++i) {
            peaks[0]=std::max(peaks[0],std::abs(left[i]));
            peaks[1]=std::max(peaks[1],std::abs(right[i]));
        }
        const float fall=24.f*float(ctx.numFrames)/std::max(rate,8000.f);
        for(int channel=0;channel<2;++channel) {
            const float db=20.f*std::log10(std::max(peaks[channel],1e-3f));
            meterLevels[channel]=std::clamp(std::max(db,meterLevels[channel]-fall),-60.f,6.f);
            set(channel==0?OutL:OutR,meterLevels[channel]);
            const float inDb=20.f*std::log10(std::max(inputPeaks[channel],1e-3f));
            inputMeterLevels[channel]=std::clamp(std::max(inDb,inputMeterLevels[channel]-fall),-60.f,6.f);
            set(channel==0?InL:InR,inputMeterLevels[channel]);
        }
        metersDirty.store(true,std::memory_order_release);
        const float previous=p.output;
        if(!p.bypass)dsp.quickMatch(p); // preview must not reset/arm observer
        matchCorrection.store(p.output-previous,std::memory_order_relaxed);

    }
private:
    focus::NativeSpeedControlCodec speedControl;
    focus::Parameters deliveredControls;
    focus::Dynamics::DeliveredOutputTarget deliveredOutput{};
    friend struct FocusQuickMatchTestAccess;
    // Coalesce changes; the SDK reads latest Output when notifying the host.
    static constexpr std::uint32_t MatchReset=1u,MatchOutput=2u;
    std::uint32_t publishMatchNotifications() {
        const auto changes=matchNotifications.exchange(0,std::memory_order_acquire);
        if(changes & MatchOutput)notifyHostParameterChanged(Output);
        // An older reset must not erase a newer, unconsumed host click.
        if((changes & MatchReset) && getNormalised(QuickMatch)==0.f && host_ && effect_)
            host_(effect_,audioMasterAutomate,QuickMatch,0,nullptr,0.f);
        return changes;
    }
    bool publishCurve() {
        // UI worker only. Follow the committed core's shared threshold-profile
        // law, with a fixed 1 kHz Tilt pivot even when Priority is disabled.
        const std::array<float,5> controls{{get(PriorityFreq),get(Priority),get(Tilt),float(getInt(PriorityType)),float(getInt(PriorityOn))}};
        if(!curveRefresh.exchange(false,std::memory_order_acq_rel) && curveKnown && controls==lastCurveControls)return false;
        curveKnown=true;lastCurveControls=controls;
        const float amount=controls[4]>0.5f?controls[1]:0.f;
        const float shelfA=std::pow(10.f,amount/40.f),shelfCenter=controls[0]*.7071067811865475f;
        auto field=[&](float hz) {
            const float tilt=controls[2]*std::clamp(std::log2(hz/1000.f)*.2274437799520002f,-1.f,1.f);
            float shape=0.f;
            if(controls[3]<.5f) {
                const float x=std::log2(hz/controls[0])+.618470812487771f;
                shape=amount*.9741608787921046f*std::exp(-.5f*x*x/(1.0758604549990405f*1.0758604549990405f));
            } else {
                const float ratio=hz/shelfCenter,r2=ratio*ratio;
                const float num=(shelfA-r2)*(shelfA-r2)+shelfA*r2;
                const float den=(1.f-shelfA*r2)*(1.f-shelfA*r2)+shelfA*r2;
                shape=amount*.5f+10.f*std::log10(num/den);
                if(controls[3]>1.5f)shape=amount-shape;
            }
            return std::array<float,2>{{shape+tilt,tilt}};
        };
        const float scale=controls[3]<.5f?22.235610575870407f:20.f;
        float combined=0.f,reference=0.f,tiltEnergy=0.f;
        for(int i=0;i<16;++i) {
            const auto f=field(float(801.8715932750625*std::pow(2.,(i-7)*.5760075835274948)));
            combined+=std::pow(10.f,f[0]/scale);reference+=std::pow(10.f,f[1]/scale);tiltEnergy+=std::pow(10.f,f[1]/10.f);
        }
        const float normalize=scale*std::log10(combined/reference)+.45191603584026113f*10.f*std::log10(tiltEnergy/16.f);
        bool changed=false;
        for(int i=0;i<CurvePoints;++i) {
            const float hz=20.f*std::pow(1000.f,(i+.5f)/CurvePoints);
            const float db=std::clamp(field(hz)[0]-normalize,-18.f,18.f);
            if(std::abs(get(CurveStart+i)-db)>.001f) {set(CurveStart+i,db);notifyHostParameterChanged(CurveStart+i);changed=true;}
        }
        return changed;
    }
    bool publishSpectra() {
        const int mode=getInt(SpectrumMode);
        const bool modeChanged=mode!=lastSpectrumMode;
        if(modeChanged) {spectrum.restart(mode==0);lastSpectrumMode=mode;}
        if(mode==0 && !modeChanged)return false;
        if(mode==1)spectrum.update();
        if(mode==2)return false; // Freeze holds the exact last published traces.
        bool changed=false;
        for(int i=0;i<SpectrumPoints;++i) for(int channel=0;channel<2;++channel) {
            const int index=(channel?OutputSpectrumStart:InputSpectrumStart)+i;
            const float db=channel?spectrum.outputLevels()[i]:spectrum.inputLevels()[i];
            if(std::abs(get(index)-db)>.5f || (modeChanged && mode==0)) {
                set(index,db);notifyHostParameterChanged(index);changed=true;
            }
        }
        return changed;
    }
    void resetMeters() noexcept {
        curveRefresh.store(true,std::memory_order_release);
        meterLevels[0]=meterLevels[1]=inputMeterLevels[0]=inputMeterLevels[1]=-60.f;
        set(OutL,-60.f);set(OutR,-60.f);set(InL,-60.f);set(InR,-60.f);
        metersDirty.store(true,std::memory_order_release);
    }
    void resetMatchAuthority() noexcept {
        matchAuthority.cancelRequests();appliedOutputGeneration=outputAuthority.read(1).hostWriteEpoch;
        focus::QuickMatchAuthority::OwnedWrite owned(this);set(QuickMatch,0.f);
    }
    void restoreMatchState() noexcept {
        audioOutput=outputAuthority.read(1);
        dsp.restoreQuickMatchOutputState(param(Output).toPlain(audioOutput.normalized),audioOutput.effectiveDb);
    }
    focus::CommittedOutput outputAuthority;
    focus::CommittedOutput::Record audioOutput;
    focus::QuickMatchAuthority matchAuthority;
    std::uint32_t appliedOutputGeneration=0;
    focus::Dynamics dsp;
    focus::SpectrumAnalyzer spectrum;
    std::atomic<bool> curveRefresh{true};
    bool curveKnown=false;std::array<float,5> lastCurveControls{};
    int lastSpectrumMode=0;
    float rate=48000.f;
    std::atomic<float> matchCorrection{0.f};
    double inputAmplitude=1.,inputSmoothing=0.;
    float meterLevels[2]={-60.f,-60.f},inputMeterLevels[2]={-60.f,-60.f};
    static_assert(std::atomic<std::uint32_t>::is_always_lock_free,"Quick Match pending flags must be lock-free");
    std::atomic<std::uint32_t> matchNotifications{0};
    std::atomic<bool> metersDirty{false},stopMeters{false};
    std::thread meterThread;
};
static AEffect* createSdkEffect(audioMasterCallback host)
MPC_PLUGIN_ENTRY_BODY(FOCUSDynamics)
extern "C" MPC_EXPORT AEffect* VSTPluginMain(audioMasterCallback host) {
    return FOCUSDynamics::installOutputIngress(createSdkEffect(host));
}
#if defined(__APPLE__)
extern "C" MPC_EXPORT AEffect* main_macho(audioMasterCallback host){return VSTPluginMain(host);}
#endif

#if defined(FOCUS_G004_TEST)
namespace focus {
struct G004CoreTestAccess {
    static float processed(const Dynamics& d){return d.processedOutput;}
    static void state(const Dynamics& d,double* out) {
        out[3]=d.quickMatchOverrideValid?1.:0.;out[4]=d.quickMatchOverrideRaw;
        out[5]=d.quickMatchOverrideDb;out[6]=d.quickMatchObserver.value();out[7]=d.gain;
    }
};
}
struct FocusQuickMatchTestAccess {
    static void state(FOCUSDynamics& p,double* out) {
        out[0]=p.matchAuthority.outputGeneration();out[1]=p.appliedOutputGeneration;
        out[2]=p.get(FOCUSDynamics::Output);focus::G004CoreTestAccess::state(p.dsp,out);
    }
    static void drain(FOCUSDynamics& p){p.publishMatchNotifications();}
    static focus::CommittedOutput::Record authority(FOCUSDynamics& p){return p.outputAuthority.read(1);}
    static void stopWorker(FOCUSDynamics& p){p.stopMeters.store(true);if(p.meterThread.joinable())p.meterThread.join();}
    static bool exactCommit(FOCUSDynamics& p,double db){auto old=p.outputAuthority.read(1);focus::CommittedOutput::Record out;return p.outputAuthority.quickMatch(old,p.param(0).toNormalised(float(db)),db,out);}
    static float mirror(FOCUSDynamics& p){return p.mpc::Plugin::getNormalised(0);}
    static void poison(FOCUSDynamics& p,float n){p.values_[0]->store(n);}
    static float processed(FOCUSDynamics& p){return focus::G004CoreTestAccess::processed(p.dsp);}
    static void notify(FOCUSDynamics& p){p.notifyHostParameterChanged(0);}
    static void setPlain(FOCUSDynamics& p,float value){p.set(0,value);}

};
extern "C" MPC_EXPORT void focus_g004_state(AEffect* e,double* out) {FocusQuickMatchTestAccess::state(*static_cast<FOCUSDynamics*>(e->object),out);}
extern "C" MPC_EXPORT void focus_g004_drain(AEffect* e) {FocusQuickMatchTestAccess::drain(*static_cast<FOCUSDynamics*>(e->object));}
#endif
