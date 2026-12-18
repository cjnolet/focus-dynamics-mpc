#include <algorithm>
#include <array>
#include <cmath>
#include <cstddef>
#include <cstdint>
#include <cstring>
#include <limits>
#include <iostream>
#include <vector>
#define private public
#include <focus/dynamics.hpp>
#undef private

int main() {
    using D=focus::Dynamics;
    std::uint64_t failures=0,domain=0,staticChecks=0,unchanged=0,tail=0,state=0;
    std::uint64_t rising=0,falling=0,zero=0,reset=0,blocks=0,onsets=0;
    auto check=[&](bool value){failures+=!value;};
    auto exact=[](double a,double b){return std::memcmp(&a,&b,sizeof(a))==0;};
    for(float a:{1e-7f,.0001f,.001f,.0125f,.125f})
    for(float r:{1e-7f,.0001f,.001f,.0125f})
    for(double old:{0.,1e-140,1e-30,.001,.5,4.,1e100})
    for(double instant:{0.,1e-140,1e-30,.001,.5,4.,1e100}) {
        const double actual=D::updateDetectorEnvelope(old,instant,a,r);
        const double scale=std::max(old,instant);
        const double bound=32.*std::numeric_limits<double>::epsilon()*scale;
        check(std::isfinite(actual)&&actual>=std::min(old,instant)-bound&&actual<=scale+bound);++domain;
        if(instant>old||instant==0.) {
            const double original=old+(instant-old)*double(instant>old?a:r);
            check(exact(actual,original));++unchanged;
        }
        const double fixed=D::updateDetectorEnvelope(old,old,a,r);
        check(exact(fixed,old));++staticChecks;
    }
    for(float r:{1e-7f,.0001f,.001f,.0125f}) {
        double value=.7,original=.7;
        for(int n=0;n<16384;++n) {
            value=D::updateDetectorEnvelope(value,0.,.01f,r);
            original=original+(0.-original)*double(r);
            check(exact(value,original));++tail;
        }
    }
    for(int rate:{8000,44100,48000,88200,96000,192000}) {
        D d;d.prepare(float(rate));
        for(double value:d.energy){check(value==0.);++reset;}
        focus::Parameters p;p.threshold=-42.f;p.auto_gain=false;p.knee=focus::Knee::Hard;
        for(int n=0;n<2048;++n) {
            const float speeds[]={1.f,1.25f,10.f,400.f};p.speed=speeds[n/512];
            d.setDesiredSpeed(p.speed);
            float left=float((n<32?0.:1.)*.7*std::sin(.071*n));
            float right=float((n<32?0.:1.)*.6*std::cos(.037*n));
            const double mid=.5*(double(left)+double(right));
            std::array<double,16> expected{};
            for(std::size_t b=0;b<16;++b) {
                auto filter=d.analysis[b];
                const double instant=std::abs(filter.process(mid))*double(D::detectorScale);
                expected[b]=D::updateDetectorEnvelope(d.energy[b],instant,d.attackCoeff[b],d.releaseCoeff[b]);
                rising+=instant>d.energy[b];falling+=instant<d.energy[b]&&instant>0.;zero+=instant==0.;
            }
            d.process(&left,&right,1,p);
            check(std::isfinite(left)&&std::isfinite(right)&&d.latencySamples()==0);
            for(std::size_t b=0;b<16;++b) {
                check(std::isfinite(d.energy[b])&&d.energy[b]>=0.&&exact(d.energy[b],expected[b]));++state;
            }
        }
        std::vector<float> inputL(1024),inputR(1024),expectedL,expectedR;
        for(int n=0;n<1024;++n){inputL[n]=float(.6*std::sin(.053*n));inputR[n]=float(.4*std::cos(.071*n));}
        for(int block:{1,37,128,512}) {
            d.reset();for(double value:d.energy){check(value==0.);++reset;}
            auto left=inputL,right=inputR;
            for(int at=0;at<1024;at+=block)d.process(left.data()+at,right.data()+at,std::min(block,1024-at),p);
            if(block==1){expectedL=left;expectedR=right;}
            else{check(std::memcmp(left.data(),expectedL.data(),4096)==0&&std::memcmp(right.data(),expectedR.data(),4096)==0);++blocks;}
        }
        for(bool active:{false,true}) {
            d.reset();std::array<float,128> left{},right{};left[17]=.25f;right[17]=-.125f;
            focus::Parameters q;q.threshold=active?-42.f:0.f;q.auto_gain=false;q.knee=focus::Knee::Hard;
            d.process(left.data(),right.data(),128,q);int first=-1;
            for(int n=0;n<128;++n) {
                check(std::isfinite(left[n])&&std::isfinite(right[n]));
                if(first<0&&(left[n]!=0.f||right[n]!=0.f))first=n;
                if(!active)check(left[n]==(n==17?.25f:0.f)&&right[n]==(n==17?-.125f:0.f));
            }
            check(first==17&&d.latencySamples()==0&&D::latencyForSampleRate(float(rate))==0);++onsets;
        }
    }
    check(rising>0&&falling>0&&zero>0);
    std::cout<<"{\"complete\":true,\"all_pass\":"<<(failures?"false":"true")<<",\"failures\":"<<failures
        <<",\"domain_checks\":"<<domain<<",\"static_fixed_points\":"<<staticChecks
        <<",\"unchanged_branch_bitexact_checks\":"<<unchanged<<",\"zero_tail_bitexact_checks\":"<<tail
        <<",\"actual_process_band_state_checks\":"<<state<<",\"rising_branch_samples\":"<<rising
        <<",\"positive_falling_branch_samples\":"<<falling<<",\"zero_branch_samples\":"<<zero
        <<",\"reset_state_checks\":"<<reset<<",\"bitexact_block_comparisons\":"<<blocks
        <<",\"signal_onset_API0_cases\":"<<onsets<<"}\n";
    return failures?1:0;
}
