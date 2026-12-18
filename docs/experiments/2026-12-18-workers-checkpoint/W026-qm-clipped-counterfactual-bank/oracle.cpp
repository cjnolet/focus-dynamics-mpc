#define focus oracle_focus
#define review_create oracle_review_create
#define review_free oracle_review_free
#define review_set oracle_review_set
#define review_process oracle_review_process
#define review_click oracle_review_click
#define review_latency oracle_review_latency
#define review_controls oracle_review_controls
#define review_statistics oracle_review_statistics
#define focus_core_new oracle_focus_core_new
#define focus_core_free oracle_focus_core_free
#define focus_core_latency oracle_focus_core_latency
#define focus_core_reset oracle_focus_core_reset
#define focus_core_process oracle_focus_core_process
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
