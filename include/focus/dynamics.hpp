#pragma once
#include <algorithm>
#include <array>
#include <cmath>
#include <cstddef>
#include <cstdint>
#include <cstring>
#include <limits>
#include "live_analysis.hpp"
#include "live_shelf.hpp"

// PRIVATE v1 RESEARCH: zero audio FIFO/latency. Causal analysis and BW6 shelf audio
// replace the delayed FFT path. Existing curve/envelope laws remain approximate.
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
    float output = 0.f;          // dB, -30 .. 24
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
        for(std::size_t b=0;b<bands;++b) {
            frequency[b]=float(801.8715932750625*std::pow(2.,(double(b)-7.)*.5760075835274948));
            timeFactor[b]=std::max(1.f,std::sqrt(500.f/frequency[b]));
        }
        for(std::size_t b=0;b+1<bands;++b)crossovers[b]=std::sqrt(double(frequency[b])*frequency[b+1]);
        for(std::size_t b=0;b<bands;++b) {
            analysis[b].prepare(b?crossovers[b-1]:0.,b+1<bands?crossovers[b]:double(sr)*.5,sr,b==0,b+1==bands);
            for(std::size_t k=0;k<400;++k) {
                const double ms=double(k+1);
                attackTable[b][k]=float(1.-std::exp(-1./(double(sr)*ms*.001*double(timeFactor[b]))));
                releaseTable[b][k]=float(1.-std::exp(-1./(double(sr)*std::max(10.,2.*ms)*.001*double(timeFactor[b]))));
            }
        }
        for(std::size_t b=0;b+1<bands;++b)shelves[b].prepare(crossovers[b],sr);
        sixthRoot.prepare();
        for(std::size_t i=0;i<amplitudeTable.size();++i)amplitudeTable[i]=float(std::pow(10.,(-120.+.005*double(i))/20.));
        for(std::size_t i=0;i<logMantissa.size();++i)logMantissa[i]=float(std::log2(1.+double(i)/1024.));
        constexpr double sigma=1.0758604549990405;
        for(std::size_t i=0;i<bellTable.size();++i) {const double x=double(i)/512.;bellTable[i]=float(std::exp(-.5*x*x/(sigma*sigma)));}
        controlSmoothing=1.-std::exp(-1./(double(sr)*.020));
        bypassSmoothing=1.-std::exp(-1./(double(sr)*.010));
        meterSmoothing=1.-std::exp(-1./(double(sr)*.3));
        reset();
    }
    void reset() noexcept {
        for(auto& filter:analysis)filter.reset();
        for(auto& shelf:shelves) {shelf.reset();shelf.setPoleRatio(1.);}
        energy={};reduction={};bandGain.fill(1.f);curveAmplitude.fill(1.f);
        inputPower=outputPower=wetPower=dryWetPower=0.;gain=blend=1.;
        virtualGain.fill(1.);virtualPower.fill(0.);
        processedOutput=std::numeric_limits<float>::quiet_NaN();
        virtualGainTarget.fill(1.);virtualMakeup=std::numeric_limits<float>::quiet_NaN();
        thresholdDrive=thresholdAmplitude=1.;kneeValue=1.;
        initialized=false;desiredSpeed=-1.f;curveValid=false;clock=0;
    }
    void quickMatch(Parameters& p) const noexcept {
        // Requested dry/bypass modes have no Output matching authority.
        if(p.bypass || std::clamp(finite(p.mix,100.f),0.f,100.f)<=0.f)return;
        // Fixed300ms quadratic functional prototype, evaluated at current blend.
        const double m=blend;
        if(!(m>0.) || !std::isfinite(m) || !(inputPower>1e-12) ||
           !(wetPower>1e-12) || !std::isfinite(dryWetPower))return;
        const double dry=1.-m;
        const double A=m*m*wetPower;
        const double B=2.*m*dry*dryWetPower;
        const double C=(dry*dry-1.)*inputPower;
        const double discriminant=B*B-4.*A*C;
        if(!(A>0.) || !(discriminant>=0.) || !std::isfinite(discriminant))return;
        const double q=-.5*(B+std::copysign(std::sqrt(discriminant),B));
        const double a=!std::signbit(B)?(q!=0.?C/q:0.):q/A;
        if(!(a>0.) || !std::isfinite(a))return;
        const float threshold=quantizeThresholdDb(finite(p.threshold,0.f));
        const float makeup=p.auto_gain?std::max(0.f,p.knee==Knee::Hard?
            (-threshold-14.4f)/3.05f:(-threshold-2.4f)/4.14f):0.f;
        // Preserve a settled, already matched Output at float precision.
        // One float amplitude ulp changes power by at most 2e+e^2. This also
        // covers the SDK's normalized/plain zero-dB roundtrip. The requested
        // Output must have been processed and its effective gain must have
        // settled; an earlier equal-power history cannot approve a new knob.
        constexpr double e=std::numeric_limits<float>::epsilon();
        constexpr double powerRoundoff=2.*e+e*e;
        if(p.output==processedOutput && float(gain)==amplitudeFromDb(p.output+makeup) &&
           std::abs(outputPower-inputPower)<=powerRoundoff*std::max(inputPower,outputPower))return;
        const double output=20.*std::log10(a)-double(makeup);
        if(std::isfinite(output))p.output=float(counterfactualOutput(std::clamp(output,-30.,24.)));
    }
    void process(float* left,float* right,std::size_t count,Parameters p) noexcept {
        if(!count)return;
        p.threshold=quantizeThresholdDb(finite(p.threshold,0.f));
        p.output=std::clamp(finite(p.output,0.f),-30.f,24.f);
        processedOutput=p.output;
        p.speed=std::clamp(finite(p.speed,10.f),1.f,400.f);
        p.mix=std::clamp(finite(p.mix,100.f),0.f,100.f);
        p.priority=std::clamp(finite(p.priority,0.f),-18.f,18.f);
        p.tilt=std::clamp(finite(p.tilt,0.f),-12.f,12.f);
        p.priority_freq=std::clamp(finite(p.priority_freq,1000.f),20.f,20000.f);
        const float makeup=p.auto_gain?std::max(0.f,p.knee==Knee::Hard?
            (-p.threshold-14.4f)/3.05f:(-p.threshold-2.4f)/4.14f):0.f;
        const double gainTarget=amplitudeFromDb(p.output+makeup);
        if(makeup!=virtualMakeup) {
            for(std::size_t j=0;j<virtualNodes;++j)
                virtualGainTarget[j]=amplitudeFromDb(float(-30.+54.*double(j)/64.)+makeup);
            virtualMakeup=makeup;
        }
        const double blendTarget=p.bypass?0.:double(p.mix)*.01;
        const double driveTarget=amplitudeFromDb(-p.threshold);
        const double amplitudeTarget=amplitudeFromDb(p.threshold);
        const double kneeTarget=p.knee==Knee::Soft?1.:0.;
        if(!initialized) {
            // Live development hypothesis: keep neutral reset control states.
            if(p.bypass)blend=0.;initialized=true;
        }
        setDesiredSpeed(p.speed);
        if(!curveValid || p.priority!=curvePriority || p.tilt!=curveTilt || p.priority_freq!=curveFrequency ||
           p.priority_type!=curveType || p.priority_on_off!=curveEnabled) {
            updateCurve(p);curvePriority=p.priority;curveTilt=p.tilt;curveFrequency=p.priority_freq;
            curveType=p.priority_type;curveEnabled=p.priority_on_off;curveValid=true;
        }
        for(std::size_t i=0;i<count;++i) {
            const double input[2]={finite(left[i],0.f),finite(right[i],0.f)};
            const double mid=.5*(input[0]+input[1]);
            thresholdDrive+=(driveTarget-thresholdDrive)*controlSmoothing;
            thresholdAmplitude+=(amplitudeTarget-thresholdAmplitude)*controlSmoothing;
            kneeValue+=(kneeTarget-kneeValue)*controlSmoothing;
            const double sq=thresholdAmplitude*thresholdAmplitude,four=sq*sq;
            const double minimumGain=four*four;
            for(std::size_t b=0;b<bands;++b) {
                const double instantaneous=std::abs(analysis[b].process(mid))*double(detectorScale);
                const double old=energy[b];
                energy[b]=old+(instantaneous-old)*double(instantaneous>old?attackCoeff[b]:releaseCoeff[b]);
                const double t=double(curveAmplitude[b])/thresholdDrive;
                const double hard=std::min(1.,t/std::max(energy[b],1e-30));
                const double soft=t/(t+energy[b]);
                const double oldGain=hard+kneeValue*(soft-hard);
                const double reciprocalGain=std::min(1.,t/std::max(energy[b]+kneeValue*t,1e-30));
                const double shaped=(kneeValue==0. || kneeValue==1.)?oldGain:
                    oldGain+0.0625*(reciprocalGain-oldGain);
                bandGain[b]=float(std::clamp(std::max(minimumGain,shaped),1e-20,1.));
            }
            // Ascending BW6 shelves: fixed zeros, envelope-controlled poles.
            // The top-band attenuation follows the cascade (static telescope).
            double wet[2]={input[0],input[1]};
            for(std::size_t edge=0;edge+1<bands;++edge) {
                const auto r=edge+1;
                const float ratio=sixthRoot(bandGain[r]/bandGain[edge]);
                shelves[edge].setPoleRatio(ratio);
                wet[0]=shelves[edge].process(wet[0],0);wet[1]=shelves[edge].process(wet[1],1);
            }
            wet[0]*=bandGain.back();wet[1]*=bandGain.back();
            // Live measured response starts on the event sample. These smoothers
            // update before audio and add no audio/control staging queue.
            gain+=(gainTarget-gain)*controlSmoothing;
            blend+=(blendTarget-blend)*(p.bypass?bypassSmoothing:controlSmoothing);
            double output[2];
            for(std::size_t c=0;c<2;++c)output[c]=std::clamp(input[c]+blend*(gain*wet[c]-input[c]),-.99,.99);
            left[i]=float(output[0]);right[i]=float(output[1]);
            for(std::size_t j=0;j<virtualNodes;++j) {
                virtualGain[j]+=(virtualGainTarget[j]-virtualGain[j])*controlSmoothing;
                const double pre0=input[0]+blend*(virtualGain[j]*wet[0]-input[0]);
                const double pre1=input[1]+blend*(virtualGain[j]*wet[1]-input[1]);
                const double post0=std::clamp(pre0,-.99,.99),post1=std::clamp(pre1,-.99,.99);
                const double power=.5*(post0*post0+post1*post1);
                virtualPower[j]+=meterSmoothing*(power-virtualPower[j]);
            }
            inputPower+=meterSmoothing*(.5*(input[0]*input[0]+input[1]*input[1])-inputPower);
            outputPower+=meterSmoothing*(.5*(output[0]*output[0]+output[1]*output[1])-outputPower);
            wetPower+=meterSmoothing*(.5*(wet[0]*wet[0]+wet[1]*wet[1])-wetPower);
            dryWetPower+=meterSmoothing*(.5*(input[0]*wet[0]+input[1]*wet[1])-dryWetPower);
            if((clock++&63u)==63u)for(std::size_t b=0;b<bands;++b)reduction[b]=-20.f*log10Approx(bandGain[b]);
        }
    }
    const std::array<float,bands>& gainReductionDb() const noexcept {return reduction;}
    const std::array<double,bands>& detectorEnvelopes() const noexcept {return energy;}
    const std::array<float,bands>& currentBandGains() const noexcept {return bandGain;}
