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

// Keep the wire output at unity while evolving a residual recurrence.
// Preserve the initial active-to-unity projection once per reset; later
// isolated unity crossings retain the residual, and two unity samples clear it.
// Each channel advances these histories only when processing audio.
class ShelfSection {
public:
    void prepare(double hz,double sr,double q) noexcept {zero=3.1415926535897932384626433832795*hz/sr;k=1./q;reset();setPoleRatio(1.);}
    void reset() noexcept {x1={};x2={};e1={};e2={};unityRun={};seenActive={};once={};}
    void setPoleRatio(double ratio) noexcept {
        const double pole=zero*ratio,den=1.+pole*k+pole*pole;
        const double difference=zero-pole,sum=zero+pole,squareDifference=difference*sum;
        c0=(difference*k+squareDifference)/den;
        c1=2.*squareDifference/den;
        c2=(-difference*k+squareDifference)/den;
        a1=2.*(pole*pole-1.)/den;a2=(1.-pole*k+pole*pole)/den;identity=ratio==1.;
    }
    double process(double x,std::size_t c) noexcept {
        const double e=c0*x+c1*x1[c]+c2*x2[c]-a1*e1[c]-a2*e2[c];
        x2[c]=x1[c];x1[c]=x;
        unityRun[c]=identity?std::min(2u,unityRun[c]+1u):0u;
        if(!identity)seenActive[c]=true;
        if(identity&&seenActive[c]&&!once[c]){e2[c]=e1[c];e1[c]=0.;once[c]=true;return x;}
        if(unityRun[c]>=2u)e1[c]=e2[c]=0.;
        else {e2[c]=e1[c];e1[c]=e;}
        return identity?x:x+e;
    }
private:
    double zero=0.,k=1.,a1=0.,a2=0.,c0=0.,c1=0.,c2=0.;bool identity=true;
    std::array<double,2> x1{},x2{},e1{},e2{};
    std::array<unsigned,2> unityRun{};
    std::array<bool,2> seenActive{},once{};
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
