// Shared FOCUS core -> IDX-compatible threshold/priority dynamics -> output.
// Output is parameter zero so the MPC's load-time parameter nudge is harmless.
// Audio controls retain their IDX names, physical units and defaults.
#include "mpc_plugin.h"
#include "../../../../include/focus/dynamics.hpp"
#include <atomic>
#include <chrono>
#include <thread>

class FOCUSDynamics final : public mpc::Plugin {
public:
    enum { Output, Threshold, AutoGain, Speed, Knee, Priority, Tilt, Mix,
           PriorityFreq, PriorityType, PriorityOn, Bypass, QuickMatch, OutL, OutR, Count };
    static mpc::PluginInfo makeInfo() {
        mpc::PluginInfo info;
        info.name="Focus Dynamics"; info.vendor="FreqHeads";
        info.uniqueId=MPC_FOURCC('F','Q','s','g');
        info.version=201; info.isInstrument=false; info.numInputs=2; info.numOutputs=2;
        info.tailSamples=0;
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
        addProgram("Full Reset",{0,0,1,10,1,0,0,100,1000,0,1,0,0});
        addProgram("Gentle Control",{0,-12,1,20,1,0,0,100,1000,0,1,0,0});
        addProgram("Bus Focus",{0,-24,1,10,1,0,0,75,1000,0,1,0,0});
        addProgram("Fast Hard",{0,-18,1,3,0,0,0,100,1000,0,1,0,0});
        // Notify the host at UI rate, outside the real-time audio callback.
        meterThread=std::thread([this] {
            while(!stopMeters.load(std::memory_order_acquire)) {
                std::this_thread::sleep_for(std::chrono::milliseconds(33));
                if(stopMeters.load(std::memory_order_acquire)) break;
                if(metersDirty.exchange(false,std::memory_order_acq_rel)) {
                    notifyHostParameterChanged(OutL);notifyHostParameterChanged(OutR);
                    requestDisplayUpdate();
                }
            }
        });
    }
    ~FOCUSDynamics() override {
        stopMeters.store(true,std::memory_order_release);
        if(meterThread.joinable())meterThread.join();
    }
    void prepare(double sampleRate,int) override {
        rate=static_cast<float>(sampleRate); dsp.prepare(rate);
        matchCorrection.store(0.f,std::memory_order_relaxed);
        resetMeters();
    }
    void reset() override {
        dsp.prepare(rate); matchCorrection.store(0.f,std::memory_order_relaxed);
        resetMeters();
    }
    void process(mpc::ProcessContext& ctx) override {
        if(ctx.numOutputs<2 || !ctx.outputs[0] || !ctx.outputs[1]) return;
        auto* left=ctx.outputs[0]; auto* right=ctx.outputs[1];
        for(int i=0;i<ctx.numFrames;++i) {
            const float l=ctx.numInputs>0 && ctx.inputs[0]?ctx.inputs[0][i]:0.f;
            const float r=ctx.numInputs>1 && ctx.inputs[1]?ctx.inputs[1][i]:l;
            left[i]=std::isfinite(l)?l:0.f;right[i]=std::isfinite(r)?r:0.f;
        }
        focus::Parameters p;
        p.output=get(Output);p.threshold=get(Threshold);p.auto_gain=getInt(AutoGain)==1;
        p.speed=get(Speed);p.knee=getInt(Knee)==1?focus::Knee::Soft:focus::Knee::Hard;
        p.priority=get(Priority);p.tilt=get(Tilt);p.mix=get(Mix);p.priority_freq=get(PriorityFreq);
        p.priority_type=static_cast<focus::PriorityType>(getInt(PriorityType));
        p.priority_on_off=getInt(PriorityOn)==1;p.bypass=getBool(Bypass);
        dsp.process(left,right,static_cast<std::size_t>(ctx.numFrames),p);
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
        }
        metersDirty.store(true,std::memory_order_release);
        const float previous=p.output;
        if(!p.bypass) dsp.quickMatch(p);
        matchCorrection.store(p.output-previous,std::memory_order_relaxed);
        if(getBool(QuickMatch)) {
            set(Output,p.output);
            set(QuickMatch,0.f);
        }
    }
private:
    void resetMeters() noexcept {
        meterLevels[0]=meterLevels[1]=-60.f;
        set(OutL,-60.f);set(OutR,-60.f);
        metersDirty.store(true,std::memory_order_release);
    }
    focus::Dynamics dsp;
    float rate=48000.f;
    std::atomic<float> matchCorrection{0.f};
    float meterLevels[2]={-60.f,-60.f};
    std::atomic<bool> metersDirty{false},stopMeters{false};
    std::thread meterThread;
};
MPC_PLUGIN_ENTRY(FOCUSDynamics)