private:
    static constexpr std::size_t virtualNodes=65;
    // W026 fixed global clipped-power counterfactual bank; no retained audio.
    // Authority:2 first upward bracket,3 low endpoint,4 high endpoint; analytic is never selected.
    double counterfactualOutput(double analytic,int* authority=nullptr) const noexcept {
        for(std::size_t j=0;j+1<virtualNodes;++j) {
            const double lower=virtualPower[j],upper=virtualPower[j+1];
            if(lower<=inputPower && inputPower<=upper && upper>lower) {
                const double fraction=(inputPower-lower)/(upper-lower);
                const double lowGain=std::pow(10.,(-30.+54.*double(j)/64.)/20.);
                const double highGain=std::pow(10.,(-30.+54.*double(j+1)/64.)/20.);
                const double manual=lowGain+fraction*(highGain-lowGain);
                if(authority)*authority=2;
                return std::clamp(20.*std::log10(manual),-30.,24.);
            }
        }
        const bool lower=std::abs(virtualPower.front()-inputPower)<=std::abs(virtualPower.back()-inputPower);
        if(authority)*authority=lower?3:4;
        return lower?-30.:24.;
    }
    std::array<double,virtualNodes> virtualGain{},virtualGainTarget{},virtualPower{};
    float virtualMakeup=std::numeric_limits<float>::quiet_NaN();
    float processedOutput=std::numeric_limits<float>::quiet_NaN();
    static constexpr float detectorScale=1.00953175f;
    static float finite(float v,float fallback) noexcept {return std::isfinite(v)?v:fallback;}
    float amplitudeFromDb(float db) const noexcept {
        if(db==0.f)return 1.f;
        const double position=(std::clamp(double(db),-120.,60.)+120.)*200.;
        const auto index=std::size_t(position);if(index+1>=amplitudeTable.size())return amplitudeTable.back();
        return float(double(amplitudeTable[index])+(position-double(index))*(double(amplitudeTable[index+1])-double(amplitudeTable[index])));
    }
    float power10(float value) const noexcept {return amplitudeFromDb(20.f*value);}
    float fastLog2(float value) const noexcept {
        value=std::clamp(value,1e-30f,1e30f);
        std::uint32_t bits;std::memcpy(&bits,&value,sizeof(bits));
        const auto fraction=bits&0x7fffffu,index=fraction>>13;
        const float t=float(fraction&8191u)*(1.f/8192.f);
        return float(int((bits>>23)&255u)-127)+logMantissa[index]+t*(logMantissa[index+1]-logMantissa[index]);
    }
    float log10Approx(float value) const noexcept {return fastLog2(value)*.3010299956639811952f;}
    float bellWeight(float value) const noexcept {
        const float position=std::min(16.f,std::abs(value))*512.f;
        const auto index=std::size_t(position);if(index+1>=bellTable.size())return bellTable.back();
        const float t=position-float(index);return bellTable[index]+t*(bellTable[index+1]-bellTable[index]);
    }
    void setDesiredSpeed(float value) noexcept {
        if(value==desiredSpeed)return;desiredSpeed=value;
        const float at=value-1.f;const auto index=std::size_t(at);const auto next=std::min(std::size_t(399),index+1);const float t=at-float(index);
        for(std::size_t b=0;b<bands;++b) {
            attackCoeff[b]=attackTable[b][index]+t*(attackTable[b][next]-attackTable[b][index]);
            releaseCoeff[b]=releaseTable[b][index]+t*(releaseTable[b][next]-releaseTable[b][index]);
        }
    }
    void updateCurve(const Parameters& p) noexcept {
        // Empirical control curves fitted through the reference public interface.
        // Tilt pivots at 1 kHz independently of the Priority frequency control.
        std::array<float,bands> curve{};
        float normalize=0.f;
        if(p.priority_type==PriorityType::Bell) {
            float tiltEnergy=0.f,combinedEnergy=0.f,tiltReferenceEnergy=0.f;
            for(std::size_t b=0;b<bands;++b) {
                const float octaves=fastLog2(frequency[b]/std::clamp(p.priority_freq,20.f,20000.f));
                const float tiltOctaves=fastLog2(frequency[b]/1000.f);
                const float centered=octaves-(-0.618470812487771f);
                float weight=bellWeight(centered);
                float shape=p.priority_on_off?std::clamp(p.priority,-18.f,18.f)*weight*(0.9741608787921046f):0.f;
                tiltEnergy+=power10(std::clamp(p.tilt,-12.f,12.f)*std::clamp((tiltOctaves-(0.0f))*(0.2274437799520002f),-1.f,1.f)/10.f);
                const float tiltCurve=std::clamp(p.tilt,-12.f,12.f)*std::clamp((tiltOctaves-(0.0f))*(0.2274437799520002f),-1.f,1.f);
                curve[b]=shape+tiltCurve;
                combinedEnergy+=power10(curve[b]/(22.235610575870407f));
                tiltReferenceEnergy+=power10(tiltCurve/(22.235610575870407f));
            }
            normalize=(22.235610575870407f)*log10Approx(combinedEnergy/std::max(tiltReferenceEnergy,1e-15f)) + (0.45191603584026113f)*10.f*log10Approx(tiltEnergy/float(bands));
        } else {
            float tiltEnergy=0.f,combinedEnergy=0.f,tiltReferenceEnergy=0.f;
            const float priority=p.priority_on_off?std::clamp(p.priority,-18.f,18.f):0.f;
            const float amplitude=power10(priority/40.f);
            const float center=std::clamp(p.priority_freq,20.f,20000.f)*0.7071067811865475f;
            for(std::size_t b=0;b<bands;++b) {
                const float ratio=frequency[b]/center,ratio2=ratio*ratio;
                // Measured resonant shelf magnitude, with Q=1.
                const float numerator=(amplitude-ratio2)*(amplitude-ratio2)+amplitude*ratio2;
                const float denominator=(1.f-amplitude*ratio2)*(1.f-amplitude*ratio2)+amplitude*ratio2;
                float shape=priority*.5f+10.f*log10Approx(numerator/denominator);
                if(p.priority_type==PriorityType::HighShelf) shape=priority-shape;
                const float tiltOctaves=fastLog2(frequency[b]/1000.f);
                tiltEnergy+=power10(std::clamp(p.tilt,-12.f,12.f)*std::clamp((tiltOctaves-(0.0f))*(0.2274437799520002f),-1.f,1.f)/10.f);
                const float tiltCurve=std::clamp(p.tilt,-12.f,12.f)*std::clamp((tiltOctaves-(0.0f))*(0.2274437799520002f),-1.f,1.f);
                curve[b]=shape+tiltCurve;
                // Normalize over the sixteen processing bands.
                {combinedEnergy+=power10(curve[b]/20.f);
                    tiltReferenceEnergy+=power10(tiltCurve/20.f);}
            }
            normalize=20.f*log10Approx(combinedEnergy/std::max(tiltReferenceEnergy,1e-15f)) + (0.45191603584026113f)*10.f*log10Approx(tiltEnergy/float(bands));
        }

        for(std::size_t b=0;b<bands;++b)curveAmplitude[b]=amplitudeFromDb(curve[b]-normalize);
    }

    float sr=48000.f,desiredSpeed=-1.f;
    bool initialized=false,curveValid=false,curveEnabled=false;
    PriorityType curveType=PriorityType::Bell;
    float curvePriority=0.f,curveTilt=0.f,curveFrequency=1000.f;
    std::uint64_t clock=0;
    double gain=1.,blend=1.,inputPower=0.,outputPower=0.;
    double wetPower=0.,dryWetPower=0.;
    double thresholdDrive=1.,thresholdAmplitude=1.,kneeValue=1.;
    double controlSmoothing=0.,bypassSmoothing=0.,meterSmoothing=0.;
    std::array<live::AnalysisBand,bands> analysis{};
    std::array<live::Shelf,bands-1> shelves{};live::SixthRoot sixthRoot;
    std::array<double,bands> energy{};
    std::array<double,bands-1> crossovers{};
    std::array<float,bands> frequency{},timeFactor{},curveAmplitude{},bandGain{},reduction{},attackCoeff{},releaseCoeff{};
    std::array<std::array<float,400>,bands> attackTable{},releaseTable{};
    std::array<float,36001> amplitudeTable{};
    std::array<float,1025> logMantissa{};
    std::array<float,8193> bellTable{};
};
using Dynamics=LiveDynamics;
}
