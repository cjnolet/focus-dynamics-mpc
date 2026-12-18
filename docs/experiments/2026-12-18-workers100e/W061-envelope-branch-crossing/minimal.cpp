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
    using Rule=focus::live::BranchEnvelope;
    std::uint64_t failures=0, domainChecks=0, constantChecks=0, stateChecks=0;
    std::uint64_t resetChecks=0, blockChecks=0, onsetChecks=0;
    double maxConstantError=0.;
    auto check=[&](bool pass){failures+=!pass;};
    for(double ca:{1e-9,1e-6,.001,.01,.125})
    for(double cr:{1e-9,1e-6,.001,.01,.125})
    for(double old:{0.,.001,.5,4.})
    for(double previous:{0.,.001,.5,4.})
    for(double current:{0.,.001,.5,4.}) {
        const double actual=Rule::update(old,previous,current,Rule::make(ca),Rule::make(cr));
        const double bound=std::max({old,previous,current});
        check(std::isfinite(actual) && actual>=-1e-13 && actual<=bound+1e-12);++domainChecks;
        if(previous==current) {
            const double expected=old+(current-old)*(current>=old?ca:cr);
            const double error=std::abs(actual-expected);
            maxConstantError=std::max(maxConstantError,error);
            check(error<=2e-14*std::max(1.,bound));++constantChecks;
        }
    }
    for(int rate:{8000,44100,48000,88200,96000,192000}) {
        focus::Dynamics d;d.prepare(float(rate));
        for(double v:d.detectorPreviousAbs) {check(v==0.);++resetChecks;}
        focus::Parameters p;p.threshold=-42.f;p.auto_gain=false;p.knee=focus::Knee::Hard;
        for(int n=0;n<4096;++n) {
            const float speed[]={1.f,1.25f,10.f,400.f};p.speed=speed[n/1024];
            float left=float((n<64?0.:1.)*.7*std::sin(.071*n));
            float right=float((n<64?0.:1.)*.6*std::cos(.037*n));
            d.process(&left,&right,1,p);
            check(std::isfinite(left)&&std::isfinite(right)&&d.latencySamples()==0);
            for(std::size_t b=0;b<16;++b) {
                check(std::isfinite(d.energy[b])&&d.energy[b]>=-1e-13);
                check(std::isfinite(d.detectorPreviousAbs[b])&&d.detectorPreviousAbs[b]>=0.);
                check(d.attackCoeff[b]>0.f&&d.attackCoeff[b]<1.f&&d.releaseCoeff[b]>0.f&&d.releaseCoeff[b]<1.f);
                check(std::isfinite(d.detectorAttack[b].tau)&&d.detectorAttack[b].tau>0.);
                ++stateChecks;
            }
        }
        std::vector<float> inputLeft(1024),inputRight(1024);
        for(int n=0;n<1024;++n) {inputLeft[n]=float(.6*std::sin(.053*n));inputRight[n]=float(.4*std::cos(.071*n));}
        std::vector<float> expectedLeft,expectedRight;
        for(int block:{1,37,128}) {
            d.reset();
            for(std::size_t b=0;b<16;++b) {check(d.energy[b]==0.&&d.detectorPreviousAbs[b]==0.);++resetChecks;}
            auto left=inputLeft,right=inputRight;
            for(int at=0;at<1024;at+=block)d.process(left.data()+at,right.data()+at,std::min(block,1024-at),p);
            if(block==1) {expectedLeft=left;expectedRight=right;}
            else {check(std::memcmp(left.data(),expectedLeft.data(),4096)==0&&std::memcmp(right.data(),expectedRight.data(),4096)==0);++blockChecks;}
        }
        for(bool active:{false,true}) {
            d.reset();std::array<float,128> left{},right{};left[17]=.25f;right[17]=-.125f;
            focus::Parameters q;q.threshold=active?-42.f:0.f;q.auto_gain=false;q.knee=focus::Knee::Hard;
            d.process(left.data(),right.data(),128,q);
            int first=-1;
            for(int n=0;n<128;++n) {
                check(std::isfinite(left[n])&&std::isfinite(right[n]));
                if(first<0&&(left[n]!=0.f||right[n]!=0.f))first=n;
                if(!active)check(left[n]==(n==17?.25f:0.f)&&right[n]==(n==17?-.125f:0.f));
            }
            check(first==17&&d.latencySamples()==0&&focus::Dynamics::latencyForSampleRate(float(rate))==0);++onsetChecks;
        }
    }
    std::cout.precision(17);
    std::cout<<"{\"complete\":true,\"all_pass\":"<<(failures?"false":"true")<<",\"failures\":"<<failures
        <<",\"domain_checks\":"<<domainChecks<<",\"constant_forcing_checks\":"<<constantChecks
        <<",\"max_constant_error\":"<<maxConstantError<<",\"dynamic_band_state_checks\":"<<stateChecks
        <<",\"reset_state_checks\":"<<resetChecks<<",\"bitexact_block_comparisons\":"<<blockChecks
        <<",\"signal_onset_API0_cases\":"<<onsetChecks<<"}\n";
    return failures?1:0;
}
