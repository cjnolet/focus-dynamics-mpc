#pragma once
#include <array>
#include <algorithm>
#include <cmath>
#include <vector>
#include "peak_limiter.hpp"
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
    float ratio = 0.7592923531f;
    float threshold_offset = 0.7753318588f;
    float release_multiplier = 1.f;
    float knee_width = 6.2828133771f;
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
        window.resize(windowSize);twiddles.resize(fftSize/2);reverse.resize(fftSize);
        for(int i=0;i<windowSize;++i) window[i]=.5f-.5f*std::cos(6.283185307179586f*float(i)/float(windowSize));
        for(int i=0;i<fftSize/2;++i) {float angle=-6.283185307179586f*float(i)/float(fftSize);twiddles[i]={std::cos(angle),std::sin(angle)};}
        for(int i=0,j=0;i<fftSize;++i) {
            reverse[i]=j;int bit=fftSize>>1;while(bit && (j&bit)) {j^=bit;bit>>=1;}if(bit) j^=bit;
        }
        weights.assign(bands*std::size_t(bins),0.f);weightSum.assign(bins,0.f);power.assign(bins,0.f);field.assign(bins,0.f);
        for(std::size_t b=0;b<bands;++b) {
            frequency[b]=22.1615708154f*std::pow(2.f,float(b)*0.5754476947f);
            for(int k=0;k<bins;++k) {
                float f=float(std::max(k,1))*sr/float(fftSize);
                float octaves=std::log2(f/frequency[b]);float h=std::exp(-.5f*(octaves/0.2410583364f)*(octaves/0.2410583364f));
                if((b==0 && float(k)*sr/fftSize<frequency[0]) || (b==bands-1 && float(k)*sr/fftSize>frequency[b])) h=1.f;
                const float w=h*h;weights[b*bins+std::size_t(k)]=w;weightSum[k]+=w;
            }
        }
        for(std::size_t b=0;b<bands;++b) {
            firstBin[b]=0;lastBin[b]=bins;
            while(firstBin[b]<bins && weights[b*bins+std::size_t(firstBin[b])]<1e-16f) ++firstBin[b];
            while(lastBin[b]>firstBin[b] && weights[b*bins+std::size_t(lastBin[b]-1)]<1e-16f) --lastBin[b];
        }
        for(auto& sum:weightSum) sum=1.f/std::max(sum,1e-20f);
        const float sumWindow=float(windowSize)*.5f;
        powerScale=(2.f*float(windowSize)/(1.5f*float(fftSize)))/(sumWindow*sumWindow);
        synthesisScale=1.f/(float(windowSize)/float(hop)*.375f);
        reset();
        // Below 44.1 kHz the FFT is shorter, but the peak guard remains 64 samples.
    }
    void reset() noexcept {
        for(int c=0;c<2;++c) {std::fill(raw[c].begin(),raw[c].end(),0.f);std::fill(overlap[c].begin(),overlap[c].end(),0.f);}
        energy={};reduction={};inputPower=outputPower=0.f;cursor=0;untilFrame=hop;
        limiter.prepare(std::max(1,fftSize/2048));
    }
    void quickMatch(Parameters& p) const noexcept {
        if(inputPower>1e-12f && outputPower>1e-12f) p.output=std::clamp(p.output+10.f*std::log10(inputPower/outputPower),-30.f,24.f);
    }
    void process(float* left,float* right,std::size_t count,Parameters p) noexcept {
        const float mix=std::clamp(p.mix,0.f,100.f)*.01f;
        const float threshold=std::clamp(p.threshold,-48.f,0.f);
        const float makeup=p.auto_gain?std::max(0.f,(-threshold-2.4f)/4.14f):0.f;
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
                result[c]=out*(dry+mix*(wet-dry));overlap[c][cursor]=0.f;
            }
            limiter.process(result[0],result[1]);
            if(p.bypass) {const auto index=(cursor-std::size_t(latencySamples()))&mask;result[0]=raw[0][index];result[1]=raw[1][index];}
            left[i]=result[0];right[i]=result[1];
            inputPower+=meter*(.5f*(input[0]*input[0]+input[1]*input[1])-inputPower);
            outputPower+=meter*(.5f*(result[0]*result[0]+result[1]*result[1])-outputPower);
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
        for(int j=0;j<windowSize;++j) {
            const auto index=(cursor+1-std::size_t(windowSize)+std::size_t(j))&mask;
            spectrum[0][j]={raw[0][index]*window[j],raw[1][index]*window[j]};
        }
        std::fill(spectrum[0].begin()+windowSize,spectrum[0].end(),Complex{});transform(spectrum[0],false);
        for(int k=0;k<bins;++k) {
            const auto a=spectrum[0][k],b=spectrum[0][k==0?0:fftSize-k];
            power[k]=.5f*(a.re*a.re+a.im*a.im+b.re*b.re+b.im*b.im)*powerScale;field[k]=0.f;
        }
        std::array<float,bands> curve{};
        float priorityEnergy=0.f;
        for(std::size_t b=0;b<bands;++b) {
            const float octaves=std::log2(frequency[b]/std::clamp(p.priority_freq,20.f,20000.f));
            float weight=std::exp(-.5f*octaves*octaves);
            if(p.priority_type==PriorityType::LowShelf) weight=1.f/(1.f+std::exp(2.f*octaves));
            if(p.priority_type==PriorityType::HighShelf) weight=1.f/(1.f+std::exp(-2.f*octaves));
            float shape=p.priority_on_off?std::clamp(p.priority,-18.f,18.f)*weight:0.f;
            priorityEnergy+=std::pow(10.f,shape/10.f);
            curve[b]=shape+std::clamp(p.tilt,-12.f,12.f)*std::clamp(octaves/5.f,-1.f,1.f);
        }
        const float normalize=10.f*std::log10(priorityEnergy/float(bands));
        const float seconds=std::clamp(p.speed,1.f,400.f)*.008f;
        const float attack=1.f-std::exp(-float(hop)/(sr*seconds));
        const float release=1.f-std::exp(-float(hop)/(sr*seconds*std::max(.01f,calibration.release_multiplier)));
        for(std::size_t b=0;b<bands;++b) {
            const auto offset=b*std::size_t(bins);float instantaneous=0.f;
            for(int k=firstBin[b];k<lastBin[b];++k) instantaneous+=weights[offset+std::size_t(k)]*power[k];
            energy[b]+=(instantaneous-energy[b])*(instantaneous>energy[b]?attack:release);
            float excess=10.f*std::log10(std::max(energy[b],1e-15f))-std::clamp(p.threshold,-48.f,0.f)-curve[b]+normalize-calibration.threshold_offset;
            float amount=std::max(excess,0.f);const float knee=std::max(calibration.knee_width,1.f);
            if(p.knee==Knee::Soft) {
                const float x=(excess+6.8018860403f)/knee;
                amount=0.8174645719f*knee*(x>20.f?x:std::log1p(std::exp(x)));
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
        for(int j=0;j<windowSize;++j) {
            const auto index=(cursor+std::size_t(j))&mask;const float scale=window[j]*synthesisScale;
            overlap[0][index]+=spectrum[0][j].re*scale;overlap[1][index]+=spectrum[0][j].im*scale;
        }
    }
    float sr=48000.f,powerScale=1.f,synthesisScale=1.f,inputPower=0.f,outputPower=0.f;
    int fftSize=2048,windowSize=1280,hop=256,bins=1025,capacity=4096,untilFrame=256;
    std::size_t cursor=0,mask=4095;
    Calibration calibration{};PeakLimiter limiter;
    std::array<std::vector<float>,2> raw,overlap;
    std::array<std::vector<Complex>,2> spectrum;
    std::vector<float> window,weights,weightSum,power,field;
    std::vector<Complex> twiddles;
    std::vector<int> reverse;
    std::array<float,bands> frequency{},energy{},reduction{};
    std::array<int,bands> firstBin{},lastBin{};
};
}
