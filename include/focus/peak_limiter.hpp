#pragma once
#include <array>
#include <algorithm>
#include <cmath>
#include <cstddef>
#include <cstdint>

namespace focus {
// Stereo-linked peak guard followed by two convex gain-smoothing windows.
// The delay provides the required future context without allocating in process.
class PeakLimiter {
public:
    static constexpr float ceiling = .98855555f;
    void prepare(int scale) noexcept {
        half=32*scale; peakLength=2*half+1; boxLength=half+1; delay=2*half;
        head=tail=0; clock=0; firstIndex=secondIndex=cursor=0;
        first.fill(1.f);second.fill(1.f);sumFirst=sumSecond=double(boxLength);reciprocal=1./double(boxLength);
        audio={};
    }
    int latencySamples() const noexcept { return delay; }
    void process(float& left,float& right) noexcept {
        audio[0][cursor]=left;audio[1][cursor]=right;
        const float peak=std::max(std::abs(left),std::abs(right));
        while(head!=tail && clock>=std::uint64_t(peakLength) && times[head]<=clock-std::uint64_t(peakLength)) head=(head+1)&1023;
        while(head!=tail && peaks[(tail-1)&1023]<=peak) tail=(tail-1)&1023;
        peaks[tail]=peak;times[tail]=clock;tail=(tail+1)&1023;
        const float gain=peaks[head]>ceiling?ceiling/peaks[head]:1.f;
        sumFirst+=double(gain)-first[firstIndex];first[firstIndex]=gain;
        if(++firstIndex==boxLength) firstIndex=0;
        const float average=static_cast<float>(sumFirst*reciprocal);
        sumSecond+=double(average)-second[secondIndex];second[secondIndex]=average;
        if(++secondIndex==boxLength) secondIndex=0;
        const float smoothed=static_cast<float>(sumSecond*reciprocal);
        const auto read=(cursor-std::size_t(delay))&511;
        left=audio[0][read]*smoothed;right=audio[1][read]*smoothed;
        cursor=(cursor+1)&511;++clock;
    }
private:
    int half=32,peakLength=65,boxLength=33,delay=64,firstIndex=0,secondIndex=0;
    std::size_t head=0,tail=0,cursor=0;
    std::uint64_t clock=0;
    double sumFirst=33,sumSecond=33,reciprocal=1./33.;
    std::array<float,1024> peaks{};
    std::array<std::uint64_t,1024> times{};
    std::array<float,129> first{},second{};
    std::array<std::array<float,512>,2> audio{};
};
}
