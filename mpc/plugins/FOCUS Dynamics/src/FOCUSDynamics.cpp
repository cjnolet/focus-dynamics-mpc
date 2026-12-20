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
#include "../../../../include/focus/assisted_native_save.hpp"
#if defined(FOCUS_H050_TEST)
extern void focus_h050_pin_hook(int);
extern void focus_h050_writer_hook(int);
#endif
#include "../../../../include/focus/history_publication.hpp"
#if defined(FOCUS_H031_TEST)
extern void focus_h031_pin_hook(int);
#endif
#include "../../../../include/focus/spectrum_analyzer.hpp"
#include "../../../../include/focus/priority_control_display.hpp"
#include "../../../../include/focus/quick_match_authority.hpp"
#include "../../../../include/focus/quick_match_state.hpp"
#include "../../../../include/focus/committed_output.hpp"
#include "../../../../include/focus/state_ingress.hpp"
#include "../../../../include/focus/trim_publication.hpp"
#include <atomic>
#if defined(FOCUS_H020_TEST)
extern void focus_h020_audio_boundary(int);
#endif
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
        info.version=10000; info.isInstrument=false; info.numInputs=2; info.numOutputs=2;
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
        initializeHistoryQuiescent(nullptr);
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
        if(!std::isfinite(n))return;
        if(i!=Output){mpc::Plugin::setNormalised(i,n);return;}
        n=mpc::clamp(n,0.f,1.f);
        outputAuthority.hostWrite(n,param(Output).toPlain(n));matchAuthority.outputWritten();
        focus::QuickMatchAuthority::OwnedWrite owned(this);
        mpc::Plugin::setNormalised(i,n); // exact ingress n, mirror only
        if(!historyMirror)completeSaveOperation();
    }
    void set(int i,float plain) {
        if(!std::isfinite(plain))return;
        if(i>=0 && i<numParams())setNormalised(i,param(i).toNormalised(plain));
    }
    void notifyHostParameterChanged(int i) {
        if(host_ && effect_)host_(effect_,audioMasterAutomate,i,0,nullptr,i==Output?outputAuthority.read(2).normalized:getNormalised(i));
    }
    void parameterChanged(int index,float plain) override {
        if(focus::QuickMatchAuthority::isOwned(this))return;
        if((index>=Priority && index<=Mix) && !historyMirror) {
            const auto raw=mpc::Plugin::getNormalised(index);
            const auto applied=historyPublication.apply(index-Priority,raw,raw);
            // Four slots guarantee Accepted under the stated 1-writer/2-reader
            // nonwrapping contract. Exhaustion is explicit rejection of history
            // publication; no general host feedback/error protocol is claimed.
            if(applied==h031::Applied::Accepted)publishCurveTargets();
            else historyPublicationFailures.fetch_add(1);
        }
        if(index>=PriorityFreq && index<=PriorityOn && !historyMirror)publishCurveTargets();
        if(index==Output) {
            // Serialized direct SDK program/state/string setters have just
            // stored this exact raw n. QM NEVER writes this SDK mirror.
            outputAuthority.hostWrite(mpc::Plugin::getNormalised(Output),plain);
            matchAuthority.outputWritten();
        }
        if(index==QuickMatch) {
            // H013: each distinct positive public assignment is one serial action.
            if(plain>=.5f)performSerialCachedClick();
            else matchAuthority.buttonWritten(false);
        }
        if(userControl(index) && !historyMirror)
            completeSaveOperation((index>=Priority && index<=Mix)?index-Priority:-1,
                                  mpc::Plugin::getNormalised(index));
    }
    // Only effGetChunk below is a supported save entry in this prototype.
    // The inherited internalSaveState() bypass is deliberately not qualified.
    void saveExtraState(std::vector<std::uint8_t>& out) override { out.clear(); }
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
        if(!std::isfinite(n))return;
        if(i==Output)p->setNormalised(i,n);else p->originalSet(e,i,n);
    }
    static float ingressGet(AEffect* e,VstInt32 i) {
        auto* p=static_cast<FOCUSDynamics*>(e->object);
        return i==Output?p->outputAuthority.read(3).normalized:p->originalGet(e,i);
    }
    static VstIntPtr ingressDispatcher(AEffect* e,VstInt32 opcode,VstInt32 index,VstIntPtr value,void* ptr,float opt) {
        auto* p=static_cast<FOCUSDynamics*>(e->object);const auto original=p->originalDispatcher;
        if(opcode==effString2Parameter && ptr) {
            const auto* text=static_cast<const char*>(ptr);char* end=nullptr;
            const double parsed=std::strtod(text,&end);
            if(end!=text && !std::isfinite(parsed))return 0;
        }
        if(opcode==effGetChunk) {
            if(!ptr)return 0;
            *static_cast<void**>(ptr)=nullptr;
            try{return p->coherentSave(ptr);}catch(...){return 0;}
        }
        if(opcode==effString2Parameter && index==Mix) {
            float request=0.f;
            if(h007::textRaw(2,static_cast<const char*>(ptr),request)) {
                // Exact text inverse enters the ordinary normalized setter once:
                // SDK raw mirror, coherent history and save image share request.
                p->originalSet(e,index,request);return 1;
            }
        }
        if(opcode==effString2Parameter && (index==Priority || index==Tilt)) {
            float request=0.f;
            if(h007::textRaw(index-Priority,static_cast<const char*>(ptr),request)) {
                double effective=0.;char canonical[64];
                if(focus::NativeDbTextCodec::convert(index,static_cast<const char*>(ptr),effective)) {
                    const int count=std::snprintf(canonical,sizeof(canonical),"%.17g",effective);
                    if(count>0 && std::size_t(count)<sizeof(canonical)) {
                        p->historyMirror=true;
                        const auto ok=original(e,opcode,index,value,canonical,opt);
                        p->historyMirror=false;
                        if(ok) {
                            const auto applied=p->historyPublication.apply(index-Priority,request,p->mpc::Plugin::getNormalised(index));
                            if(applied==h031::Applied::Accepted)p->publishCurveTargets();
                            else p->historyPublicationFailures.fetch_add(1);
                            p->completeSaveOperation(index-Priority,request);
                        }
                        return ok;
                    }
                }
            }
        }
        if(opcode==effSetProgram) { // quiescent lifecycle only
            p->historyMirror=true;const auto ok=original(e,opcode,index,value,ptr,opt);p->historyMirror=false;
            p->initializeHistoryQuiescent(nullptr);return ok;
        }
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
        // State restore is quiescent. Stage/validate before any mutation.
        if(!ptr || value<16 || static_cast<std::uintmax_t>(value)>focus::StateIngress::maxBytes)return 0;
        try {
            auto* b=static_cast<const std::uint8_t*>(ptr);
            std::vector<std::uint8_t> staged(b,b+static_cast<std::size_t>(value));
            h007::Staged parsed;
            if(!h007::stage(staged.data(),staged.size(),*p,parsed))return 0;
            p->historyMirror=true;
            const auto loaded=original(e,opcode,index,static_cast<VstIntPtr>(parsed.legacy.size()),parsed.legacy.data(),opt);
            p->historyMirror=false;
            if(loaded) {
                if(parsed.extra==0 || parsed.extra==96 || parsed.extra==136)p->loadExtraState(nullptr,0);
                p->initializeHistoryQuiescent(&parsed.history);
            }
            return loaded;
        }catch(...){p->historyMirror=false;return 0;}
    }
    struct FrozenSdk {
        const FOCUSDynamics& p;const std::array<float,387>& raw;
        float getNormalised(int i)const noexcept{return raw[std::size_t(i)];}
        const mpc::Param& param(int i)const{return p.param(i);}
    };
    void initializeHistoryQuiescent(const h007::History* restored) noexcept {
        h031::Snapshot snapshot;
        for(int a=0;a<3;++a) {
            snapshot.publicRaw[a]=mpc::Plugin::getNormalised(Priority+a);
            snapshot.history[a]=restored?(*restored)[a]:h007::reset(a,snapshot.publicRaw[a]);
        }
        historyPublication.resetQuiescent(snapshot);audioHistory=snapshot;
        h050::Snapshot desired;desired.history=snapshot.history;
        captureSaveControls(desired);desiredSave.resetQuiescent(desired);
        publishCurveTargets();
    }
    static constexpr std::array<int,15> userIndices{{0,1,2,3,4,5,6,7,8,9,10,11,12,SpectrumMode,InputGain}};
    static bool userControl(int i) noexcept {
        return (i>=Output && i<=QuickMatch)||i==SpectrumMode||i==InputGain;
    }
    void captureSaveControls(h050::Snapshot& s) noexcept {
        for(std::size_t k=0;k<userIndices.size();++k)
            s.user[k]=mpc::Plugin::getNormalised(userIndices[k]);
        // H039 has ONE output writer: this serialized actor. No audio writer,
        // no lifecycle overlap. Its existing committed-output read cannot race
        // another publication here. Keep that unchanged authority/math.
        s.output=outputAuthority.read(1);s.user[0]=s.output.normalized;s.user[12]=0.f;
        for(int a=0;a<3;++a)s.history[a].raw=s.user[std::size_t(Priority+a)];
    }
    void completeSaveOperation(int axis=-1,float original=0.f) noexcept {
        auto s=desiredSave.writerCopy();
        if(axis>=0)h007::write(s.history[axis],axis,original);
        captureSaveControls(s);
#if defined(FOCUS_H050_TEST)
        desiredSave.publish(s,[](int stage){focus_h050_writer_hook(stage);});
#else
        desiredSave.publish(s);
#endif
    }
    VstIntPtr coherentSave(void* ptr) {
        // NonRT serialized, non-reentrant public save entry. No finite retry
        // refusal for legitimate contention. A stalled/unfair scheduler can
        // delay save indefinitely; writer/audio never wait for this reader.
        if(!desiredSave.beginSave())return 0; // invalid reentrant contract only
        h050::Snapshot desired;h050::Path path;
        do {
#if defined(FOCUS_H050_TEST)
            path=desiredSave.stepSave(desired,[](int stage){focus_h050_pin_hook(stage);});
#else
            path=desiredSave.stepSave(desired);
#endif
        } while(path==h050::Path::Pending);
        const auto& output=desired.output;
        std::array<float,387> raw;
        // Non-user monitors are independent atomic SDK samples, explicitly
        // outside the coherent desired-control transaction.
        for(int i=0;i<387;++i)raw[i]=mpc::Plugin::getNormalised(i);
        for(std::size_t k=0;k<userIndices.size();++k)raw[userIndices[k]]=desired.user[k];
        const FrozenSdk snapshot{*this,raw};
        h007::Bytes extra;
        if(output.exactOrigin())focus::QuickMatchState::encode({output.normalized,output.effectiveDb},extra);
        if(h007::hidden(desired.history,snapshot)) {
            h007::Bytes encoded;
            if(!h007::encode(desired.history,snapshot,encoded))return 0;
            extra.insert(extra.end(),encoded.begin(),encoded.end());
        }
        h007::Bytes next;next.reserve(9112);next.insert(next.end(),{'M','P','C','P'});
        h007::put32(next,2);h007::put32(next,387);
        for(int i=0;i<387;++i) {
            const auto& q=param(i);const auto n=std::min<std::size_t>(q.id.size(),255);
            next.push_back(static_cast<std::uint8_t>(n));next.insert(next.end(),q.id.begin(),q.id.begin()+n);
            h007::put32(next,h007::bits(q.toPlain(raw[i])));h007::put32(next,h007::bits(raw[i]));
        }
        h007::put32(next,static_cast<std::uint32_t>(extra.size()));next.insert(next.end(),extra.begin(),extra.end());
        coherentStateBuffer.swap(next);*static_cast<void**>(ptr)=coherentStateBuffer.data();
        return static_cast<VstIntPtr>(coherentStateBuffer.size());
    }

