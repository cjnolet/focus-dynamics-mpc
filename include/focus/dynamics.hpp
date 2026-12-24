#pragma once
#include <dsp_lab/runtime_dynamics.hpp>
#include <algorithm>
#include <array>
#include <cmath>
#include <cstddef>
#include <cstdint>
#include <cstring>
#include <limits>
#include "live_analysis.hpp"
#include "live_shelf.hpp"
#include "priority_curve.hpp"
#include "quick_match_observer.hpp"

// PRIVATE F019: exact F016 plus recovered Priority/Tilt/static detector EQ.
// G002 private observer/click integration; NOT production or public-button qualification.
namespace focus {
inline float quantizeThresholdDb(float db) noexcept {
    const float scaled=std::abs(10.f*std::clamp(db,-48.f,0.f));
    const float lower=std::floor(scaled);
    // Absorb only the float error bound of the host's 48 dB normalized
    // roundtrip, so half-step values keep IDX's ties-away-from-zero rule.
    constexpr float tieTolerance=480.f*std::numeric_limits<float>::epsilon();
    const float nearest=std::abs(scaled-lower-.5f)<=tieTolerance?lower+1.f:std::floor(scaled+.5f);
    return nearest==0.f?0.f:-.1f*nearest;
}

enum class Knee { Hard, Soft };
enum class PriorityType { Bell, LowShelf, HighShelf };

// Names and user-facing units match the IDX VST3 audio parameters.
struct Parameters {
    bool bypass = false;
    float threshold = 0.f;       // dB, -48 .. 0
    bool auto_gain = true;       // Manual / Auto
    float output = 0.f;          // dB, -60 .. 12
    float speed = 10.f;          // ms, 1 .. 400
    Knee knee = Knee::Soft;
    float priority = 0.f;        // dB, -18 .. 18
    float tilt = 0.f;            // dB, -12 .. 12
    float mix = 100.f;           // percent, 0 .. 100
    float priority_freq = 1000.f;// Hz, 20 .. 20000
    PriorityType priority_type = PriorityType::Bell;
    bool priority_on_off = true;
};

class LiveDynamics {
public:
    static constexpr std::size_t bands=16;
    static int latencyForSampleRate(float) noexcept {return 0;}
    int latencySamples() const noexcept {return 0;}
    void prepare(float sampleRate) noexcept {
        sr=std::clamp(sampleRate,8000.f,192000.f);
        double edge=60.;
        for(std::size_t b=0;b<bands;++b) {
            frequency[b]=float(edge*.819140237224989);
            if(b+1<bands){crossovers[b]=double(float(edge));shelves[b].prepare(crossovers[b],sr);}
            edge*=1.4903335588875872;
        }
        analysis.prepare(sr);
        for(auto& section:finalSections)section.prepare(.6367471217919398,{1.,1.,1.});
        parameterPole=float(std::pow(.367879441,1./((double(sr)*20.)*.001)));
        for(std::size_t i=0;i<logMantissa.size();++i)logMantissa[i]=float(std::log2(1.+double(i)/1024.));
        controlSmoothing=1.-std::exp(-1./(double(sr)*.020));
        bypassSmoothing=1.-std::exp(-1./(double(sr)*.010));
        meterSmoothing=1.-std::exp(-1./(double(sr)*.3));
        quickMatchObserver.prepare(double(sr));
        reset();
    }
    void reset() noexcept {
        analysis.reset();
        for(auto& shelf:shelves) {shelf.reset();shelf.setGainRatio(1.f);}
        for(auto& section:finalSections){section.reset();section.setDirectGain(1.);}
        energy={};binaryEnvelope={};reciprocalWeight.fill(16.f);
        reduction={};bandGain.fill(1.f);curveAmplitude.fill(1.f);
        effectiveGain.fill(1.f);
        inputPower=outputPower=wetPower=dryWetPower=0.;gain=blend=1.;
        processedOutput=std::numeric_limits<float>::quiet_NaN();
        quickMatchObserver.reset();quickMatchOverrideValid=false;
        thresholdDrive=thresholdAmplitude=1.;kneeValue=1.;
        initialized=false;desiredSpeed=-1.f;curveValid=false;clock=0;idleCheckClock=0;
    }
    // Existing wrapper previews must not consume the meter or arm an override.
    void quickMatch(Parameters& p) const noexcept {quickMatchImpl(p,false);}
    void applyQuickMatch(Parameters& p) const noexcept {quickMatchImpl(p,true);}
    void resetQuickMatchRatio() const noexcept {quickMatchObserver.resetTrim();}
    double quickMatchOffsetDb() const noexcept {return quickMatchObserver.offsetDb();}
    // G004 transient wrapper handshake, no serialized fields.
    void invalidateQuickMatchOutput() noexcept {quickMatchOverrideValid=false;}
    void rebindQuickMatchOutput(float emittedRaw,float sdkRaw) noexcept {
        if(quickMatchOverrideValid && quickMatchOverrideRaw==emittedRaw)quickMatchOverrideRaw=sdkRaw;
    }
    bool quickMatchOutputState(float& raw,double& exact) const noexcept {
        if(!quickMatchOverrideValid)return false;
        raw=quickMatchOverrideRaw;exact=quickMatchOverrideDb;return true;
    }
    void restoreQuickMatchOutputState(float raw,double exact) noexcept {
        quickMatchOverrideRaw=raw;quickMatchOverrideDb=exact;quickMatchOverrideValid=true;
    }
    friend struct G004CoreTestAccess;

