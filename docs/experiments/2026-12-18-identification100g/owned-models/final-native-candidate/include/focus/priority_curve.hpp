#pragma once
#include <algorithm>
#include <array>
#include <cmath>
#include <cstddef>

// Owned analog-response equations and operation order identified in F015.
// No vendor code, resource array, internal call, or sample-rate warp.
namespace focus::priority {
constexpr double ratio=1.4903335588875872;
constexpr double centerFactor=.819140237224989;
constexpr double qFactor=.7071067811865476;
struct Stage {double db=0.,hz=1000.,q=2.;int type=0;bool enabled=true;};
struct Curve {std::array<float,34> product{};std::array<double,16> selected{};double normalizer=0.;};
inline std::array<Stage,6> defaults() noexcept {
    return {{{0.,250.,.6,1,true},{0.,1000.,2.,0,true},
             {0.,60.,2.,1,true},{0.,16000.,2.,1,true},
             {0.,1600.,.6,0,true},{0.,4000.,.6,2,true}}};
}
inline std::array<double,34> grid() noexcept {
    std::array<double,34> out{};double edge=60.;
    const double step=std::sqrt(double(float(ratio)));
    for(std::size_t j=0;j<17;++j){const float center=float(edge*centerFactor);out[2*j]=double(center);out[2*j+1]=double(center)*step;edge*=ratio;}
    return out;
}
inline std::array<float,34> stage(const Stage& s) noexcept {
    std::array<float,34> out{};
    if(!s.enabled){out.fill(1.f);return out;}
    const double gain=std::pow(10.,s.db*.05);
    const double a=std::sqrt(gain),v=std::sqrt(a);
    const double q=(s.q*qFactor)*qFactor;
    const double fc=std::max(s.hz,55.);
    const auto points=grid();
    const double nc=s.type==0?a/(q*.5):v/q;
    const double dc=s.type==0?1./(a*(q*.5)):1./(v*q);
    for(std::size_t j=0;j<34;++j){
        const double r=points[j]/fc;
        const double negativeSquare=0.-r*r;
        double nr,dr;
        if(s.type==0){nr=1.+negativeSquare;dr=1.+negativeSquare;}
        else if(s.type==1){nr=a+negativeSquare;dr=1./a+negativeSquare;}
        else {nr=1.+a*negativeSquare;dr=1.+negativeSquare/a;}
        const double ni=nc*r,di=dc*r;
        const double inv=1./(dr*dr+di*di);
        const double re=(dr*nr+di*ni)*inv;
        const double im=(dr*ni-di*nr)*inv;
        out[j]=float(std::sqrt(re*re+im*im));
    }
    return out;
}
inline Curve combine(const std::array<Stage,6>& stages) noexcept {
    Curve out;out.product.fill(1.f);
    for(const auto& s:stages){const auto row=stage(s);for(std::size_t j=0;j<34;++j)out.product[j]=out.product[j]*row[j];}
    const double norm=double(float(ratio));
    for(std::size_t b=0;b<16;++b){out.selected[b]=std::max(.01,double(out.product[2*b+2]));out.normalizer+=out.selected[b]/norm;}
    return out;
}
inline std::array<float,16> reciprocals(const Curve& c,double threshold) noexcept {
    std::array<float,16> out{};const double norm=double(float(ratio));
    for(std::size_t b=0;b<16;++b){const double w=((c.selected[b]/norm)*threshold)/c.normalizer;out[b]=float(1./w);}
    return out;
}
inline float detectorMagnitude(float input,float eq,bool post) noexcept {
    const float weighted=input*(post?1.f:eq);
    return std::abs(weighted);
}
}