public:
    // H020: one serialized/non-reentrant control writer. Dynamics is audio-only.
    // Cache acquisition is ONE attempt; conflict retains the last coherent cache.
    void serialSnapshot(double* out) noexcept {
        const auto a=outputAuthority.read(1);
        out[0]=controlCache.trim;out[1]=controlCache.trim;out[2]=controlCache.valid?1.:0.;
        out[3]=a.effectiveDb;out[4]=a.normalized;out[5]=a.exactOrigin()?1.:0.;
        out[6]=a.resetEpoch;out[7]=consumedResetEpoch;out[8]=audioResetCount;
        out[9]=controlCache.blockEpoch;
    }
    void performSerialCachedClick() noexcept {
        focus::TrimPublication::Pin pin;
        if(trimPublication.tryPin(pin))controlCache=pin.value();
        const auto old=outputAuthority.read(1);
        const bool eligible=controlCache.valid && std::isfinite(controlCache.trim);
        if(eligible) {
            const double exact=focus::buttonOutputTarget(old.effectiveDb+controlCache.trim);
            const float normalized=param(Output).toNormalised(float(exact));
            focus::CommittedOutput::Record committed;
            if(outputAuthority.quickMatch(old,normalized,exact,committed))
                matchNotifications.fetch_or(MatchOutput,std::memory_order_release);
        }
        values_[QuickMatch]->store(0.f,std::memory_order_release);
        matchAuthority.cancelRequests();
        matchNotifications.fetch_or(MatchReset,std::memory_order_release);
    }
    bool formatValue(int index,float plain,std::string& out) override {
        if(index==Output){out=param(index).display(get(Output));return true;}
        if(index!=Threshold)return false;
        out=param(index).display(focus::quantizeThresholdDb(plain));return true;
    }
    void prepare(double sampleRate,int) override {
        rate=static_cast<float>(sampleRate);speedControl.reset();deliveredControls=focus::Parameters{};deliveredOutput={}; dsp.prepare(rate);spectrum.setSampleRate(rate);
        setLatency(dsp.latencySamples());inputSmoothing=1.-std::exp(-1./(.02*double(rate)));inputAmplitude=1.;
        matchCorrection.store(0.f,std::memory_order_relaxed);
        trimPublication.reset();controlCache={};audioBlockEpoch=audioResetCount=0;
        resetMatchAuthority();restoreMatchState();resetMeters();
    }
    void reset() override {
        dsp.reset();speedControl.reset();deliveredControls=focus::Parameters{};deliveredOutput={};inputAmplitude=1.; matchCorrection.store(0.f,std::memory_order_relaxed);
        trimPublication.reset();controlCache={};audioBlockEpoch=audioResetCount=0;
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
        // Reset request and exact target are read from ONE committed record.
        // Several parked clicks coalesce only their idempotent ratio reset;
        // every distinct click already committed its individually quantized target.
        if(outputAtEntry.resetEpoch!=consumedResetEpoch) {
            dsp.resetQuickMatchRatio();consumedResetEpoch=outputAtEntry.resetEpoch;++audioResetCount;
        }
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
        // ONE bounded audio acquisition. Conflict retains all three axes/history.
        {h031::Publication<>::Pin pin;if(historyPublication.tryPin(0,pin))audioHistory=pin.value();}
        p.priority=float(audioHistory.history[0].held);p.tilt=float(audioHistory.history[1].held);p.mix=float(audioHistory.history[2].held);p.priority_freq=focus::nativePriorityFrequency(getNormalised(PriorityFreq));
        p.priority_type=static_cast<focus::PriorityType>(getInt(PriorityType));
        p.priority_on_off=getInt(PriorityOn)==1;p.bypass=getBool(Bypass);
        // H013 serial control actions already committed before process entry.

        // Ordinary bypass holds the last active resolved image, including64-bit
        // Output even if a later requested host write replaces current authority.
        focus::Parameters delivered=p;
        if(bypass){delivered=deliveredControls;delivered.bypass=true;}
        else {deliveredControls=p;deliveredOutput={outputAtEntry.effectiveDb};}
        const bool capture=getInt(SpectrumMode)==1 && spectrum.beginInput(left,right,static_cast<std::size_t>(ctx.numFrames));
#if defined(FOCUS_H020_TEST)
        focus_h020_audio_boundary(1);
#endif
        dsp.process(left,right,static_cast<std::size_t>(ctx.numFrames),delivered,deliveredOutput);
#if defined(FOCUS_H020_TEST)
        focus_h020_audio_boundary(0);
#endif
        if(capture)spectrum.finishOutput(left,right);
        double ignoredProposal=0.;
        focus::TrimPublication::Snapshot published;
        published.valid=dsp.previewQuickMatch64(p,ignoredProposal);
        published.trim=dsp.quickMatchOffsetDb();published.processed=p;
        published.blockEpoch=++audioBlockEpoch;
        trimPublication.publish(published); // no wait, bounded 3-slot scan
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
#if defined(FOCUS_H050_TEST)
    h050::Assisted<4> desiredSave; // small tag space exercises real wrapper wrap
#else
    h050::Assisted<> desiredSave;
#endif
    h031::Publication<> historyPublication;
    h031::Snapshot audioHistory{}; // only audio; quiescent initialization above
    bool historyMirror=false; // only the serialized control writer/lifecycle
    std::atomic<std::uint32_t> historyPublicationFailures{0};
    std::vector<std::uint8_t> coherentStateBuffer; // one serialized save channel
    focus::TrimPublication trimPublication;
    // Independent ONE control writer -> ONE meter-worker reader. Its processed
    // payload is a held Priority/Tilt control image, never live gain reduction. This
    // instance is never reset while live; lifecycle changes publish normally.
    focus::TrimPublication curveTargetsPublication;
    focus::TrimPublication::Snapshot controlCache{}; // control writer only
    std::uint32_t audioBlockEpoch=0,consumedResetEpoch=0,audioResetCount=0; // audio only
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
    void publishCurveTargets() noexcept {
        // Called only by the existing serialized control writer, including
        // quiescent program/state initialization. Never borrow an audio-reader
        // channel or read audioHistory/dsp from the meter thread.
        const auto history=historyPublication.writerSnapshot();
        focus::TrimPublication::Snapshot view;
        view.processed.priority=float(history.history[0].held);
        view.processed.tilt=float(history.history[1].held);
        view.processed.priority_freq=focus::nativePriorityFrequency(getNormalised(PriorityFreq));
        view.processed.priority_type=static_cast<focus::PriorityType>(getInt(PriorityType));
        view.processed.priority_on_off=getInt(PriorityOn)==1;
        view.valid=1;curveTargetsPublication.publish(view);
        curveRefresh.store(true,std::memory_order_release);
    }
    bool publishCurve() {
        // The worker is the sole reader of this independent publication. Release
        // its pin before curve maths/host callbacks; a conflicting read skips
        // one UI tick. The visible Priority profile is not measured gain reduction.
        focus::Parameters target;
        {
            focus::TrimPublication::Pin pin;
            if(!curveTargetsPublication.tryPin(pin) || !pin.value().valid)return false;
            target=pin.value().processed;
        }
        const std::array<float,5> controls{{target.priority_freq,target.priority,target.tilt,float(target.priority_type),target.priority_on_off?1.f:0.f}};
        if(!curveRefresh.exchange(false,std::memory_order_acq_rel) && curveKnown && controls==lastCurveControls)return false;
        curveKnown=true;lastCurveControls=controls;
        const auto curve=focus::ui::priorityVisibleProfileCurve<CurvePoints>(controls[0],controls[1],controls[2],int(controls[3]),controls[4]>.5f);
        bool changed=false;
        for(int i=0;i<CurvePoints;++i) {
            const float db=curve[std::size_t(i)];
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
        consumedResetEpoch=outputAuthority.read(1).resetEpoch;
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
    static bool exactCommit(FOCUSDynamics& p,double db){auto old=p.outputAuthority.read(1);focus::CommittedOutput::Record out;const bool ok=p.outputAuthority.quickMatch(old,p.param(0).toNormalised(float(db)),db,out);if(ok)p.completeSaveOperation();return ok;}
    static void historyState(FOCUSDynamics& p,double* out) {
        h031::Publication<>::Pin pin;
        if(!p.historyPublication.tryPin(1,pin)){for(int i=0;i<10;++i)out[i]=NAN;return;}
        for(int a=0;a<2;++a){const auto& d=pin.value().history[a];out[a*5]=d.raw;out[a*5+1]=d.shell;out[a*5+2]=d.framework;out[a*5+3]=d.physical;out[a*5+4]=d.held;}
    }
    static void audioHistoryState(FOCUSDynamics& p,double* out) {
        for(int a=0;a<2;++a){const auto& d=p.audioHistory.history[a];out[a*5]=d.raw;out[a*5+1]=d.shell;out[a*5+2]=d.framework;out[a*5+3]=d.physical;out[a*5+4]=d.held;}
    }
    static void allHistoryState(FOCUSDynamics& p,double* out) {
        h031::Publication<>::Pin pin;
        if(!p.historyPublication.tryPin(1,pin)){for(int i=0;i<15;++i)out[i]=NAN;return;}
        for(int a=0;a<3;++a){const auto& d=pin.value().history[a];out[a*5]=d.raw;out[a*5+1]=d.shell;out[a*5+2]=d.framework;out[a*5+3]=d.physical;out[a*5+4]=d.held;}
    }
    static void allAudioHistoryState(FOCUSDynamics& p,double* out) {
        for(int a=0;a<3;++a){const auto& d=p.audioHistory.history[a];out[a*5]=d.raw;out[a*5+1]=d.shell;out[a*5+2]=d.framework;out[a*5+3]=d.physical;out[a*5+4]=d.held;}
    }
    static std::uint32_t historyErrors(FOCUSDynamics& p){return p.historyPublicationFailures.load();}
    static float mirror(FOCUSDynamics& p){return p.mpc::Plugin::getNormalised(0);}
    static void poison(FOCUSDynamics& p,float n){p.values_[0]->store(n);}
    static float processed(FOCUSDynamics& p){return focus::G004CoreTestAccess::processed(p.dsp);}
    static void notify(FOCUSDynamics& p){p.notifyHostParameterChanged(0);}
    static void setPlain(FOCUSDynamics& p,float value){p.set(0,value);}

};
extern "C" MPC_EXPORT void focus_g004_state(AEffect* e,double* out) {FocusQuickMatchTestAccess::state(*static_cast<FOCUSDynamics*>(e->object),out);}
extern "C" MPC_EXPORT void focus_g004_drain(AEffect* e) {FocusQuickMatchTestAccess::drain(*static_cast<FOCUSDynamics*>(e->object));}
#endif

// Test snapshot is called only by the serialized control writer, quiescent
// with audio when reading the final three instrumentation counters.
extern "C" MPC_EXPORT void focus_h020_snapshot(AEffect* e,double* out) {
    static_cast<FOCUSDynamics*>(e->object)->serialSnapshot(out);
}

#if defined(FOCUS_G004_TEST)
extern "C" MPC_EXPORT void focus_h007_stop(AEffect* e){FocusQuickMatchTestAccess::stopWorker(*static_cast<FOCUSDynamics*>(e->object));}
extern "C" MPC_EXPORT void focus_h007_history(AEffect* e,double* out){FocusQuickMatchTestAccess::historyState(*static_cast<FOCUSDynamics*>(e->object),out);}
extern "C" MPC_EXPORT int focus_h007_exact(AEffect* e,double db){return FocusQuickMatchTestAccess::exactCommit(*static_cast<FOCUSDynamics*>(e->object),db);}
#endif

#if defined(FOCUS_G004_TEST)
extern "C" MPC_EXPORT void focus_h053_history(AEffect* e,double* out){FocusQuickMatchTestAccess::allHistoryState(*static_cast<FOCUSDynamics*>(e->object),out);}
#endif
