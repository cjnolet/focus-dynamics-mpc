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


namespace focus::ui {
// Visible Priority/Tilt component of the DSP: raw34-point magnitude BEFORE
// detector normalization. This is not output EQ or measured gain reduction.
// Caller supplies the serialized cache's held dBs and native one-Hz frequency.
inline constexpr double priorityVisibleProfileRangeDb=18.;
inline constexpr bool priorityVisibleProfileInterpolatesMagnitude=false;
inline std::array<float,34> priorityVisibleProfileProduct(float frequencyHz,float priorityDb,
                                                         float tiltDb,int type,bool enabled) noexcept {
    auto stages=priority::defaults();
    const double tilt=priorityDspCanonicalDb(tiltDb,-12.f,12.f);
    stages[0].db=-tilt;stages[5].db=tilt;
    stages[1].db=priorityDspCanonicalDb(priorityDb,-18.f,18.f);
    stages[1].hz=double(std::clamp(std::isfinite(frequencyHz)?frequencyHz:1000.f,20.f,20000.f));
    stages[1].type=std::clamp(type,0,2);stages[1].enabled=enabled;
    // The actual shared kernel applies its 55 Hz corner floor and binary32
    // stage/product rounding. Its selected-floor/normalizer are not displayed.
    return priority::combine(stages).product;
}
inline double priorityVisibleProfileAtHz(const std::array<float,34>& product,double hz) noexcept {
    const auto grid=priority::grid();
    if(!std::isfinite(hz))hz=1000.;
    const auto db=[](double magnitude){return 20.*std::log10(std::max(magnitude,1.e-30));};
    // Product-only queries hold the first sample below the grid. The visible
    // curve uses the controls-aware analytical continuation in that region.
    if(hz<=grid.front())return db(product.front());
    for(std::size_t j=1;j<grid.size();++j)if(hz<=grid[j]) {
        if(hz==grid[j])return db(product[j]);
        const double t=std::log(hz/grid[j-1])/std::log(grid[j]/grid[j-1]);
        const double left=db(product[j-1]),right=db(product[j]);
        return left+t*(right-left);
    }
    return db(product.back());
}
// The product-only query above retains its accepted endpoint behavior. Where
// FOCUS's chart extends below that product's first sample, use the same owned
// stage equations instead. This continuation is not reference-pixel qualified.
inline std::array<priority::Stage,6> priorityVisibleProfileStages(float frequencyHz,float priorityDb,
                                                               float tiltDb,int type,bool enabled) noexcept {
    auto stages=priority::defaults();
    const double tilt=priorityDspCanonicalDb(tiltDb,-12.f,12.f);
    stages[0].db=-tilt;stages[5].db=tilt;
    stages[1].db=priorityDspCanonicalDb(priorityDb,-18.f,18.f);
    stages[1].hz=double(std::clamp(std::isfinite(frequencyHz)?frequencyHz:1000.f,20.f,20000.f));
    stages[1].type=std::clamp(type,0,2);stages[1].enabled=enabled;
    return stages;
}
inline float priorityVisibleProfileStageAtHz(const priority::Stage& s,double hz) noexcept {
    if(!s.enabled)return 1.f;
    const double gain=std::pow(10.,s.db*.05);
    const double a=std::sqrt(gain),v=std::sqrt(a);
    const double q=(s.q*priority::qFactor)*priority::qFactor;
    const double fc=std::max(s.hz,55.);
    const double nc=s.type==0?a/(q*.5):v/q;
    const double dc=s.type==0?1./(a*(q*.5)):1./(v*q);
    const double r=hz/fc;
    const double negativeSquare=0.-r*r;
    double nr,dr;
    if(s.type==0){nr=1.+negativeSquare;dr=1.+negativeSquare;}
    else if(s.type==1){nr=a+negativeSquare;dr=1./a+negativeSquare;}
    else {nr=1.+a*negativeSquare;dr=1.+negativeSquare/a;}
    const double ni=nc*r,di=dc*r;
    const double inv=1./(dr*dr+di*di);
    const double re=(dr*nr+di*ni)*inv;
    const double im=(dr*ni-di*nr)*inv;
    return float(std::sqrt(re*re+im*im));
}
inline float priorityVisibleProfileProductAtHz(const std::array<priority::Stage,6>& stages,double hz) noexcept {
    if(!std::isfinite(hz))hz=1000.;
    float product=1.f;
    // Match the core's binary32 stage results and ordered binary32 products.
    for(const auto& s:stages)product=product*priorityVisibleProfileStageAtHz(s,hz);
    return product;
}
// Two transparent sentinel frames clip out-of-view curve centers. The 241
// interior frames preserve the original 240-step physical +/-18 dB scale.
// Existing monitor IDs/ranges stay unchanged; only their display encoding does.
inline constexpr std::size_t priorityVisibleProfileFrames=243;
inline float priorityVisibleProfileEncodeDb(double db) noexcept {
    if(!std::isfinite(db))return 0.f;
    if(db < -priorityVisibleProfileRangeDb)return -18.f;
    if(db > priorityVisibleProfileRangeDb)return 18.f;
    return float(db*(240./242.));
}
template<std::size_t Points>
inline std::array<float,Points> priorityVisibleProfileCurve(float frequencyHz,float priorityDb,
                                                           float tiltDb,int type,bool enabled) noexcept {
    static_assert(Points>0,"a display needs columns");
    const auto product=priorityVisibleProfileProduct(frequencyHz,priorityDb,tiltDb,type,enabled);
    const auto stages=priorityVisibleProfileStages(frequencyHz,priorityDb,tiltDb,type,enabled);
    const double firstSampleHz=priority::grid().front();
    std::array<float,Points> out{};
    for(std::size_t i=0;i<Points;++i) {
        const double hz=20.*std::pow(1000.,(double(i)+.5)/Points);
        const double value=hz<firstSampleHz
            ?20.*std::log10(std::max(double(priorityVisibleProfileProductAtHz(stages,hz)),1.e-30))
            :priorityVisibleProfileAtHz(product,hz);
        out[i]=priorityVisibleProfileEncodeDb(value);
    }
    return out;
}
} // namespace focus::ui
