#pragma once
#include <array>
#include <algorithm>
#include <cmath>
#include <vector>
#include "peak_limiter.hpp"
#include "wet_mix.hpp"
#include "synthesis_kernels.hpp"
#include <cstddef>
#include <cstdint>
#include <cstring>
#include <limits>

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

class Dynamics {
public:
    static constexpr std::size_t bands=16;
    static int fftSizeForRate(float rate) noexcept {return rate<=12000?512:(rate<=24000?1024:(rate<=48000?2048:(rate<=96000?4096:8192)));}
    static int latencyForSampleRate(float rate) noexcept {const int n=fftSizeForRate(rate);return 5*n/8-1+std::max(64,n/32);}
    int latencySamples() const noexcept {return windowSize-1+limiter.latencySamples();}
    void prepare(float sampleRate) {
        sr=std::clamp(sampleRate,8000.f,192000.f);fftSize=fftSizeForRate(sr);
        hop=fftSize/8;windowSize=5*fftSize/8;capacity=2*fftSize;convolutionSize=2*hop;mask=std::size_t(capacity-1);
        partitions=(fftSize+hop)/hop;historyCursor=0;
        for(int c=0;c<2;++c) {raw[c].assign(capacity,0.f);}
        spectrum.assign(convolutionSize,{});scratch.assign(convolutionSize,{});
        std::vector<Complex> basis(bands*std::size_t(partitions)*std::size_t(convolutionSize));
        history.assign(std::size_t(partitions)*std::size_t(convolutionSize),{});
        prepareTransform(convolutionSize,twiddles,reverse);
        const auto analyticKernels=detail::makeSynthesisKernels(double(sr),fftSize);
        for(std::size_t b=0;b<bands;++b) {
            frequency[b]=float(801.8715932750625*std::pow(2.,(double(b)-7.)*.5760075835274948));
            timeFactor[b]=true?std::max(1.f,std::sqrt(500.f/frequency[b])):1.f;
            // Preserve all N+1 causal taps: h[0]=0 and h[1..N] are
            // the same lags -N/2+1..+N/2 as the frozen full convolution.
            // The ninth partition contains the positive support endpoint.
            for(int part=0;part<partitions;++part) {
                std::fill(scratch.begin(),scratch.end(),Complex{});
                for(int j=0;j<hop;++j) {
                    const int tap=part*hop+j;
                    if(tap>0 && tap<=fftSize)scratch[j]={analyticKernels[b*std::size_t(fftSize)+std::size_t(tap-1)],0.f};
                }
                transform(scratch,false,convolutionSize,twiddles,reverse);
                const auto base=(b*std::size_t(partitions)+std::size_t(part))*std::size_t(convolutionSize);
                for(int k=0;k<convolutionSize;++k)basis[base+std::size_t(k)]=scratch[k];
            }
        }
        groups=(int(bands)+3)/4;
        scratchFour.assign(convolutionSize,{});
        basisFour.assign(std::size_t(groups)*std::size_t(partitions)*std::size_t(convolutionSize),{});
        for(int group=0;group<groups;++group)for(int part=0;part<partitions;++part)for(int k=0;k<convolutionSize;++k) {
            auto& h=basisFour[(std::size_t(group)*std::size_t(partitions)+std::size_t(part))*std::size_t(convolutionSize)+std::size_t(k)];
            for(int lane=0;lane<4;++lane) {
                const auto b=std::size_t(group*4+lane);if(b>=bands)continue;
                const auto value=basis[(b*std::size_t(partitions)+std::size_t(part))*std::size_t(convolutionSize)+std::size_t(k)];
                h.re[lane]=value.re;h.im[lane]=value.im;
            }
        }
        bandFour.assign(std::size_t(groups)*std::size_t(hop),{});
        amplitudeTable.resize(36001);
        for(std::size_t i=0;i<amplitudeTable.size();++i)amplitudeTable[i]=float(std::pow(10.,(-120.+.005*double(i))/20.));
        thresholdSmoothing=1.-std::exp(-1./(double(sr)*.020));
        kneeSmoothing=1.-std::exp(-1./(double(sr)*.020));
        reset();
    }
    void reset() noexcept {
        for(int c=0;c<2;++c) {std::fill(raw[c].begin(),raw[c].end(),0.f);}
        energy={};reduction={};inputPower=outputPower=0.f;cursor=0;untilFrame=hop;historyCursor=0;
        std::fill(history.begin(),history.end(),Complex{});
        std::fill(bandFour.begin(),bandFour.end(),ComplexFour{});
        limiterUnmixed={};
        controlsInitialized=false;controlClock=0;controlMask=std::uint32_t(2*std::max(64,fftSize/32)-1);bandPosition=0;
        thresholdDrive=driveTarget=1.;thresholdAmplitude=amplitudeTarget=1.;kneeValue=kneeTarget=1.;curveAmplitude.fill(1.f);desiredSpeed=-1.f;pendingSpeed=10.f;
        limiter.prepare(std::max(1,fftSize/2048));wetMix.prepare(sr,static_cast<std::uint32_t>(2*limiter.latencySamples()));
    }
    void quickMatch(Parameters& p) const noexcept {
        if(inputPower>1e-12f && outputPower>1e-12f) p.output=std::clamp(p.output+10.f*std::log10(inputPower/outputPower),-30.f,24.f);
    }
    void process(float* left,float* right,std::size_t count,Parameters p) noexcept {
        // IDX applies Threshold in tenths of a dB, including normalized automation.
        p.threshold=quantizeThresholdDb(p.threshold);
        const float mix=std::clamp(p.mix,0.f,100.f)/100.f;
        const float threshold=std::clamp(p.threshold,-48.f,0.f);
        const float makeup=p.auto_gain?std::max(0.f,p.knee==Knee::Hard?
            (-threshold-14.4f)/3.05f:(-threshold-2.4f)/4.14f):0.f;
        const float out=std::pow(10.f,(std::clamp(p.output,-30.f,24.f)+makeup)/20.f);
        const float meter=1.f-std::exp(-1.f/(sr*.3f));
        const float desiredDrive=amplitudeFromDb(-threshold);
        const float desiredAmplitude=amplitudeFromDb(threshold);
        if(count && !controlsInitialized)initializeControls(p);
        if(count)pendingSpeed=std::clamp(p.speed,1.f,400.f);
        for(std::size_t i=0;i<count;++i) {
            const float input[2]={left[i],right[i]};raw[0][cursor]=input[0];raw[1][cursor]=input[1];
            if(--untilFrame==0) {renderFrame(p);untilFrame=hop;bandPosition=0;}
            const auto dryIndex=(cursor-std::size_t(windowSize-1))&mask;
            float wet[2]={raw[0][dryIndex],raw[1][dryIndex]};
            // IDX bounds gain reduction with the eighth power of a separately
            // smoothed forward Threshold amplitude, including the zero return.
            const float amplitude=float(thresholdAmplitude);
            const float squared=amplitude*amplitude;const float fourth=squared*squared;const float minimumGain=fourth*fourth;
            for(int group=0;group<groups;++group) {
                const auto& audio=bandFour[std::size_t(group)*std::size_t(hop)+std::size_t(bandPosition)];
                for(int lane=0;lane<4;++lane) {
                    const auto b=std::size_t(group*4+lane);if(b>=bands)continue;
                    const float instantaneous=std::abs(.5f*(audio.re[lane]+audio.im[lane]))*float(detectorScale);
                    const float e=energy[b];energy[b]=e+(instantaneous-e)*(instantaneous>e?attackCoeff[b]:releaseCoeff[b]);
                    const float t=curveAmplitude[b]/float(thresholdDrive);
                    float gain=1.f;
                    {
                        const float hard=std::min(1.f,t/std::max(energy[b],1e-30f));
                        const float soft=t/(t+energy[b]);
                        gain=std::max(minimumGain,kneeValue==0.?hard:(kneeValue==1.?soft:hard+float(kneeValue)*(soft-hard)));
                    }
                    wet[0]+=(gain-1.f)*audio.re[lane];wet[1]+=(gain-1.f)*audio.im[lane];
                    if(bandPosition+1==hop)reduction[b]=-20.f*std::log10(std::max(gain,1e-30f));
                }
            }
            float result[2]={wetMix.apply(raw[0][dryIndex],wet[0]),wetMix.apply(raw[1][dryIndex],wet[1])};
            const auto limiterSlot=cursor&511;
            limiterUnmixed[0][limiterSlot]=result[0];limiterUnmixed[1][limiterSlot]=result[1];
            limiter.process(result[0],result[1]);
            const auto limiterRead=(cursor-std::size_t(limiter.latencySamples()))&511;
            const float finalBlend=wetMix.blendValue();
            if(finalBlend!=1.f)for(int channel=0;channel<2;++channel) {
                const float dry=limiterUnmixed[channel][limiterRead];
                result[channel]=dry+finalBlend*(result[channel]-dry);
            }
            if(p.bypass) {const auto index=(cursor-std::size_t(latencySamples()))&mask;result[0]=raw[0][index];result[1]=raw[1][index];}
            left[i]=result[0];right[i]=result[1];
            inputPower+=meter*(.5f*(input[0]*input[0]+input[1]*input[1])-inputPower);
            outputPower+=meter*(.5f*(result[0]*result[0]+result[1]*result[1])-outputPower);
            wetMix.advance(out,mix);
            advanceControls(desiredDrive,p.knee==Knee::Soft?1.f:0.f,desiredAmplitude);
            if(++bandPosition==hop)bandPosition=0;
            cursor=(cursor+1)&mask;
        }
    }
    const std::array<float,bands>& gainReductionDb() const noexcept {return reduction;}
private:
    std::array<std::array<float,512>,2> limiterUnmixed{};
    static constexpr float detectorScale=1.00953175f;
    struct Complex {float re=0.f,im=0.f;};
    struct alignas(16) ComplexFour {float re[4]{},im[4]{};};
    static void prepareTransform(int n,std::vector<Complex>& tw,std::vector<int>& rev) {
        tw.resize(n/2);rev.resize(n);
        for(int i=0;i<n/2;++i) {const double a=-6.2831853071795864769*double(i)/n;tw[i]={float(std::cos(a)),float(std::sin(a))};}
        for(int i=0,j=0;i<n;++i) {rev[i]=j;int bit=n>>1;while(bit&&(j&bit)){j^=bit;bit>>=1;}if(bit)j^=bit;}
    }
    static void transform(std::vector<Complex>& v,bool inverse,int n,const std::vector<Complex>& tw,const std::vector<int>& rev) noexcept {
        for(int i=0;i<n;++i)if(rev[i]>i)std::swap(v[i],v[rev[i]]);
        for(int width=2;width<=n;width*=2) {const int half=width/2,step=n/width;
            for(int start=0;start<n;start+=width)for(int j=0;j<half;++j) {
                const auto w=tw[j*step],b=v[start+j+half],a=v[start+j];const float wi=inverse?-w.im:w.im;
                const float re=b.re*w.re-b.im*wi,im=b.re*wi+b.im*w.re;
                v[start+j]={a.re+re,a.im+im};v[start+j+half]={a.re-re,a.im-im};
            }
        }
        if(inverse){const float scale=1.f/n;for(auto& x:v){x.re*=scale;x.im*=scale;}}
    }
    static void transformFour(std::vector<ComplexFour>& v,int n,const std::vector<Complex>& tw,const std::vector<int>& rev) noexcept {
        for(int i=0;i<n;++i)if(rev[i]>i)std::swap(v[i],v[rev[i]]);
        for(int width=2;width<=n;width*=2) {const int half=width/2,step=n/width;
            for(int start=0;start<n;start+=width)for(int j=0;j<half;++j) {
                const auto w=tw[j*step];auto& av=v[start+j];auto& bv=v[start+j+half];const float wi=-w.im;
                for(int lane=0;lane<4;++lane) {
                    const float ar=av.re[lane],ai=av.im[lane],br=bv.re[lane],bi=bv.im[lane];
                    const float re=br*w.re-bi*wi,im=br*wi+bi*w.re;
                    av.re[lane]=ar+re;av.im[lane]=ai+im;bv.re[lane]=ar-re;bv.im[lane]=ai-im;
                }
            }
        }
        const float scale=1.f/n;for(auto& value:v)for(int lane=0;lane<4;++lane){value.re[lane]*=scale;value.im[lane]*=scale;}
    }
    void renderFrame(const Parameters& p) noexcept {
        // Empirical control curves fitted through the reference public interface.
        // Tilt pivots at 1 kHz independently of the Priority frequency control.
        std::array<float,bands> curve{};
        float normalize=0.f;
        if(p.priority_type==PriorityType::Bell) {
            float tiltEnergy=0.f,combinedEnergy=0.f,tiltReferenceEnergy=0.f;
            for(std::size_t b=0;b<bands;++b) {
                const float octaves=std::log2(frequency[b]/std::clamp(p.priority_freq,20.f,20000.f));
                const float tiltOctaves=std::log2(frequency[b]/1000.f);
                const float centered=octaves-(-0.618470812487771f);
                float weight=std::exp(-.5f*centered*centered/((1.0758604549990405f)*(1.0758604549990405f)));
                float shape=p.priority_on_off?std::clamp(p.priority,-18.f,18.f)*weight*(0.9741608787921046f):0.f;
                tiltEnergy+=std::pow(10.f,std::clamp(p.tilt,-12.f,12.f)*std::clamp((tiltOctaves-(0.0f))*(0.2274437799520002f),-1.f,1.f)/10.f);
                const float tiltCurve=std::clamp(p.tilt,-12.f,12.f)*std::clamp((tiltOctaves-(0.0f))*(0.2274437799520002f),-1.f,1.f);
                curve[b]=shape+tiltCurve;
                combinedEnergy+=std::pow(10.f,curve[b]/(22.235610575870407f));
                tiltReferenceEnergy+=std::pow(10.f,tiltCurve/(22.235610575870407f));
            }
            normalize=(22.235610575870407f)*std::log10(combinedEnergy/std::max(tiltReferenceEnergy,1e-15f)) + (0.45191603584026113f)*10.f*std::log10(tiltEnergy/float(bands));
        } else {
            float tiltEnergy=0.f,combinedEnergy=0.f,tiltReferenceEnergy=0.f;
            const float priority=p.priority_on_off?std::clamp(p.priority,-18.f,18.f):0.f;
            const float amplitude=std::pow(10.f,priority/40.f);
            const float center=std::clamp(p.priority_freq,20.f,20000.f)*0.7071067811865475f;
            for(std::size_t b=0;b<bands;++b) {
                const float ratio=frequency[b]/center,ratio2=ratio*ratio;
                // Measured resonant shelf magnitude, with Q=1.
                const float numerator=(amplitude-ratio2)*(amplitude-ratio2)+amplitude*ratio2;
                const float denominator=(1.f-amplitude*ratio2)*(1.f-amplitude*ratio2)+amplitude*ratio2;
                float shape=priority*.5f+10.f*std::log10(numerator/denominator);
                if(p.priority_type==PriorityType::HighShelf) shape=priority-shape;
                const float tiltOctaves=std::log2(frequency[b]/1000.f);
                tiltEnergy+=std::pow(10.f,std::clamp(p.tilt,-12.f,12.f)*std::clamp((tiltOctaves-(0.0f))*(0.2274437799520002f),-1.f,1.f)/10.f);
                const float tiltCurve=std::clamp(p.tilt,-12.f,12.f)*std::clamp((tiltOctaves-(0.0f))*(0.2274437799520002f),-1.f,1.f);
                curve[b]=shape+tiltCurve;
                // Normalize over the sixteen processing bands.
                {combinedEnergy+=std::pow(10.f,curve[b]/20.f);
                    tiltReferenceEnergy+=std::pow(10.f,tiltCurve/20.f);}
            }
            normalize=20.f*std::log10(combinedEnergy/std::max(tiltReferenceEnergy,1e-15f)) + (0.45191603584026113f)*10.f*std::log10(tiltEnergy/float(bands));
        }

        for(std::size_t b=0;b<bands;++b)curveAmplitude[b]=amplitudeFromDb(curve[b]-normalize);
        for(int j=0;j<convolutionSize;++j) {const auto at=(cursor+1-std::size_t(convolutionSize)+std::size_t(j))&mask;spectrum[j]={raw[0][at],raw[1][at]};}
        transform(spectrum,false,convolutionSize,twiddles,reverse);
        std::copy(spectrum.begin(),spectrum.end(),history.begin()+std::size_t(historyCursor)*std::size_t(convolutionSize));
        for(int group=0;group<groups;++group) {
            std::fill(scratchFour.begin(),scratchFour.end(),ComplexFour{});
            for(int part=0;part<partitions;++part) {
                const int slot=historyCursor>=part?historyCursor-part:historyCursor-part+partitions;
                const auto inputBase=std::size_t(slot)*std::size_t(convolutionSize);
                const auto kernelBase=(std::size_t(group)*std::size_t(partitions)+std::size_t(part))*std::size_t(convolutionSize);
                for(int k=0;k<convolutionSize;++k) {
                    const auto a=history[inputBase+std::size_t(k)];const auto& h=basisFour[kernelBase+std::size_t(k)];auto& sum=scratchFour[k];
                    for(int lane=0;lane<4;++lane) {
                        sum.re[lane]+=a.re*h.re[lane]-a.im*h.im[lane];sum.im[lane]+=a.re*h.im[lane]+a.im*h.re[lane];
                    }
                }
            }
            transformFour(scratchFour,convolutionSize,twiddles,reverse);
            for(int j=0;j<hop;++j)bandFour[std::size_t(group)*std::size_t(hop)+std::size_t(j)]=scratchFour[convolutionSize-hop+j];
        }
        if(++historyCursor==partitions)historyCursor=0;
    }
    float amplitudeFromDb(float db) const noexcept {
        if(db==0.f)return 1.f;
        const double position=(std::clamp(double(db),-120.,60.)+120.)*200.;
        const auto index=std::size_t(position);if(index+1>=amplitudeTable.size())return amplitudeTable.back();
        return float(double(amplitudeTable[index])+(position-double(index))*(double(amplitudeTable[index+1])-double(amplitudeTable[index])));
    }
    void setDesiredSpeed(float value) noexcept {
        const float speed=std::clamp(value,1.f,400.f);if(speed==desiredSpeed)return;desiredSpeed=speed;
        for(std::size_t b=0;b<bands;++b) {
            const float factor=timeFactor[b];
            desiredAttack[b]=float(1.-std::exp(-1./(double(sr)*speed*.001*factor)));
            desiredRelease[b]=float(1.-std::exp(-1./(double(sr)*std::max(10.f,2.f*speed)*.001*factor)));
        }
    }
    void initializeControls(const Parameters& p) noexcept {
        thresholdDrive=driveTarget=amplitudeFromDb(-std::clamp(p.threshold,-48.f,0.f));thresholdAmplitude=amplitudeTarget=amplitudeFromDb(std::clamp(p.threshold,-48.f,0.f));kneeValue=kneeTarget=p.knee==Knee::Soft?1.:0.;
        pendingSpeed=std::clamp(p.speed,1.f,400.f);setDesiredSpeed(pendingSpeed);attackCoeff=desiredAttack;releaseCoeff=desiredRelease;controlsInitialized=true;
    }
    void advanceControls(float drive,float knee,float amplitude) noexcept {
        if((controlClock&controlMask)==controlMask) {
            driveTarget=drive;kneeTarget=knee;amplitudeTarget=amplitude;
            // Expensive coefficients update only for the native-latched Speed.
            setDesiredSpeed(pendingSpeed);attackCoeff=desiredAttack;releaseCoeff=desiredRelease;
        }
        thresholdDrive+=(driveTarget-thresholdDrive)*thresholdSmoothing;
        thresholdAmplitude+=(amplitudeTarget-thresholdAmplitude)*thresholdSmoothing;
        kneeValue+=(kneeTarget-kneeValue)*kneeSmoothing;
        if(std::abs(driveTarget-thresholdDrive)<1e-12)thresholdDrive=driveTarget;
        if(std::abs(amplitudeTarget-thresholdAmplitude)<1e-12)thresholdAmplitude=amplitudeTarget;
        if(std::abs(kneeTarget-kneeValue)<1e-12)kneeValue=kneeTarget;
        ++controlClock;
    }
    bool controlsInitialized=false;
    std::uint32_t controlClock=0,controlMask=127;
    int bandPosition=0;
    double thresholdAmplitude=1.,amplitudeTarget=1.;
    double thresholdDrive=1.,driveTarget=1.,kneeValue=1.,kneeTarget=1.,thresholdSmoothing=0.,kneeSmoothing=0.;
    float desiredSpeed=-1.f,pendingSpeed=10.f;
    std::array<float,bands> curveAmplitude{},timeFactor{};
    std::array<float,4*((bands+3)/4)> attackCoeff{},releaseCoeff{},desiredAttack{},desiredRelease{};
    std::vector<float> amplitudeTable;
    std::vector<ComplexFour> bandFour;
    float sr=48000.f,inputPower=0.f,outputPower=0.f;
    int fftSize=2048,windowSize=1280,hop=256,capacity=4096,convolutionSize=512,untilFrame=256,partitions=9,historyCursor=0,groups=4;
    std::size_t cursor=0,mask=4095;
    PeakLimiter limiter;WetMix wetMix;
    std::array<std::vector<float>,2> raw;
    std::vector<Complex> spectrum,scratch,history,twiddles;
    std::vector<ComplexFour> scratchFour,basisFour;
    std::vector<int> reverse;
    std::array<float,bands> frequency{},reduction{};
    alignas(16) std::array<float,4*((bands+3)/4)> energy{};
};
}
