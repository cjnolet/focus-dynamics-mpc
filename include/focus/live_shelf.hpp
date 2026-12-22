#pragma once
#include <dsp_lab/runtime_filters.hpp>
#include <dsp_lab/runtime_pair.hpp>
#if defined(FOCUS_APPROXIMATE_CPU) && FOCUS_APPROXIMATE_CPU
#include <dsp_lab/runtime_float_quantize.hpp>
#include <dsp_lab/runtime_reflected_mapped.hpp>
#endif
#include <algorithm>
#include <array>
#include <cmath>
#include <cstddef>
#include <cstdint>
#include <cstring>

namespace focus::live {
// Owned equation-level reconstruction. Private diagnostic; no vendor code.
class ShelfSection {
public:
    void prepare(double mapping,const std::array<double,3>& fixed) noexcept {
        scale=mapping;numerator=fixed;scaleSquared=scale*scale;
        mappedNumerator=map(numerator[0],numerator[1],numerator[2]);
#if defined(FOCUS_APPROXIMATE_CPU) && FOCUS_APPROXIMATE_CPU
        fastStatic=std::isfinite(scale)&&scale>1.e-75&&scale<1.e75&&
                   reflected.prepare(mappedNumerator,numerator[2]);
#endif
        reset();
    }
    void reset() noexcept {phaseCount=phaseNext=0;x1={};x2={};y1={};y2={};}
    void setDirectGain(double g) noexcept {b0=g;b1=b2=a1=a2=0.;}
    void setRoot(float radius,float angle) noexcept {
        const float aa=radius*radius;
        const float negcos=phaseNegCos(angle);
        const float bb=radius*negcos;
#if defined(FOCUS_APPROXIMATE_CPU) && FOCUS_APPROXIMATE_CPU
        dsp_lab::runtime::ReflectedMappedDC::Coefficients fast;
        if(fastStatic&&reflected.design(scaleSquared*double(aa),scale*double(bb),fast)) {
            b0=fast.b0;b1=fast.b1;b2=fast.b2;a1=fast.a1;a2=fast.a2;return;
        }
#endif
        const auto& n=mappedNumerator;
        const auto d=map(double(aa),double(bb),1.);
        const double inv=1./d[0];
        b0=n[0]*inv;b1=n[1]*inv;b2=n[2]*inv;
        a1=d[1]*inv;a2=d[2]*inv;
        const double rb=1./std::max(b2/b0,1.);
        const double ra=1./std::max(a2,1.);
        b2=b2*(rb*rb);b1=rb*b1;
        a2=a2*(ra*ra);a1=ra*a1;
        const double norm=(a2+(a1+1.))/(b2+(b0+b1));
        b2=b2*norm;b1=b1*norm;b0=b0*norm;
    }
    static void setRootPair(ShelfSection& first,ShelfSection& second,float radius,float angle0,float angle1) noexcept {
        using Pair=dsp_lab::runtime::DoublePair;
        const float aa=radius*radius;
        const float bb0=radius*first.phaseNegCos(angle0);
        const float bb1=radius*second.phaseNegCos(angle1);
        const Pair one(1.);
        const Pair u=Pair(first.scaleSquared,second.scaleSquared)*Pair(double(aa));
        const Pair v=Pair(first.scale,second.scale)*Pair(double(bb0),double(bb1));
#if defined(FOCUS_APPROXIMATE_CPU) && FOCUS_APPROXIMATE_CPU
        dsp_lab::runtime::ReflectedMappedDC::PairCoefficients fast;
        if(first.fastStatic&&second.fastStatic&&
           dsp_lab::runtime::ReflectedMappedDC::designPair(first.reflected,second.reflected,u,v,fast)) {
            first.b0=fast.b0[0];second.b0=fast.b0[1];first.b1=fast.b1[0];second.b1=fast.b1[1];
            first.b2=fast.b2[0];second.b2=fast.b2[1];first.a1=fast.a1[0];second.a1=fast.a1[1];
            first.a2=fast.a2[0];second.a2=fast.a2[1];return;
        }
#endif
        const Pair sum=u+one,difference=one-u;
        const Pair inv=one/(v+sum);
        Pair b0=Pair(first.mappedNumerator[0],second.mappedNumerator[0])*inv;
        Pair b1=Pair(first.mappedNumerator[1],second.mappedNumerator[1])*inv;
        Pair b2=Pair(first.mappedNumerator[2],second.mappedNumerator[2])*inv;
        Pair a1=(difference+difference)*inv;
        Pair a2=(sum-v)*inv;
        const Pair rb=one/maximum(b2/b0,one),ra=one/maximum(a2,one);
        b2=b2*(rb*rb);b1=rb*b1;
        a2=a2*(ra*ra);a1=ra*a1;
        const Pair norm=(a2+(a1+one))/(b2+(b0+b1));
        b2=b2*norm;b1=b1*norm;b0=b0*norm;
        first.b0=b0[0];second.b0=b0[1];first.b1=b1[0];second.b1=b1[1];
        first.b2=b2[0];second.b2=b2[1];first.a1=a1[0];second.a1=a1[1];
        first.a2=a2[0];second.a2=a2[1];
    }
    double process(double x,std::size_t c) noexcept {
        // Grouped double arithmetic retains the Live shelf's rounding order.
        const double y=dsp_lab::runtime::biquadValue<dsp_lab::runtime::BiquadArithmetic::grouped>(
            x,b0,b1,b2,a1,a2,x1[c],x2[c],y1[c],y2[c]);
        x2[c]=x1[c];y2[c]=y1[c];x1[c]=x;y1[c]=y;return y;
    }
    std::array<double,5> coefficients() const noexcept {return {b2,b0,b1,a2,a1};}
private:
    float phaseNegCos(float angle) noexcept {
        std::uint32_t key;std::memcpy(&key,&angle,sizeof(key));
        const std::uint32_t exponent=key&0x7f800000u;
        if(exponent==0 || exponent==0x7f800000u) {
            const float cc=std::cos(angle);
            return -2.f*cc;
        }
        for(std::uint32_t i=0;i<phaseCount;++i)
            if(phaseKeys[i]==key)return phaseValues[i];
        const float cc=std::cos(angle);
        const float negcos=-2.f*cc;
        phaseKeys[phaseNext]=key;phaseValues[phaseNext]=negcos;
        phaseNext=(phaseNext+1u)&3u;
        if(phaseCount<4u)++phaseCount;
        return negcos;
    }
    std::array<std::uint32_t,4> phaseKeys{};
    std::array<float,4> phaseValues{};
    std::uint32_t phaseCount=0,phaseNext=0;
    std::array<double,3> map(double A,double B,double C) const noexcept {
        const double u=scaleSquared*A;
        const double v=scale*B;
        const double sum=u+C;
        const double difference=C-u;
        return {v+sum,difference+difference,sum-v};
    }
    double scale=1.,b0=1.,b1=0.,b2=0.,a1=0.,a2=0.;
    double scaleSquared=1.;
#if defined(FOCUS_APPROXIMATE_CPU) && FOCUS_APPROXIMATE_CPU
    dsp_lab::runtime::ReflectedMappedDC reflected;
    bool fastStatic=false;
#endif
    std::array<double,3> numerator{},mappedNumerator{};
    std::array<double,2> x1{},x2{},y1{},y2{};
};

class Shelf {
public:
    static constexpr double pi=3.1415926535897932384626433832795;
    void prepare(double crossoverHz,double sampleRate) noexcept {
        gainCacheValid=false;
#if defined(FOCUS_APPROXIMATE_CPU) && FOCUS_APPROXIMATE_CPU
        allowQuantize=crossoverHz>=1000.;
#endif
        const double mapping=sampleRate/(pi*double(float(crossoverHz)));
        double angle=pi/4.;const double step=(2.*pi)/3.;
        for(auto& section:sections) {
            const double b=-2.*std::cos(angle);
            section.prepare(mapping,{1.,double(float(b)),1.});angle+=step;
        }
        setGainRatio(1.f);
    }
    void reset() noexcept {for(auto& section:sections)section.reset();}
    void setGainRatio(float G) noexcept {
#if defined(FOCUS_APPROXIMATE_CPU) && FOCUS_APPROXIMATE_CPU
        if(allowQuantize)G=dsp_lab::runtime::quantizePositiveFloat<7,true>(G);
#endif
        std::uint32_t bits;std::memcpy(&bits,&G,sizeof(bits));
        if(gainCacheValid && bits==cachedGainBits)return;
        constexpr float Q=0.707106769084930419921875f;
        const float root=std::sqrt(G);
        const float B=1.f/(root*Q);
        const float C=1.f/G;
        const float inv=1.f/(C+C);
        const float real=inv*(0.f-B);
        const float square=B*B;
        const float fourC=C*4.f;
        const float delta=std::abs(square-fourC);
        const float imag=inv*std::sqrt(delta);
        const float real2=real*real,imag2=imag*imag;
        const float radius=std::pow(real2+imag2,float(.5/3.));
        float angle=std::atan2(imag,real)*float(1./3.);
        const float step=float((2.*pi)/3.);
        const float secondAngle=angle+step;
        ShelfSection::setRootPair(sections[0],sections[1],radius,angle,secondAngle);
        sections[2].setRoot(radius,secondAngle+step);
        cachedGainBits=bits;
        gainCacheValid=bits>=0x00800000u && bits<0x7f800000u;
    }
    double process(double x,std::size_t c) noexcept {
        for(auto& section:sections)x=section.process(x,c);return x;
    }
    const std::array<ShelfSection,3>& coefficients() const noexcept {return sections;}
private:
    std::array<ShelfSection,3> sections{};
    std::uint32_t cachedGainBits=0;
    bool gainCacheValid=false;
#if defined(FOCUS_APPROXIMATE_CPU) && FOCUS_APPROXIMATE_CPU
    bool allowQuantize=false;
#endif
};
}
