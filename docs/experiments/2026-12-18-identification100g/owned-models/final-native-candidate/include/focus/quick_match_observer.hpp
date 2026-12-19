#pragma once
#include <algorithm>
#include <array>
#include <cmath>

// Owned scalar equations recovered and independently tested in F021.
// Transient meter only: no audio history, FIFO, allocation or signal feedback.
namespace focus::quickmatch {
class Observer {
public:
    void prepare(double rate) noexcept {
        const double inv=1./rate;
        const double linear=2.*(21.962782736*inv);
        const double square=inv*(182.57144161000002*inv);
        const double scale=1./(square+(linear+4.));
        const double k=1.0954449901400576*((square*1.433934302386369)*scale);
        cf={k,k+k,k,(square+square-8.)*scale,(square+(4.-linear))*scale};
        step=float(1./rate);
        reset();
    }
    void reset() noexcept {
        x1={};x2={};y1={};y2={};ratio=1.;readback=1.f;hasSignal=false;
    }
    void resetTrim() noexcept {ratio=1.;}
    void process(const std::array<double,4>& taps) noexcept {
        std::array<double,4> v{};
        double peak=0.;
        for(std::size_t c=0;c<4;++c) {
            const double x=std::abs(taps[c]);
            peak=std::max(peak,x);
            v[c]=(x1[c]*cf[1]+x2[c]*cf[2])-(y2[c]*cf[4]+y1[c]*cf[3])+x*cf[0];
            x2[c]=x1[c];x1[c]=x;y2[c]=y1[c];y1[c]=v[c];
        }
        constexpr double epsilon=double(.001f);
        if(peak>10.*epsilon) {
            const double quotient=(v[0]+epsilon+v[1])/(v[2]+epsilon+v[3]);
            ratio+=(quotient-ratio)*double(step);
            hasSignal=true;
        }
        readback=float(ratio);
    }
    bool valid() const noexcept {return hasSignal && readback>0.f && std::isfinite(readback);}
    float value() const noexcept {return readback;}
    double offsetDb() const noexcept {return valid()?20.*std::log10(double(readback)):0.;}
private:
    std::array<double,5> cf{};
    std::array<double,4> x1{},x2{},y1{},y2{};
    double ratio=1.;
    float step=0.f,readback=1.f;
    bool hasSignal=false;
};
}
