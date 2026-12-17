#pragma once
#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>
#include <cstring>

namespace focus::live {
// Preparation builds the tables; the audio path uses float bit decomposition.
class SixthRoot {
public:
    void prepare() noexcept {
        for (int i=0;i<=512;++i) mantissa[std::size_t(i)]=float(std::pow(1.+double(i)/512.,1./6.));
        for (int i=0;i<255;++i) exponent[std::size_t(i)]=float(std::exp2(double(i-127)/6.));
    }
    float operator()(float value) const noexcept {
        value=std::clamp(value,1e-24f,1e24f);
        std::uint32_t bits;std::memcpy(&bits,&value,sizeof(bits));
        const auto m=bits&0x7fffffu;const auto i=m>>14;
        const float t=float(m&0x3fffu)*(1.f/16384.f);
        return exponent[(bits>>23)&255u]*(mantissa[i]+t*(mantissa[i+1]-mantissa[i]));
    }
private:
    std::array<float,513> mantissa{};
    std::array<float,255> exponent{};
};

// Analog numerator and denominator share Q but have distinct natural frequency.
// Direct form I uses actual past input/output samples while poles are modulated.
class ShelfSection {
public:
    void prepare(double hz,double sr,double q) noexcept {zero=3.1415926535897932384626433832795*hz/sr;k=1./q;reset();setPoleRatio(1.);}
    void reset() noexcept {x1={};x2={};y1={};y2={};}
    void setPoleRatio(double ratio) noexcept {
        const double pole=zero*ratio,den=1.+pole*k+pole*pole;
        b0=(1.+zero*k+zero*zero)/den;b1=2.*(zero*zero-1.)/den;b2=(1.-zero*k+zero*zero)/den;
        a1=2.*(pole*pole-1.)/den;a2=(1.-pole*k+pole*pole)/den;identity=ratio==1.;
    }
    double process(double x,std::size_t c) noexcept {
        double y=identity?x:b0*x+b1*x1[c]+b2*x2[c]-a1*y1[c]-a2*y2[c]; x2[c]=x1[c];x1[c]=x;y2[c]=y1[c];y1[c]=y;return y;
    }
private:
    double zero=0.,k=1.,a1=0.,a2=0.,b0=1.,b1=0.,b2=0.;bool identity=true;
    std::array<double,2> x1{},x2{},y1{},y2{};
};

class Shelf {
public:
    void prepare(double analogCrossoverHz,double sampleRate) noexcept {
        constexpr std::array<double,3> qs={.5176380902050415247,.7071067811865475244,1.9318516525781365735};
        for(std::size_t i=0;i<sections.size();++i) sections[i].prepare(analogCrossoverHz,sampleRate,qs[i]);
    }
    void reset() noexcept {for(auto& section:sections)section.reset();}
    void setPoleRatio(double ratio) noexcept {for(auto& section:sections)section.setPoleRatio(ratio);}
    double process(double x,std::size_t channel) noexcept {
        for(auto& section:sections)x=section.process(x,channel);
        return x;
    }
private:
    std::array<ShelfSection,3> sections{};
};
}
