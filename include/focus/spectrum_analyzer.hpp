#pragma once
#include <algorithm>
#include <array>
#include <atomic>
#include <cmath>
#include <complex>
#include <cstddef>
#include <cstdint>

namespace focus {
// SPSC display tap. The audio thread only copies into a bounded queue; all
// windowing, transforms, logarithms and display decay run on the UI worker.
class SpectrumAnalyzer {
public:
    static constexpr int points=92;
    static constexpr float floorDb=-72.f;
    static constexpr std::size_t queueSize=32768;
    static constexpr int maxFFT=16384;
    SpectrumAnalyzer() { inputDb.fill(floorDb);outputDb.fill(floorDb); }
    void setSampleRate(float value) noexcept { sampleRate.store(value,std::memory_order_release); }
    // Audio thread only. In-place processing is safe: input is captured first,
    // and a frame becomes visible to the consumer only after output is copied.
    bool beginInput(const float* left,const float* right,std::size_t frames) noexcept {
        const auto write=writeIndex.load(std::memory_order_relaxed);
        const auto read=readIndex.load(std::memory_order_acquire);
        if(frames>queueSize || frames>queueSize-(write-read)) {
            dropped.fetch_add(1,std::memory_order_relaxed);return false;
        }
        pendingStart=write;pendingFrames=frames;
        for(std::size_t i=0;i<frames;++i) {
            auto& frame=queue[(write+i)&(queueSize-1)];
            frame.inL=left[i];frame.inR=right[i];
        }
        return true;
    }
    void finishOutput(const float* left,const float* right) noexcept {
        for(std::size_t i=0;i<pendingFrames;++i) {
            auto& frame=queue[(pendingStart+i)&(queueSize-1)];
            frame.outL=left[i];frame.outR=right[i];
        }
        captured.fetch_add(pendingFrames,std::memory_order_relaxed);
        writeIndex.store(pendingStart+pendingFrames,std::memory_order_release);
    }
    // Consumer/worker only; never touches the producer's write index.
    void restart(bool clearLevels) noexcept {
        readIndex.store(writeIndex.load(std::memory_order_acquire),std::memory_order_release);
        historyCount=historyPosition=0;
        if(clearLevels) {inputDb.fill(floorDb);outputDb.fill(floorDb);}
    }
    bool update(float idleSeconds=0.033f) noexcept {
        const float requested=std::clamp(sampleRate.load(std::memory_order_acquire),8000.f,192000.f);
        if(requested!=analysisRate) configure(requested);
        const auto lost=dropped.load(std::memory_order_relaxed);
        if(lost!=lastDropped) {historyCount=historyPosition=0;lastDropped=lost;}
        const auto read=readIndex.load(std::memory_order_relaxed);
        const auto write=writeIndex.load(std::memory_order_acquire);
        for(auto cursor=read;cursor<write;++cursor) {
            history[historyPosition]=queue[cursor&(queueSize-1)];
            historyPosition=(historyPosition+1)&(fftSize-1);
            historyCount=std::min(historyCount+1,fftSize);
        }
        readIndex.store(write,std::memory_order_release);
        const auto consumed=write-read;
        if(!consumed || historyCount<fftSize) {
            if(!consumed) decay(idleSeconds);
            return false;
        }
        // Pack L+iR: the mirrored FFT bins recover stereo power without
        // cancelling opposite-polarity channels or requiring four transforms.
        for(int i=0;i<fftSize;++i) {
            const auto& frame=history[(historyPosition+i)&(fftSize-1)];
            inputFFT[reverse[i]]=std::complex<float>(frame.inL,frame.inR)*window[i];
            outputFFT[reverse[i]]=std::complex<float>(frame.outL,frame.outR)*window[i];
        }
        transform(inputFFT);transform(outputFFT);
        const float fall=24.f*float(consumed)/analysisRate;
        for(int i=0;i<points;++i) {
            double inPower=0,outPower=0;
            for(int bin=firstBin[i];bin<=lastBin[i];++bin) {
                const auto mirror=(fftSize-bin)&(fftSize-1);
                inPower+=std::norm(inputFFT[bin])+std::norm(inputFFT[mirror]);
                outPower+=std::norm(outputFFT[bin])+std::norm(outputFFT[mirror]);
            }
            const float in=toDb(inPower*normalization),out=toDb(outPower*normalization);
            inputDb[i]=std::max(in,inputDb[i]-fall);
            outputDb[i]=std::max(out,outputDb[i]-fall);
        }
        return true;
    }
    const std::array<float,points>& inputLevels() const noexcept {return inputDb;}
    const std::array<float,points>& outputLevels() const noexcept {return outputDb;}
    std::uint64_t capturedFrames() const noexcept {return captured.load(std::memory_order_relaxed);}
    std::uint64_t fftCount() const noexcept {return transforms.load(std::memory_order_relaxed);}
    std::uint64_t droppedBlocks() const noexcept {return dropped.load(std::memory_order_relaxed);}
private:
    struct Frame {float inL=0,inR=0,outL=0,outR=0;};
    static float toDb(double power) noexcept {
        return std::clamp(float(10.*std::log10(std::max(power,1e-20))),floorDb,0.f);
    }
    void decay(float seconds) noexcept {
        const float fall=24.f*std::max(seconds,0.f);
        for(int i=0;i<points;++i) {
            inputDb[i]=std::max(floorDb,inputDb[i]-fall);
            outputDb[i]=std::max(floorDb,outputDb[i]-fall);
        }
    }
    void configure(float rate) noexcept {
        analysisRate=rate;fftSize=4096;
        if(rate>48000)fftSize=8192;
        if(rate>96000)fftSize=maxFFT;
        // Shorter windows on low-rate hosts keep the display responsive.
        if(rate<=24000)fftSize=2048;
        if(rate<=12000)fftSize=1024;
        double squareSum=0;
        for(int i=0;i<fftSize;++i) {
            window[i]=.5f-.5f*std::cos(6.283185307179586f*i/fftSize);
            squareSum+=double(window[i])*window[i];
        }
        // Positive-frequency energy / (2*N*sum(window^2)) gives stereo mean
        // RMS power from the two packed complex FFT magnitudes.
        normalization=1./(2.*fftSize*squareSum);
        for(int i=0,j=0;i<fftSize;++i) {
            reverse[i]=j;int bit=fftSize>>1;
            while(bit && (j&bit)) {j^=bit;bit>>=1;}if(bit)j^=bit;
        }
        for(int i=0;i<fftSize/2;++i) {
            const float angle=-6.283185307179586f*i/fftSize;
            twiddles[i]={std::cos(angle),std::sin(angle)};
        }
        for(int i=0;i<points;++i) {
            const float low=20.f*std::pow(1000.f,float(i)/points);
            const float high=20.f*std::pow(1000.f,float(i+1)/points);
            const int nearest=std::clamp(int(std::lround(std::sqrt(low*high)*fftSize/rate)),1,fftSize/2-1);
            if(low>=rate*.5f) {firstBin[i]=1;lastBin[i]=0;continue;}
            firstBin[i]=std::clamp(int(std::ceil(low*fftSize/rate)),1,fftSize/2-1);
            lastBin[i]=std::clamp(int(std::ceil(high*fftSize/rate))-1,1,fftSize/2-1);
            if(lastBin[i]<firstBin[i])firstBin[i]=lastBin[i]=nearest;
        }
        historyCount=historyPosition=0;
    }
    void transform(std::array<std::complex<float>,maxFFT>& values) noexcept {
        for(int length=2;length<=fftSize;length*=2) {
            const int half=length/2,stride=fftSize/length;
            for(int offset=0;offset<fftSize;offset+=length)
                for(int i=0;i<half;++i) {
                    const auto a=values[offset+i];
                    const auto b=values[offset+i+half]*twiddles[i*stride];
                    values[offset+i]=a+b;values[offset+i+half]=a-b;
                }
        }
        transforms.fetch_add(1,std::memory_order_relaxed);
    }
    std::array<Frame,queueSize> queue{};
    std::array<Frame,maxFFT> history{};
    std::array<std::complex<float>,maxFFT> inputFFT{},outputFFT{};
    std::array<std::complex<float>,maxFFT/2> twiddles{};
    std::array<float,maxFFT> window{};
    std::array<int,maxFFT> reverse{};
    std::array<int,points> firstBin{},lastBin{};
    std::array<float,points> inputDb{},outputDb{};
    std::atomic<std::uint64_t> writeIndex{0},readIndex{0},captured{0},transforms{0},dropped{0};
    std::atomic<float> sampleRate{48000.f};
    std::uint64_t pendingStart=0,lastDropped=0;
    std::size_t pendingFrames=0;
    int fftSize=4096,historyCount=0,historyPosition=0;
    float analysisRate=0;
    double normalization=1;
};
}
