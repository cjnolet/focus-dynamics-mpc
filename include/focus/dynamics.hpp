#pragma once
#include <array>
#include <algorithm>
#include <cmath>
#include <vector>
#include "peak_limiter.hpp"
#include "wet_mix.hpp"
#include <cstddef>
#include <cstdint>
#include <cstring>

namespace focus {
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

// Offline calibration constants, not additional user controls.
struct Calibration {
    float ratio = 0.9900247598f;
    float threshold_offset = 2.9057196802f;
    float release_multiplier = 1.f;
    float knee_width = 8.277108132234114f;
};

class Dynamics {
public:
    // Log-frequency spacing fitted to independent steady-tone captures.
    static constexpr std::size_t bands=18;
    static int fftSizeForRate(float rate) noexcept {
        return rate<=12000?512:(rate<=24000?1024:(rate<=48000?2048:(rate<=96000?4096:8192)));
    }
    static int latencyForSampleRate(float rate) noexcept {
        const int n=fftSizeForRate(rate);return 5*n/8-1+std::max(64,n/32);
    }
    int latencySamples() const noexcept {return windowSize-1+limiter.latencySamples();}
    void setCalibration(Calibration c) noexcept {calibration=c;}
    void prepare(float sampleRate) {
        sr=std::clamp(sampleRate,8000.f,192000.f);fftSize=fftSizeForRate(sr);
        windowSize=5*fftSize/8;hop=fftSize/8;bins=fftSize/2+1;
        capacity=2*fftSize;mask=std::size_t(capacity-1);cursor=0;untilFrame=hop;
        for(int c=0;c<2;++c) {raw[c].assign(capacity,0.f);overlap[c].assign(capacity,0.f);spectrum[c].assign(fftSize,{});}
        analysisSize=fftSize;synthesisSize=fftSize/4;synthesisStart=3*fftSize/8;
        window.resize(analysisSize);synthesisWindow.resize(synthesisSize);twiddles.resize(fftSize/2);reverse.resize(fftSize);
        for(int i=0;i<analysisSize;++i) window[i]=std::pow(.5f-.5f*std::cos(6.283185307179586f*float(i)/float(analysisSize)),0.75f);
        for(int i=0;i<synthesisSize;++i) {
            float sum=0.f;for(int j=i%hop;j<synthesisSize;j+=hop) sum+=window[synthesisStart+j]*(.5f-.5f*std::cos(6.283185307179586f*float(j)/float(synthesisSize)));
            synthesisWindow[i]=(.5f-.5f*std::cos(6.283185307179586f*float(i)/float(synthesisSize)))/sum;
        }
        for(int i=0;i<fftSize/2;++i) {float angle=-6.283185307179586f*float(i)/float(fftSize);twiddles[i]={std::cos(angle),std::sin(angle)};}
        for(int i=0,j=0;i<fftSize;++i) {
            reverse[i]=j;int bit=fftSize>>1;while(bit && (j&bit)) {j^=bit;bit>>=1;}if(bit) j^=bit;
        }
        analysisWeights.assign(bands*std::size_t(bins),0.f);weights.assign(bands*std::size_t(bins),0.f);weightSum.assign(bins,0.f);power.assign(bins,0.f);field.assign(bins,0.f);
        for(std::size_t b=0;b<bands;++b) {
            frequency[b]=22.1624900981f*std::pow(2.f,float(b)*0.5755051632f);
            for(int k=0;k<bins;++k) {
                float f=float(std::max(k,1))*sr/float(fftSize);
                float octaves=std::log2(f/frequency[b]);
                float h=std::exp(-std::pow(std::abs(octaves/0.2879262335f),1.9900636149f));
                float analysis=std::exp(-std::pow(std::abs(octaves/0.3002685095f),1.9900636149f));
                if((b==0 && float(k)*sr/fftSize<frequency[0]) || (b==bands-1 && float(k)*sr/fftSize>frequency[b])) h=analysis=1.f;
                weights[b*bins+std::size_t(k)]=h;analysisWeights[b*bins+std::size_t(k)]=analysis;weightSum[k]+=h;
            }
        }
        for(int k=0;k<bins;++k) {
            float sum=0.f;for(std::size_t b=0;b<bands;++b) sum+=analysisWeights[b*bins+std::size_t(k)];
            for(std::size_t b=0;b<bands;++b) {float& value=analysisWeights[b*bins+std::size_t(k)];value=value/sum;value*=value;}
        }
        for(std::size_t b=0;b<bands;++b) {
            firstBin[b]=0;lastBin[b]=bins;
            while(firstBin[b]<bins && std::max(weights[b*bins+std::size_t(firstBin[b])],analysisWeights[b*bins+std::size_t(firstBin[b])])<1e-16f) ++firstBin[b];
            while(lastBin[b]>firstBin[b] && std::max(weights[b*bins+std::size_t(lastBin[b]-1)],analysisWeights[b*bins+std::size_t(lastBin[b]-1)])<1e-16f) --lastBin[b];
        }
        for(auto& sum:weightSum) sum=1.f/std::max(sum,1e-20f);
        float squareSum=0.f;for(float v:window) squareSum+=v*v;powerScale=2.f/(float(fftSize)*squareSum);
        reset();
        // Below 44.1 kHz the FFT is shorter, but the peak guard remains 64 samples.
    }
    void reset() noexcept {
        for(int c=0;c<2;++c) {std::fill(raw[c].begin(),raw[c].end(),0.f);std::fill(overlap[c].begin(),overlap[c].end(),0.f);}
        energy={};reduction={};inputPower=outputPower=0.f;cursor=0;untilFrame=hop;
        limiter.prepare(std::max(1,fftSize/2048));
        wetMix.prepare(sr,static_cast<std::uint32_t>(2*limiter.latencySamples()));
    }
    void quickMatch(Parameters& p) const noexcept {
        if(inputPower>1e-12f && outputPower>1e-12f) p.output=std::clamp(p.output+10.f*std::log10(inputPower/outputPower),-30.f,24.f);
    }
    void process(float* left,float* right,std::size_t count,Parameters p) noexcept {
        const float mix=std::clamp(p.mix,0.f,100.f)/100.f;
        const float threshold=std::clamp(p.threshold,-48.f,0.f);
        const float makeup=p.auto_gain?std::max(0.f,p.knee==Knee::Hard?
            (-threshold-14.4f)/3.05f:(-threshold-2.4f)/4.14f):0.f;
        const float out=std::pow(10.f,(std::clamp(p.output,-30.f,24.f)+makeup)/20.f);
        const float meter=1.f-std::exp(-1.f/(sr*.3f));
        for(std::size_t i=0;i<count;++i) {
            const float input[2]={left[i],right[i]};raw[0][cursor]=input[0];raw[1][cursor]=input[1];
            if(--untilFrame==0) {renderFrame(p);untilFrame=hop;}
            const auto dryIndex=(cursor-std::size_t(windowSize-1))&mask;
            float result[2];
            for(int c=0;c<2;++c) {
                const float dry=raw[c][dryIndex];
                const float wet=threshold==0.f?dry:overlap[c][cursor];
                result[c]=wetMix.apply(dry,wet);overlap[c][cursor]=0.f;
            }
            limiter.process(result[0],result[1]);
            if(p.bypass) {const auto index=(cursor-std::size_t(latencySamples()))&mask;result[0]=raw[0][index];result[1]=raw[1][index];}
            left[i]=result[0];right[i]=result[1];
            inputPower+=meter*(.5f*(input[0]*input[0]+input[1]*input[1])-inputPower);
            outputPower+=meter*(.5f*(result[0]*result[0]+result[1]*result[1])-outputPower);
            wetMix.advance(out,mix);
            cursor=(cursor+1)&mask;
        }
    }
    const std::array<float,bands>& gainReductionDb() const noexcept {return reduction;}
private:
    struct Complex {float re=0.f,im=0.f;};
    void transform(std::vector<Complex>& values,bool inverse) noexcept {
        for(int i=0;i<fftSize;++i) if(reverse[i]>i) std::swap(values[i],values[reverse[i]]);
        for(int width=2;width<=fftSize;width*=2) {
            const int half=width/2,step=fftSize/width;
            for(int start=0;start<fftSize;start+=width) for(int j=0;j<half;++j) {
                const auto w=twiddles[j*step];const float wi=inverse?-w.im:w.im;
                const auto b=values[start+j+half];const auto a=values[start+j];
                const float real=b.re*w.re-b.im*wi,imag=b.re*wi+b.im*w.re;
                values[start+j]={a.re+real,a.im+imag};values[start+j+half]={a.re-real,a.im-imag};
            }
        }
        if(inverse) {const float scale=1.f/float(fftSize);for(auto& v:values) {v.re*=scale;v.im*=scale;}}
    }
    void renderFrame(const Parameters& p) noexcept {
        // A complex transform carries the two real channels. Shared real gains
        // preserve their separation and halve the forward/inverse FFT work.
        for(int j=0;j<analysisSize;++j) {
            const auto index=(cursor+1-std::size_t(analysisSize)+std::size_t(j))&mask;
            spectrum[0][j]={raw[0][index]*window[j],raw[1][index]*window[j]};
        }
        std::fill(spectrum[0].begin()+analysisSize,spectrum[0].end(),Complex{});transform(spectrum[0],false);
        for(int k=0;k<bins;++k) {
            const auto a=spectrum[0][k],b=spectrum[0][k==0?0:fftSize-k];
            // Recover coherent L+R from the packed two-channel spectrum.
            // Opposite-polarity stereo does not trigger IDX spectral reduction.
            const float mr=a.re+b.re+a.im+b.im,mi=a.im-b.im+b.re-a.re;
            power[k]=.125f*(mr*mr+mi*mi)*powerScale;field[k]=0.f;
        }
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
                // Reference normalization spans the upper 16 analysis bands.
                if(b>=2) {combinedEnergy+=std::pow(10.f,curve[b]/20.f);
                    tiltReferenceEnergy+=std::pow(10.f,tiltCurve/20.f);}
            }
            normalize=20.f*std::log10(combinedEnergy/std::max(tiltReferenceEnergy,1e-15f)) + (0.45191603584026113f)*10.f*std::log10(tiltEnergy/float(bands));
        }
        const float speed=std::clamp(p.speed,1.f,400.f);
        const float fastBias=1.3453701917f*std::max(0.f,2.2360679775f-std::sqrt(speed));
        for(std::size_t b=0;b<bands;++b) {
            // Slow low-band settling is measured independently in IDX Speed sweeps.
            const float seconds=speed*(p.knee==Knee::Hard?.0034f:(.0013f+.14f/frequency[b]));
            const float attack=1.f-std::exp(-float(hop)/(sr*seconds));
            const float release=1.f-std::exp(-float(hop)/(sr*seconds*std::max(.01f,calibration.release_multiplier)));
            const auto offset=b*std::size_t(bins);float instantaneous=0.f;
            for(int k=firstBin[b];k<lastBin[b];++k) instantaneous+=analysisWeights[offset+std::size_t(k)]*power[k];
            instantaneous=std::sqrt(std::max(instantaneous,0.f));
            energy[b]+=(instantaneous-energy[b])*(instantaneous>energy[b]?attack:release);
            float excess=20.f*std::log10(std::max(energy[b],3.1622776602e-8f))-std::clamp(p.threshold,-48.f,0.f)-curve[b]+normalize-calibration.threshold_offset+fastBias;
            float amount=std::max(excess,0.f);const float knee=std::max(calibration.knee_width,1.f);
            if(p.knee==Knee::Soft) {
                const float x=(excess+1.6065943625529377f)/knee;
                amount=0.9298802711318368f*knee*(x>20.f?x:std::log1p(std::exp(x)));
            }
            reduction[b]=p.threshold==0.f?0.f:std::clamp(amount*calibration.ratio,0.f,72.f);
            const float gain=std::pow(10.f,-reduction[b]/20.f);
            for(int k=firstBin[b];k<lastBin[b];++k) field[k]+=weights[offset+std::size_t(k)]*gain;
        }
        for(int k=0;k<bins;++k) {
            const float gain=field[k]*weightSum[k];
            spectrum[0][k].re*=gain;spectrum[0][k].im*=gain;
            if(k>0 && k<fftSize/2) {spectrum[0][fftSize-k].re*=gain;spectrum[0][fftSize-k].im*=gain;}
        }
        transform(spectrum[0],true);
        for(int j=0;j<synthesisSize;++j) {
            const auto index=(cursor+std::size_t(j))&mask;const float scale=synthesisWindow[j];
            overlap[0][index]+=spectrum[0][j+synthesisStart].re*scale;overlap[1][index]+=spectrum[0][j+synthesisStart].im*scale;
        }
    }
    float sr=48000.f,powerScale=1.f,inputPower=0.f,outputPower=0.f;
    int analysisSize=2048,synthesisSize=512,synthesisStart=768;
    int fftSize=2048,windowSize=1280,hop=256,bins=1025,capacity=4096,untilFrame=256;
    std::size_t cursor=0,mask=4095;
    Calibration calibration{};PeakLimiter limiter;WetMix wetMix;
    std::array<std::vector<float>,2> raw,overlap;
    std::array<std::vector<Complex>,2> spectrum;
    std::vector<float> window,synthesisWindow,weights,analysisWeights,weightSum,power,field;
    std::vector<Complex> twiddles;
    std::vector<int> reverse;
    std::array<float,bands> frequency{},energy{},reduction{};
    std::array<int,bands> firstBin{},lastBin{};
};
}
