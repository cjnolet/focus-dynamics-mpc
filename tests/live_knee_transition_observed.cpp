// Sparse observed incremental regression from training data. This is not
// sonic-identity or fresh acceptance evidence. No implementation gain formula or weight is asserted.
//
// Six zero-based anchors were fixed before selected-model anchor inspection:
// 64,128,256,512,1024,2048. Literal samples come from the original local capture
// audio-endpoint-nyquist-t36-r96000, identical left/right channels.
// Reference NPY SHA256:
// bc925159940b1f1b5cfe508284d74fe27c02d1e887bbed0a01dca45306f4f870
// Exact reference provenance is authoritative in CONTRACT-FREEZE.json, SHA256:
// 841229e33dee6cbc914db068ba69722ead880e39c44ccbfc530a6e0742f4487b
// The frozen baseline aggregate below is the raw six-sample Euclidean error
// norm of original0.5.1 against those same measured samples, without alignment,
// output normalization or parameter fitting. No dense PCM is embedded here.

#include <focus/dynamics.hpp>
#include <algorithm>
#include <array>
#include <cmath>
#include <cstddef>
#include <cstring>
#include <iomanip>
#include <iostream>

namespace {
constexpr std::size_t frames=4096;
using Frame=std::array<float,2>;
using Audio=std::array<Frame,frames>;
constexpr std::array<std::size_t,6> anchors={64,128,256,512,1024,2048};
constexpr std::array<float,6> reference={
    0x1.0000000000000p-3f,
    0x1.fa9a6e0000000p-4f,
    0x1.c59c3c0000000p-4f,
    0x1.460fc80000000p-4f,
    0x1.6f3b060000000p-5f,
    0x1.9aee780000000p-6f,
};
constexpr double oldBaselineErrorNorm=0.011747054981156262;
int checks=0,failures=0;

void check(bool condition,const char* text) {
    ++checks;
    if(!condition){++failures;std::cerr<<"FAIL: "<<text<<'\n';}
}

focus::Parameters parameters() {
    focus::Parameters p;
    p.bypass=false;p.threshold=-36.f;p.auto_gain=false;p.output=0.f;
    p.speed=10.f;p.knee=focus::Knee::Hard;
    p.priority=0.f;p.tilt=0.f;p.mix=100.f;p.priority_freq=1000.f;
    p.priority_type=focus::PriorityType::Bell;p.priority_on_off=false;
    return p;
}

Audio render(focus::Dynamics& core,std::size_t block) {
    std::array<float,frames> left{},right{};
    for(std::size_t i=0;i<frames;++i)left[i]=right[i]=(i&1)?-.125f:.125f;
    const auto p=parameters();
    for(std::size_t at=0;at<frames;at+=block)
        core.process(left.data()+at,right.data()+at,std::min(block,frames-at),p);
    Audio out{};
    for(std::size_t i=0;i<frames;++i)out[i]={left[i],right[i]};
    return out;
}

Audio fresh(std::size_t block) {
    focus::Dynamics core;core.prepare(96000.f);
    check(core.latencySamples()==0,"zero latency before rendering");
    auto out=render(core,block);
    check(core.latencySamples()==0,"zero latency after rendering");
    return out;
}

void verifyAudio(const Audio& audio) {
    for(const auto& frame:audio) {
        check(std::isfinite(frame[0])&&std::isfinite(frame[1]),"finite stereo output");
        check(std::abs(frame[0])<=.99f&&std::abs(frame[1])<=.99f,"output within public ceiling");
        check(std::memcmp(&frame[0],&frame[1],sizeof(float))==0,"identical input retains identical channels");
    }
}

bool identical(const Audio& a,const Audio& b) {
    return std::memcmp(a.data(),b.data(),sizeof(Audio))==0;
}
}

int main() {
    const auto by1=fresh(1),by37=fresh(37),by512=fresh(512);
    verifyAudio(by1);verifyAudio(by37);verifyAudio(by512);
    check(identical(by1,by37),"callback1/37 bit equality");
    check(identical(by1,by512),"callback1/512 bit equality");
    focus::Dynamics resetCore;resetCore.prepare(96000.f);
    const auto prior=render(resetCore,512);verifyAudio(prior);
    resetCore.reset();
    const auto afterReset=render(resetCore,37);verifyAudio(afterReset);
    check(identical(by1,afterReset),"reset repeats fresh stream bit exactly");
    check(resetCore.latencySamples()==0,"zero latency after reset rerender");
    double squared=0.;
    for(std::size_t j=0;j<anchors.size();++j) {
        const double error=double(by1[anchors[j]][0])-double(reference[j]);
        squared+=error*error;
    }
    const double norm=std::sqrt(squared);
    const bool improved=std::isfinite(norm)&&norm<=.97*oldBaselineErrorNorm;
    check(improved,"six fixed measured anchors improve raw error norm by at least3percent");
    std::cout<<std::setprecision(17)
             <<"anchor_error_norm="<<norm<<'\n'
             <<"frozen_old_error_norm="<<oldBaselineErrorNorm<<'\n'
             <<"error_ratio="<<norm/oldBaselineErrorNorm<<'\n'
             <<"incremental_reduction_pass="<<(improved?"true":"false")<<'\n'
             <<"checks="<<checks<<" failures="<<failures<<'\n';
    return failures?1:0;
}
