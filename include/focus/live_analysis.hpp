#pragma once
#include <algorithm>
#include <array>
#include <cmath>
#include <complex>
#include <cstddef>

namespace focus::live {
// PRIVATE RESEARCH: causal unit-peak Butterworth analysis. Interior bands are
// the sixth-order band-pass transform of a third-order prototype. Cutoff edges
// are prewarped separately; audio shelf zeros use the separate analog grid.
class AnalysisBand {
public:
    void prepare(double lowerHz,double upperHz,double sampleRate,bool first,bool last) noexcept {
        reset();disabled=false;scale=1.;
        constexpr double pi=3.1415926535897932384626433832795;
        constexpr std::array<double,3> qs={.5176380902050415247,.7071067811865475244,1.9318516525781365735};
        const double safe=.499*sampleRate;
        if((!first && lowerHz>=safe) || (first && upperHz<=0.)) {disabled=true;return;}
        if(first || last || upperHz>=safe) {
            mode=first?Mode::low:Mode::high;
            const double f=std::clamp(first?upperHz:lowerHz,1.,safe);
#ifdef FOCUS_LIVE_ANALYSIS_ANALOG
            const double g=pi*f/sampleRate;
#else
            const double g=std::tan(pi*f/sampleRate);
#endif
            for(std::size_t j=0;j<3;++j)sections[j].prepare(g,1./qs[j]);
            return;
        }
        mode=Mode::band;
#ifdef FOCUS_LIVE_ANALYSIS_ANALOG
        const double lo=pi*lowerHz/sampleRate,hi=pi*upperHz/sampleRate;
#else
        const double lo=std::tan(pi*lowerHz/sampleRate),hi=std::tan(pi*upperHz/sampleRate);
#endif
        const double width=hi-lo,center2=lo*hi;
        std::array<std::complex<double>,3> poles{};std::size_t count=0;
        for(int k=0;k<3;++k) {
            const double angle=pi*.5+pi*double(2*k+1)/6.;
            const std::complex<double> proto(std::cos(angle),std::sin(angle));
            const auto half=.5*width*proto;
            const auto root=std::sqrt(half*half-center2);
            for(const auto p:{half+root,half-root})if(p.imag()>0. && count<poles.size())poles[count++]=p;
        }
        if(count!=3) {disabled=true;return;}
        double product=1.;
        for(std::size_t j=0;j<3;++j) {
            const double natural=std::abs(poles[j]);
            sections[j].prepare(natural,-2.*poles[j].real()/natural);product*=natural;
        }
        scale=width*width*width/product;
    }
    void reset() noexcept {for(auto& section:sections)section.reset();}
    double process(double x) noexcept {
        if(disabled)return 0.;
        for(auto& section:sections)x=section.process(x,mode);
        return x*scale;
    }
private:
    enum class Mode {low,band,high};
    struct Section {
        void prepare(double g,double damping) noexcept {
            k=damping;a1=1./(1.+g*(g+k));a2=g*a1;a3=g*a2;reset();
        }
        void reset() noexcept {s1=s2=0.;}
        double process(double x,Mode mode) noexcept {
            const double v3=x-s2;
            const double v1=a1*s1+a2*v3;
            const double v2=s2+a2*s1+a3*v3;
            s1=2.*v1-s1;s2=2.*v2-s2;
            return mode==Mode::low?v2:(mode==Mode::band?v1:x-k*v1-v2);
        }
        double k=1.,a1=1.,a2=0.,a3=0.,s1=0.,s2=0.;
    };
    std::array<Section,3> sections{};Mode mode=Mode::band;double scale=1.;bool disabled=false;
};
}
