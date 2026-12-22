#pragma once
#if defined(FOCUS_APPROXIMATE_CPU) && FOCUS_APPROXIMATE_CPU && defined(__aarch64__)
#include "live_analysis_arm64.hpp"
#else
#include <array>
#include <dsp_lab/runtime_idle.hpp>
#include <dsp_lab/runtime_filters.hpp>
#if defined(__clang__)
#include <dsp_lab/runtime_pair.hpp>
#endif
#include <cmath>
#include <cstddef>

namespace focus::live {
// Owned standard odd-order Butterworth complementary allpass crossover.
// Private diagnostic; no proprietary tables or implementation code.
class AnalysisCrossover {
public:
    void prepare(double hz,double sampleRate) noexcept {
        constexpr double pi=3.1415926535897932384626433832795;
        const double warped=std::tan(pi*hz/sampleRate)*sampleRate;
        const double k=sampleRate/warped,k2=k*k;
        for(std::size_t j=0;j<7;++j) {
            const double damping=-2.*std::cos((double(2*(j+1)+14)*pi)/30.);
            const double middle=k*damping,total=1.+k2,inv=1./(middle+total);
            const double a1=((1.-k2)*inv)*2.,a2=(total-middle)*inv;
            const auto stage=j/2,lane=j%2;
            coefficients[stage][0][lane]=1.; // b2
            coefficients[stage][1][lane]=a2; // b0
            coefficients[stage][2][lane]=a1; // b1
            coefficients[stage][3][lane]=a2; // a2
            coefficients[stage][4][lane]=a1; // a1
        }
        const double a=(1.-k)*(1./(1.+k));
        coefficients[3][0][1]=0.;coefficients[3][1][1]=a;
        coefficients[3][2][1]=1.;coefficients[3][3][1]=0.;coefficients[3][4][1]=a;
        reset();
    }
    void reset() noexcept {states={};}
#if defined(__clang__) || defined(__GNUC__)
    __attribute__((always_inline))
#endif
    std::array<double,2> process(double input) noexcept {
#if defined(__clang__)
#pragma clang fp contract(off)
#endif
        std::array<double,2>x{input,input};
        for(std::size_t stage=0;stage<4;++stage) {
            const auto& c=coefficients[stage];auto& s=states[stage];
            for(std::size_t lane=0;lane<2;++lane) {
                const double delayed=c[0][lane]*s[1][lane];
                const double direct=c[1][lane]*x[lane];
                const double previous=c[2][lane]*s[0][lane];
                const double feedback=c[3][lane]*s[2][lane]+c[4][lane]*s[3][lane];
                const double y=((direct+previous)-feedback)+delayed;
                s[1][lane]=s[0][lane];s[0][lane]=x[lane];
                s[2][lane]=s[3][lane];s[3][lane]=y;x[lane]=y;
            }
        }
        return {(x[0]+x[1])*.5,(x[0]-x[1])*.5};
    }
#if defined(__clang__)
    // Callback-local batch only: every recurrence step and state bit is kept.
    template<std::size_t Capacity>
    void processBlock(double* residual,float* low,std::size_t count) noexcept {
        using Vector=dsp_lab::runtime::DoublePair;
        std::array<Vector,Capacity> x;
        for(std::size_t i=0;i<count;++i)x[i]=Vector(residual[i]);
        for(std::size_t stage=0;stage<4;++stage) {
            const auto& c=coefficients[stage];auto& s=states[stage];
            Vector x1(s[0][0],s[0][1]),x2(s[1][0],s[1][1]);
            Vector y2(s[2][0],s[2][1]),y1(s[3][0],s[3][1]);
            dsp_lab::runtime::biquadDf1DelayedLastBlock(x.data(),count,
                Vector(c[1][0],c[1][1]),Vector(c[2][0],c[2][1]),Vector(c[0][0],c[0][1]),
                Vector(c[4][0],c[4][1]),Vector(c[3][0],c[3][1]),x1,x2,y2,y1);
            for(std::size_t lane=0;lane<2;++lane) {
                s[0][lane]=x1[lane];s[1][lane]=x2[lane];s[2][lane]=y2[lane];s[3][lane]=y1[lane];
            }
        }
        for(std::size_t i=0;i<count;++i) {
            low[i]=float((x[i][0]+x[i][1])*.5);
            residual[i]=(x[i][0]-x[i][1])*.5;
        }
    }
#endif
private:
    using Pair=std::array<double,2>;
    std::array<std::array<Pair,5>,4>coefficients{};
    std::array<std::array<Pair,4>,4>states{};
};
class AnalysisBank {
public:
    void prepare(double sampleRate) noexcept {
        double hz=60.;
        for(auto& edge:edges) {
            edge.prepare(double(float(hz)),sampleRate);
            hz*=1.4903335588875872;
        }
    }
    void reset() noexcept {for(auto& edge:edges)edge.reset();zeroInput.invalidate();}
    // Called occasionally at block boundaries. Retain every state bit: only a
    // proven fixed point permits suspending subsequent positive-zero steps.
    void certifyZeroInput() noexcept {
        if(zeroInput.valid())return;
        auto trial=*this;
        trial.zeroInput.invalidate();
        const auto bands=trial.process(0.);
        zeroInput.observe(0.,edges,trial.edges,bands);
    }
#if defined(__clang__)
    bool hasExactZeroInputCertificate() const noexcept {return zeroInput.valid();}
#endif
    std::array<float,16> process(double mid) noexcept {
        if(zeroInput.canReuse(mid))return zeroInput.output();
        zeroInput.invalidate();
        std::array<float,16>bands{};
        for(std::size_t edge=0;edge<15;++edge) {
            const auto pair=edges[edge].process(mid);
            bands[edge]=float(pair[0]);mid=pair[1];
        }
        bands[15]=float(mid);return bands;
    }
#if defined(__clang__)
    template<std::size_t Capacity>
    void processBlock(const double* input,std::array<float,16>* output,std::size_t count) noexcept {
        std::size_t prefix=0;
        // The scalar API keeps its certificate through a positive-zero prefix,
        // then invalidates on the first other sample and never recertifies here.
        while(prefix<count && zeroInput.canReuse(input[prefix])) {
            output[prefix]=zeroInput.output();++prefix;
        }
        if(prefix==count)return;
        zeroInput.invalidate();
        std::array<double,Capacity> residual;
        std::array<float,Capacity> low;
        const auto remaining=count-prefix;
        for(std::size_t i=0;i<remaining;++i)residual[i]=input[prefix+i];
        for(std::size_t edge=0;edge<15;++edge) {
            edges[edge].template processBlock<Capacity>(residual.data(),low.data(),remaining);
            for(std::size_t i=0;i<remaining;++i)output[prefix+i][edge]=low[i];
        }
        for(std::size_t i=0;i<remaining;++i)output[prefix+i][15]=float(residual[i]);
    }
#endif
private:
    std::array<AnalysisCrossover,15>edges{};
    dsp_lab::runtime::ExactZeroInputCache<double,std::array<float,16>> zeroInput;
};
}

#endif
