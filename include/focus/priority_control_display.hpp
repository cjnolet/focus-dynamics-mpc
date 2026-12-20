#pragma once
#include "priority_curve.hpp"

namespace focus::ui {
// Display only: normalized target threshold offsets, not output EQ or live GR.
// Existing monitor parameters retain -18..18; decode them with this dB range.
inline constexpr double priorityDspDisplayRangeDb=48.;

inline double priorityDspCanonicalDb(float value,float low,float high) noexcept {
    const double x=double(std::clamp(std::isfinite(value)?value:0.f,low,high));
    const double whole=std::floor(x);
    return whole+.1*std::floor((x-whole)*10.+.5);
}

inline std::array<double,16> priorityDspThresholdBands(float frequencyHz,float priorityDb,
                                                      float tiltDb,int type,bool enabled) noexcept {
    auto stages=priority::defaults();
    const double tilt=priorityDspCanonicalDb(tiltDb,-12.f,12.f);
    stages[0].db=-tilt;stages[5].db=tilt;
    stages[1].db=priorityDspCanonicalDb(priorityDb,-18.f,18.f);
    stages[1].hz=double(std::clamp(std::isfinite(frequencyHz)?frequencyHz:1000.f,20.f,20000.f));
    stages[1].type=std::clamp(type,0,2);stages[1].enabled=enabled;
    // Use the actual kernel and all 16 selections, including its last sample
    // above 20 kHz. Its 55 Hz floor and operation-order rounding stay intact.
    const auto current=priority::reciprocals(priority::combine(stages),1.);
    const auto flat=priority::reciprocals(priority::combine(priority::defaults()),1.);
    std::array<double,16> out{};
    for(std::size_t b=0;b<out.size();++b)
        out[b]=20.*std::log10(double(flat[b])/double(current[b]));
    return out;
}

inline std::array<double,16> priorityDspBandCentersHz() noexcept {
    std::array<double,16> out{};double edge=60.;
    for(auto& hz:out){hz=double(float(edge*priority::centerFactor));edge*=priority::ratio;}
    return out;
}

inline double priorityDspThresholdAtHz(const std::array<double,16>& bands,double hz) noexcept {
    const auto centers=priorityDspBandCentersHz();
    if(!std::isfinite(hz))hz=1000.;
    if(hz<=centers.front())return bands.front();
    for(std::size_t b=1;b<centers.size();++b)if(hz<=centers[b]) {
        if(hz==centers[b])return bands[b];
        const double t=std::log(hz/centers[b-1])/std::log(centers[b]/centers[b-1]);
        return bands[b-1]+t*(bands[b]-bands[b-1]);
    }
    return bands.back();
}

inline float priorityDspDisplayEncode(double db) noexcept {
    if(!std::isfinite(db))db=0.;
    return float(std::clamp(db/priorityDspDisplayRangeDb,-1.,1.)*18.);
}

template<std::size_t Points>
inline std::array<float,Points> priorityDspThresholdCurve(float frequencyHz,float priorityDb,
                                                        float tiltDb,int type,bool enabled) noexcept {
    static_assert(Points>0,"a display needs columns");
    const auto bands=priorityDspThresholdBands(frequencyHz,priorityDb,tiltDb,type,enabled);
    std::array<float,Points> out{};
    // Log-frequency interpolation is a guide between the actual detector band
    // centers. It is not a reconstruction of the dynamic audio transfer.
    for(std::size_t i=0;i<Points;++i) {
        const double hz=20.*std::pow(1000.,(double(i)+.5)/Points);
        out[i]=priorityDspDisplayEncode(priorityDspThresholdAtHz(bands,hz));
    }
    return out;
}
} // namespace focus::ui
