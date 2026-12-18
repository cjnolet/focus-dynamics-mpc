// Shared FOCUS core -> IDX-compatible threshold/priority dynamics -> output.
// Output is parameter zero so the MPC's load-time parameter nudge is harmless.
// Audio controls retain their IDX names, physical units and defaults.
#include "mpc_plugin.h"
#include "../../../../include/focus/dynamics.hpp"
#include "../../../../include/focus/spectrum_analyzer.hpp"
#include <atomic>
#include <chrono>
#include <cstdint>
#include <thread>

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
    bool formatValue(int index,float plain,std::string& out) override {
        if(index!=Threshold)return false;
        out=param(index).display(focus::quantizeThresholdDb(plain));return true;
    }
    void prepare(double sampleRate,int) override {
        rate=static_cast<float>(sampleRate); dsp.prepare(rate);spectrum.setSampleRate(rate);
        setLatency(dsp.latencySamples());inputSmoothing=1.-std::exp(-1./(.02*double(rate)));inputAmplitude=1.;
        matchCorrection.store(0.f,std::memory_order_relaxed);
        resetMeters();
    }
    void reset() override {
        dsp.reset();inputAmplitude=1.; matchCorrection.store(0.f,std::memory_order_relaxed);
        resetMeters();
    }
    void process(mpc::ProcessContext& ctx) override {
        if(ctx.numOutputs<2 || !ctx.outputs[0] || !ctx.outputs[1]) return;
        auto* left=ctx.outputs[0]; auto* right=ctx.outputs[1];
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
        p.output=get(Output);p.threshold=get(Threshold);p.auto_gain=getInt(AutoGain)==1;
        p.speed=get(Speed);p.knee=getInt(Knee)==1?focus::Knee::Soft:focus::Knee::Hard;
        p.priority=get(Priority);p.tilt=get(Tilt);p.mix=get(Mix);p.priority_freq=get(PriorityFreq);
        p.priority_type=static_cast<focus::PriorityType>(getInt(PriorityType));
        p.priority_on_off=getInt(PriorityOn)==1;p.bypass=getBool(Bypass);
        const bool capture=getInt(SpectrumMode)==1 && spectrum.beginInput(left,right,static_cast<std::size_t>(ctx.numFrames));
        dsp.process(left,right,static_cast<std::size_t>(ctx.numFrames),p);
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
        if(!p.bypass) dsp.quickMatch(p);
        matchCorrection.store(p.output-previous,std::memory_order_relaxed);
        if(getBool(QuickMatch)) {
            const float oldOutput=getNormalised(Output);
            set(Output,p.output);
            const bool outputChanged=getNormalised(Output)!=oldOutput;
            set(QuickMatch,0.f);
            matchNotifications.fetch_or(MatchReset | (outputChanged?MatchOutput:0),std::memory_order_release);
        }
    }
private:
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
MPC_PLUGIN_ENTRY(FOCUSDynamics)