    // G019 delivered target image is independent of current Output authority.
    struct DeliveredOutputTarget { double db=0.; };
    DeliveredOutputTarget outputTarget(float raw) const noexcept {
        raw=std::clamp(finite(raw,0.f),-60.f,12.f);
        return {quickMatchOverrideValid && raw==quickMatchOverrideRaw?
            quickMatchOverrideDb:canonicalDb(raw)};
    }
    void process(float* left,float* right,std::size_t count,Parameters p) noexcept {
        process(left,right,count,p,outputTarget(p.output));
    }
    void process(float* left,float* right,std::size_t count,Parameters p,
                 DeliveredOutputTarget deliveredOutput) noexcept {
        if(!count)return;
        if((idleCheckClock++&63u)==0)analysis.certifyZeroInput();
        p.threshold=quantizeThresholdDb(finite(p.threshold,0.f));
        p.output=std::clamp(finite(p.output,0.f),-60.f,12.f);
        processedOutput=p.output;
        p.speed=std::clamp(finite(p.speed,10.f),1.f,400.f);
        p.mix=std::clamp(finite(p.mix,100.f),0.f,100.f);
        p.priority=std::clamp(finite(p.priority,0.f),-18.f,18.f);
        p.tilt=std::clamp(finite(p.tilt,0.f),-12.f,12.f);
        p.priority_freq=std::clamp(finite(p.priority_freq,1000.f),20.f,20000.f);
        // F030 coefficient-grid precision only; public event routing stays outside DSP.
        if(quickMatchOverrideValid && p.output!=quickMatchOverrideRaw)quickMatchOverrideValid=false;
        const double thresholdDb=canonicalDb(p.threshold);
        const double outputDb=deliveredOutput.db;
        const double makeup=p.auto_gain?std::max(0.,p.knee==Knee::Hard?
            (-thresholdDb-14.4)/3.05:(-thresholdDb-2.4)/4.14):0.;
        const float gainTarget=float(std::pow(10.,(outputDb+makeup)*.05));
        const double thresholdAmplitude64=std::pow(10.,thresholdDb*.05);
        const float amplitudeTarget=float(thresholdAmplitude64);
        const float blendTarget=float((double(p.mix)*.01)*(p.bypass?0.:1.));
        const float kneeTarget=p.knee==Knee::Soft?1.f:0.f;
        const std::array<float,4> globalEntry{thresholdAmplitude,gain,blend,kneeValue};
        const auto weightEntry=reciprocalWeight;
        initialized=true; // neutral defaults were initialized by reset(), before requested controls.
        setDesiredSpeed(p.speed);
        if(!curveValid || p.priority!=curvePriority || p.tilt!=curveTilt || p.priority_freq!=curveFrequency ||
           p.priority_type!=curveType || p.priority_on_off!=curveEnabled) {
            updateCurve(p);curvePriority=p.priority;curveTilt=p.tilt;curveFrequency=p.priority_freq;
            curveType=p.priority_type;curveEnabled=p.priority_on_off;curveValid=true;
        }
        // F015 GetWeight operation order, including repeated binary32 norm.
        // Keep the F016 threshold-amplitude conversion boundary fixed.
        const auto weightTarget=priority::reciprocals(priorityCurve,thresholdAmplitude64);
        constexpr float minimumThreshold=15.8489322662353515625f; // f32(pow(10,24/20))
        // GCC contraction-on changes rounding under the tiled schedule. Keep
        // its original loop until that complete-consumer policy is qualified.
#if defined(__clang__)
        // Fixed-point callbacks and overlapping channels use the original scalar
        // loop. Batch scratch/iteration is useful only for live analysis work.
        const auto lAddress=reinterpret_cast<std::uintptr_t>(left);
        const auto rAddress=reinterpret_cast<std::uintptr_t>(right);
        const auto distance=lAddress>rAddress?lAddress-rAddress:rAddress-lAddress;
        const bool scalarAnalysis=analysis.hasExactZeroInputCertificate() ||
            (distance && distance/sizeof(float)<count);
        if(scalarAnalysis) {
#endif
        for(std::size_t i=0;i<count;++i) {
            const double input[2]={finite(left[i],0.f),finite(right[i],0.f)};
            const double mid=(input[0]+input[1])*.5;
            thresholdAmplitude=smooth(amplitudeTarget,thresholdAmplitude,parameterPole);
            gain=smooth(gainTarget,gain,parameterPole);
            blend=smooth(blendTarget,blend,parameterPole);
            kneeValue=smooth(kneeTarget,kneeValue,parameterPole);
            for(std::size_t b=0;b<bands;++b)
                reciprocalWeight[b]=smooth(weightTarget[b],reciprocalWeight[b],parameterPole);
            const float sq=thresholdAmplitude*thresholdAmplitude;
            const float four=sq*sq,minimumGain=four*four;
            const auto instantaneous=analysis.process(mid);
            for(std::size_t b=0;b<bands;++b) {
                const float detector=priority::detectorMagnitude(instantaneous[b],audioEqGains[b],postEq);
                bandGain[b]=control(detector,binaryEnvelope[b],
                    reciprocalWeight[b],attackCoeff[b],releaseCoeff[b],
                    minimumThreshold,kneeValue,minimumGain);
                energy[b]=double(binaryEnvelope[b]); // preserve observer API type
                const float master=bandGain[b]*gain;
                const float mixed=master*blend;
                const float dry=1.f-blend;
                effectiveGain[b]=mixed+dry;
            }
            double wet[2]={input[0],input[1]};
            for(std::size_t edge=0;edge+1<bands;++edge) {
                const float ratio=effectiveGain[edge]/effectiveGain[edge+1];
                shelves[edge].setGainRatio(ratio);
                wet[0]=shelves[edge].process(wet[0],0);
                wet[1]=shelves[edge].process(wet[1],1);
            }
            finalSections[0].setDirectGain(double(effectiveGain[0]));
            finalSections[1].setDirectGain(1.);finalSections[2].setDirectGain(1.);
            for(auto& section:finalSections){wet[0]=section.process(wet[0],0);wet[1]=section.process(wet[1],1);}
            const float dryFactor=float((1.-double(blend))*(p.bypass?1.:0.));
            double output[2],unclippedOutput[2];
            for(std::size_t c=0;c<2;++c) {
                const double delta=input[c]-wet[c];
                const double routed=wet[c]+delta*double(dryFactor);
                unclippedOutput[c]=routed;
                output[c]=double(std::clamp(float(routed),-.99f,.99f));
            }
            left[i]=float(output[0]);right[i]=float(output[1]);
            // F021 taps after synthesis/bypass, before final float conversion/clamp.
            quickMatchObserver.process({input[0],input[1],unclippedOutput[0],unclippedOutput[1]});
            // Existing display power fields remain independent of trim semantics.
            inputPower+=meterSmoothing*(.5*(input[0]*input[0]+input[1]*input[1])-inputPower);
            outputPower+=meterSmoothing*(.5*(output[0]*output[0]+output[1]*output[1])-outputPower);
            if((clock++&63u)==63u)for(std::size_t b=0;b<bands;++b)reduction[b]=-20.f*log10Approx(bandGain[b]);
        }
#if defined(__clang__)
        } else {
        constexpr std::size_t analysisTile=32;
        constexpr std::size_t tileLimit=analysisTile;
        std::array<std::array<double,2>,analysisTile> tileInput;
        std::array<double,analysisTile> tileMid;
        std::array<std::array<float,bands>,analysisTile> tileBands;
        for(std::size_t begin=0;begin<count;begin+=tileLimit) {
            const auto tileCount=std::min(tileLimit,count-begin);
            for(std::size_t j=0;j<tileCount;++j) {
                tileInput[j]={finite(left[begin+j],0.f),finite(right[begin+j],0.f)};
                tileMid[j]=(tileInput[j][0]+tileInput[j][1])*.5;
            }
            analysis.processBlock<analysisTile>(tileMid.data(),tileBands.data(),tileCount);
            for(std::size_t j=0;j<tileCount;++j) {
            const std::size_t i=begin+j;
            const auto& input=tileInput[j];
            thresholdAmplitude=smooth(amplitudeTarget,thresholdAmplitude,parameterPole);
            gain=smooth(gainTarget,gain,parameterPole);
            blend=smooth(blendTarget,blend,parameterPole);
            kneeValue=smooth(kneeTarget,kneeValue,parameterPole);
            for(std::size_t b=0;b<bands;++b)
                reciprocalWeight[b]=smooth(weightTarget[b],reciprocalWeight[b],parameterPole);
            const float sq=thresholdAmplitude*thresholdAmplitude;
            const float four=sq*sq,minimumGain=four*four;
            const auto& instantaneous=tileBands[j];
            for(std::size_t b=0;b<bands;++b) {
                const float detector=priority::detectorMagnitude(instantaneous[b],audioEqGains[b],postEq);
                bandGain[b]=control(detector,binaryEnvelope[b],
                    reciprocalWeight[b],attackCoeff[b],releaseCoeff[b],
                    minimumThreshold,kneeValue,minimumGain);
                energy[b]=double(binaryEnvelope[b]); // preserve observer API type
                const float master=bandGain[b]*gain;
                const float mixed=master*blend;
                const float dry=1.f-blend;
                effectiveGain[b]=mixed+dry;
            }
            double wet[2]={input[0],input[1]};
            for(std::size_t edge=0;edge+1<bands;++edge) {
                const float ratio=effectiveGain[edge]/effectiveGain[edge+1];
                shelves[edge].setGainRatio(ratio);
                wet[0]=shelves[edge].process(wet[0],0);
                wet[1]=shelves[edge].process(wet[1],1);
            }
            finalSections[0].setDirectGain(double(effectiveGain[0]));
            finalSections[1].setDirectGain(1.);finalSections[2].setDirectGain(1.);
            for(auto& section:finalSections){wet[0]=section.process(wet[0],0);wet[1]=section.process(wet[1],1);}
            const float dryFactor=float((1.-double(blend))*(p.bypass?1.:0.));
            double output[2],unclippedOutput[2];
            for(std::size_t c=0;c<2;++c) {
                const double delta=input[c]-wet[c];
                const double routed=wet[c]+delta*double(dryFactor);
                unclippedOutput[c]=routed;
                output[c]=double(std::clamp(float(routed),-.99f,.99f));
            }
            left[i]=float(output[0]);right[i]=float(output[1]);
            // F021 taps after synthesis/bypass, before final float conversion/clamp.
            quickMatchObserver.process({input[0],input[1],unclippedOutput[0],unclippedOutput[1]});
            // Existing display power fields remain independent of trim semantics.
            inputPower+=meterSmoothing*(.5*(input[0]*input[0]+input[1]*input[1])-inputPower);
            outputPower+=meterSmoothing*(.5*(output[0]*output[0]+output[1]*output[1])-outputPower);
            if((clock++&63u)==63u)for(std::size_t b=0;b<bands;++b)reduction[b]=-20.f*log10Approx(bandGain[b]);
        }
        }
        }
#endif
        const std::array<float,4> globalTargets{amplitudeTarget,gainTarget,blendTarget,kneeTarget};
        float* lanes[4]={&thresholdAmplitude,&gain,&blend,&kneeValue};
        for(std::size_t j=0;j<4;++j)if(*lanes[j]==globalEntry[j])*lanes[j]=globalTargets[j];
        for(std::size_t b=0;b<bands;++b)if(reciprocalWeight[b]==weightEntry[b])reciprocalWeight[b]=weightTarget[b];
    }
    const std::array<float,bands>& gainReductionDb() const noexcept {return reduction;}
    const std::array<double,bands>& detectorEnvelopes() const noexcept {return energy;}
    const std::array<float,bands>& currentBandGains() const noexcept {return bandGain;}
private:
public:
    bool previewQuickMatch64(const Parameters& p,double& next) const noexcept {
        // Stronger Focus authority policies, not inferred vendor GUI guards.
        if(p.bypass || std::clamp(finite(p.mix,100.f),0.f,100.f)<=0.f ||
           !std::isfinite(p.output) || p.output!=processedOutput || !quickMatchObserver.valid())return false;
        const double current=quickMatchOverrideValid && p.output==quickMatchOverrideRaw?
            quickMatchOverrideDb:canonicalDb(p.output);
        const double threshold=canonicalDb(quantizeThresholdDb(finite(p.threshold,0.f)));
        const double makeup=p.auto_gain?std::max(0.,p.knee==Knee::Hard?
            (-threshold-14.4)/3.05:(-threshold-2.4)/4.14):0.;
        const float target=float(std::pow(10.,(current+makeup)*.05));
        constexpr double neutralBound=double(std::numeric_limits<float>::epsilon());
        if(gain==target && std::abs(double(quickMatchObserver.value())-1.)<=neutralBound) {
            next=current;return true;
        }
        next=std::clamp(current+quickMatchObserver.offsetDb(),-60.,12.);
        if(!std::isfinite(next))return false;
        return true;
    }
private:
    void quickMatchImpl(Parameters& p,bool consume) const noexcept {
        // Stronger Focus authority policies, not inferred vendor GUI guards.
        if(p.bypass || std::clamp(finite(p.mix,100.f),0.f,100.f)<=0.f ||
           !std::isfinite(p.output) || p.output!=processedOutput || !quickMatchObserver.valid())return;
        const double current=quickMatchOverrideValid && p.output==quickMatchOverrideRaw?
            quickMatchOverrideDb:canonicalDb(p.output);
        const double threshold=canonicalDb(quantizeThresholdDb(finite(p.threshold,0.f)));
        const double makeup=p.auto_gain?std::max(0.,p.knee==Knee::Hard?
            (-threshold-14.4)/3.05:(-threshold-2.4)/4.14):0.;
        const float target=float(std::pow(10.,(current+makeup)*.05));
        constexpr double neutralBound=double(std::numeric_limits<float>::epsilon());
        if(gain==target && std::abs(double(quickMatchObserver.value())-1.)<=neutralBound) {
            if(consume)quickMatchObserver.resetTrim();
            return;
        }
        const double next=std::clamp(current+quickMatchObserver.offsetDb(),-60.,12.);
        if(!std::isfinite(next))return;
        p.output=float(next);
        if(consume) {
            // GUI direct-realworld Output need not lie on the ordinary .1dB grid.
            quickMatchOverrideDb=next;quickMatchOverrideRaw=p.output;quickMatchOverrideValid=true;
            quickMatchObserver.resetTrim();
        }
    }
    mutable quickmatch::Observer quickMatchObserver{};
    mutable double quickMatchOverrideDb=0.;
    mutable float quickMatchOverrideRaw=0.f;
    mutable bool quickMatchOverrideValid=false;
    float processedOutput=std::numeric_limits<float>::quiet_NaN();
    // Old fitted detectorScale deliberately absent: 16/MinT is already in gain law.
    static float finite(float v,float fallback) noexcept {return std::isfinite(v)?v:fallback;}
    float fastLog2(float value) const noexcept {
        value=std::clamp(value,1e-30f,1e30f);
        std::uint32_t bits;std::memcpy(&bits,&value,sizeof(bits));
        const auto fraction=bits&0x7fffffu,index=fraction>>13;
        const float t=float(fraction&8191u)*(1.f/8192.f);
        return float(int((bits>>23)&255u)-127)+logMantissa[index]+t*(logMantissa[index+1]-logMantissa[index]);
    }
    float log10Approx(float value) const noexcept {return fastLog2(value)*.3010299956639811952f;}
    static float smooth(float target,float old,float pole) noexcept {
        return dsp_lab::runtime::smooth<float,dsp_lab::runtime::SmoothingForm::decay>(old,target,pole);
    }
    static float control(float x,float& envelope,float weight,float attack,float release,
                         float threshold,float knee,float floor) noexcept {
        // Per-band coefficients, weighting, knee and floor remain Focus-owned.
        return dsp_lab::runtime::reciprocalControl(x,envelope,weight,attack,release,threshold,knee,floor);
    }
    void setDesiredSpeed(float value) noexcept {
        if(value==desiredSpeed)return;desiredSpeed=value;
        const auto pole=[this](double ms){return std::pow(.367879441,1./((double(sr)*ms)*.001));};
        const double attack=pole(double(value)),release=pole(std::max(2.*double(value),10.));
        for(std::size_t b=0;b<bands;++b) {
            const double h=std::pow(std::min(double(frequency[b])/499.,1.),.5);
            attackCoeff[b]=float(1.-std::pow(attack,h));
            releaseCoeff[b]=float(1.-std::pow(release,h));
        }
    }
    static double canonicalDb(float value) noexcept {
        const double x=double(value),whole=std::floor(x);
        return whole+.1*std::floor((x-whole)*10.+.5);
    }
    void updateCurve(const Parameters& p) noexcept {
        // Stage1 is the exposed point. Independent stage0/5 carry Tilt.
        auto stages=priority::defaults();
        const double tiltDb=canonicalDb(p.tilt);
        stages[0].db=-tiltDb;stages[5].db=tiltDb;
        stages[1].db=canonicalDb(p.priority);stages[1].hz=double(p.priority_freq);
        stages[1].type=int(p.priority_type);stages[1].enabled=p.priority_on_off;
        priorityCurve=priority::combine(stages);
        for(std::size_t b=0;b<bands;++b)curveAmplitude[b]=float(priorityCurve.selected[b]);
        // Audio EQ is a distinct six-stage product; its unexposed dBs retain
        // their declared zero defaults. PostEQ0 preweights the detector.
        auto eqStages=priority::defaults();
        eqStages[1].hz=double(p.priority_freq);eqStages[1].type=int(p.priority_type);
        eqStages[1].enabled=p.priority_on_off;
        const auto audioCurve=priority::combine(eqStages);
        for(std::size_t b=0;b<bands;++b)audioEqGains[b]=float(audioCurve.selected[b]);
    }

