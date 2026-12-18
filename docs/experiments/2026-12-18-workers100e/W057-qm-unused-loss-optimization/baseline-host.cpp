#include <algorithm>
#include <array>
#include <cmath>
#include <complex>
#include <cstddef>
#include <cstdint>
#include <cstring>
#include <limits>
#include <new>
#include <focus/live_analysis.hpp>
#include <focus/live_shelf.hpp>
// Access is changed only in this diagnostic host; object layout/audio arithmetic
// are unchanged. The production candidate patch contains no host accessors.
#define private public
#include <focus/dynamics.hpp>
#undef private

struct ReviewHost { focus::Dynamics core; focus::Parameters parameters; };
static focus::Parameters parameters(const float* v) {
    focus::Parameters p;
    p.bypass=v[0]!=0; p.threshold=v[1]; p.auto_gain=v[2]!=0; p.output=v[3];
    p.speed=v[4]; p.knee=v[5]==0?focus::Knee::Hard:focus::Knee::Soft;
    p.priority=v[6]; p.tilt=v[7]; p.mix=v[8]; p.priority_freq=v[9];
    p.priority_type=static_cast<focus::PriorityType>(int(v[10])); p.priority_on_off=v[11]!=0;
    return p;
}
extern "C" {
void* review_create(float rate,const float* values) {
    auto* h=new(std::nothrow) ReviewHost;
    if(!h)return nullptr;
    h->parameters=parameters(values);h->core.prepare(rate);return h;
}
void review_free(void* p) {delete static_cast<ReviewHost*>(p);}
void review_set(void* p,const float* v) {static_cast<ReviewHost*>(p)->parameters=parameters(v);}
void review_process(void* p,float* l,float* r,std::size_t n) {
    auto& h=*static_cast<ReviewHost*>(p);h.core.process(l,r,n,h.parameters);
}
float review_click(void* p) {
    auto& h=*static_cast<ReviewHost*>(p);h.core.quickMatch(h.parameters);return h.parameters.output;
}
int review_latency(void* p) {return static_cast<ReviewHost*>(p)->core.latencySamples();}
void review_controls(void* p,float* out) {
    const auto& v=static_cast<ReviewHost*>(p)->parameters;
    const float a[]={float(v.bypass),v.threshold,float(v.auto_gain),v.output,v.speed,float(v.knee),
                     v.priority,v.tilt,v.mix,v.priority_freq,float(v.priority_type),float(v.priority_on_off)};
    std::memcpy(out,a,sizeof(a));
}
void review_statistics(void* p,double* out) {
    const auto& d=static_cast<ReviewHost*>(p)->core;
#if QM_COVARIANCE
    const double a[]={d.inputPower,d.outputPower,d.wetPower,d.dryWetPower,d.blend,d.gain};
#else
    const double a[]={d.inputPower,d.outputPower,0.,0.,d.blend,d.gain};
#endif
    std::memcpy(out,a,sizeof(a));
}
void* focus_core_new(float rate) {
    auto* d=new(std::nothrow) focus::Dynamics;if(d)d->prepare(rate);return d;
}
void focus_core_free(void* p) {delete static_cast<focus::Dynamics*>(p);}
int focus_core_latency(void* p) {return static_cast<focus::Dynamics*>(p)->latencySamples();}
void focus_core_reset(void* p) {static_cast<focus::Dynamics*>(p)->reset();}
void focus_core_process(void* p,float* l,float* r,std::size_t n,const float* v) {
    static_cast<focus::Dynamics*>(p)->process(l,r,n,parameters(v));
}
}

extern "C" void review_bank(void* p,double* out) {
 const auto& d=static_cast<ReviewHost*>(p)->core;
 for(std::size_t j=0;j<65;++j){out[j]=d.virtualGain[j];out[65+j]=d.virtualPower[j];out[130+j]=d.virtualClipLoss[j];out[195+j]=d.virtualGainTarget[j];}
}
extern "C" int review_authority(void* p) {
 auto& h=*static_cast<ReviewHost*>(p);auto& d=h.core;const auto& p0=h.parameters;
 if(p0.bypass || p0.mix<=0 || !(d.blend>0.) || !std::isfinite(d.blend) || !(d.inputPower>1e-12) || !(d.wetPower>1e-12) || !std::isfinite(d.dryWetPower))return 0;
 const double m=d.blend,dry=1.-m,A=m*m*d.wetPower,B=2.*m*dry*d.dryWetPower,C=(dry*dry-1.)*d.inputPower,disc=B*B-4.*A*C;
 if(!(A>0.) || !(disc>=0.) || !std::isfinite(disc))return 0;
 const double q=-.5*(B+std::copysign(std::sqrt(disc),B));const double a=!std::signbit(B)?(q!=0.?C/q:0.):q/A;
 if(!(a>0.) || !std::isfinite(a))return 0;
 const float threshold=focus::quantizeThresholdDb(p0.threshold);const float makeup=p0.auto_gain?std::max(0.f,p0.knee==focus::Knee::Hard?(-threshold-14.4f)/3.05f:(-threshold-2.4f)/4.14f):0.f;
 int authority=0;d.counterfactualOutput(std::clamp(20.*std::log10(a)-double(makeup),-30.,24.),&authority);return authority;
}

extern "C" std::size_t review_object_bytes(){return sizeof(focus::Dynamics);}
