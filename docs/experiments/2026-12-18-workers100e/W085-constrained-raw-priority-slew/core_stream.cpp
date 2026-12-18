#include <focus/dynamics.hpp>
#include <new>
extern "C" {
__attribute__((visibility("default"))) void* focus_core_new(float sampleRate) {
    auto* core=new(std::nothrow) focus::Dynamics;
    if(!core) return nullptr;
    try {core->prepare(sampleRate);} catch(...) {delete core;return nullptr;}
    return core;
}
__attribute__((visibility("default"))) void focus_core_free(void* handle) {delete static_cast<focus::Dynamics*>(handle);}
__attribute__((visibility("default"))) int focus_core_latency(void* handle) {return static_cast<focus::Dynamics*>(handle)->latencySamples();}
__attribute__((visibility("default"))) void focus_core_reset(void* handle) {static_cast<focus::Dynamics*>(handle)->reset();}
__attribute__((visibility("default"))) void focus_core_process(void* handle,float* left,float* right,std::size_t frames,const float* values) {
    focus::Parameters p;
    p.bypass=values[0]!=0;p.threshold=values[1];p.auto_gain=values[2]!=0;p.output=values[3];
    p.speed=values[4];p.knee=values[5]==0?focus::Knee::Hard:focus::Knee::Soft;
    p.priority=values[6];p.tilt=values[7];p.mix=values[8];p.priority_freq=values[9];
    p.priority_type=static_cast<focus::PriorityType>(int(values[10]));p.priority_on_off=values[11]!=0;
    static_cast<focus::Dynamics*>(handle)->process(left,right,frames,p);
}
}