    float sr=48000.f,desiredSpeed=-1.f;
    bool initialized=false,curveValid=false,curveEnabled=false;
    PriorityType curveType=PriorityType::Bell;
    float curvePriority=0.f,curveTilt=0.f,curveFrequency=1000.f;
    std::uint64_t clock=0,idleCheckClock=0;
    float gain=1.f,blend=1.f,parameterPole=0.f;
    double inputPower=0.,outputPower=0.;
    double wetPower=0.,dryWetPower=0.;
    double thresholdDrive=1.;
    float thresholdAmplitude=1.f,kneeValue=1.f;
    double controlSmoothing=0.,bypassSmoothing=0.,meterSmoothing=0.;
    priority::Curve priorityCurve{};
    std::array<float,bands> audioEqGains{};
    bool postEq=false; // declared hidden p71=0, not a new exposed control
    live::AnalysisBank analysis{};
    std::array<live::Shelf,bands-1> shelves{};
    std::array<live::ShelfSection,3> finalSections{};
    std::array<float,bands> binaryEnvelope{},reciprocalWeight{},effectiveGain{};
    std::array<double,bands> energy{};
    std::array<double,bands-1> crossovers{};
    std::array<float,bands> frequency{},timeFactor{},curveAmplitude{},bandGain{},reduction{},attackCoeff{},releaseCoeff{};
    std::array<std::array<float,400>,bands> attackTable{},releaseTable{};
    std::array<float,1025> logMantissa{};
};
using Dynamics=LiveDynamics;
}
