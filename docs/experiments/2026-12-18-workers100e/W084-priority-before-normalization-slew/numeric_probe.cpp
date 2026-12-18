#include <algorithm>
#include <array>
#include <cmath>
#include <cstddef>
#include <cstdint>
#include <cstring>
#include <limits>
#define private public
#include <focus/dynamics.hpp>
#undef private
extern "C" __attribute__((visibility("default"))) void w084_probe(int rate,int phase,int count,double* out) {
    focus::Dynamics d;d.prepare(float(rate));focus::Parameters p;
    p.threshold=-30.f;p.auto_gain=false;p.priority=7.f;p.tilt=-2.f;p.priority_freq=710.f;p.knee=focus::Knee::Hard;
    float l=0.f,r=0.f;d.process(&l,&r,1,p);
    const float targets[]={-13.f,-12.7f,18.f};
    for(int k=0;k<phase;++k){p.priority=targets[k];for(int n=0;n<8192;++n)d.process(&l,&r,1,p);}
    const auto start=d.rawPriorityCurrent;p.priority=targets[phase];
    for(int n=0;n<count;++n)d.process(&l,&r,1,p);
    out[0]=d.rawPriorityStep;
    for(int b=0;b<16;++b){out[1+b]=start[b];out[17+b]=double(d.rawPriorityTarget[b]);out[33+b]=d.rawPriorityCurrent[b];}
}
