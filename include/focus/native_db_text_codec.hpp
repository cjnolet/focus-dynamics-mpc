#pragma once
#include <algorithm>
#include <cmath>
#include <cstdlib>
#include "physical_unit_text.hpp"

namespace focus {
// Physical numeric text ingress only. Retain text quantization in the common
// old/new interval; normalized host automation uses the current layout range.
struct NativeDbTextCodec {
    static bool applies(int index) noexcept {
        return index==0 || index==1 || index==5 || index==6;
    }
    static bool convert(int index,const char* text,double& effective,
                        float* publicNormalized=nullptr) noexcept {
        if(!applies(index) || !text)return false;
        double x=0.;
        if(!physicalText::parse(text,index==5||index==6?"dB":"",x))return false;
        double n=0.;
        if(index==0) {
            if(x < -60. || x > 12.)return false;
            if(x < -30.) {
                const double whole=std::floor(x);
                effective=whole+.1*std::floor((x-whole)*10.+.5);
                if(publicNormalized)*publicNormalized=float((x+60.)/72.);
                return true;
            }
            n=.5+x/(x<=0.?60.:48.);
        } else if(index==1) {
            if(x < -48. || x > 0.)return false;
            n=-x/48.;
        } else if(index==5) {
            if(x < -18. || x > 18.)return false;
            n=(x+18.)/36.;
        } else {
            if(x < -12. || x > 12.)return false;
            n=(x+12.)/24.;
        }
        // Public binary32 normalization precedes the framework's binary64
        // state scale and resource-declared fractional 0.1 dB quantization.
        const float raw=float(std::clamp(n,0.,1.));
        if(publicNormalized)*publicNormalized=raw;
        const double s=std::clamp(double(raw)*1000.,0.,1000.);
        double v=0.;
        if(index==0) {
            if(s==0.)v=-30.;
            else if(s==500.)v=0.;
            else if(s==1000.)v=24.;
            else if(s<500.)v=-30.+((s-0.)*(0.-(-30.)))/(500.-0.);
            else v=0.+((s-500.)*(24.-0.))/(1000.-500.);
        } else if(index==1)v=0.+((-48.-0.)*.001)*s;
        else if(index==5)v=-18.+((18.-(-18.))*.001)*s;
        else v=-12.+((12.-(-12.))*.001)*s;
        const double whole=std::floor(v);
        effective=whole+.1*std::floor((v-whole)*10.+.5);
        return true;
    }
};
}
