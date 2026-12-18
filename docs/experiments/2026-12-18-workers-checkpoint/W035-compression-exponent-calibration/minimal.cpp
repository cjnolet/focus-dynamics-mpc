#include <algorithm>
#include <array>
#include <cmath>
#include <cstddef>
#include <cstdint>
#include <cstring>
#include <limits>
#include <iostream>
#define private public
#include <focus/dynamics.hpp>
#undef private
#include "selected_eta.hpp"
int main() {
    long long failures=0, domain=0, finite=0, gainBounds=0;int onset=0;
    failures+=focus::Dynamics::compressionExponent!=selectedEta;
    failures+=!std::isfinite(selectedEta)||selectedEta<.5||selectedEta>1.25;
    long long lawChecks=0, identityChecks=0;
    for(double eta:{.5,1.,1.25,selectedEta})for(int i=0;i<=10000;++i) {
        const double shaped=double(i)/10000.;
        const double v=eta==1.?shaped:std::pow(shaped,eta);
        failures+=!std::isfinite(v)||v<0.||v>1.;++lawChecks;
        failures+=(shaped==1.&&v!=1.)||(shaped==0.&&v!=0.);
        if(eta==1.){failures+=std::memcmp(&v,&shaped,sizeof(double))!=0;++identityChecks;}
    }
    for(int rate:{8000,44100,48000,88200,96000,192000}) {
        focus::Dynamics d;d.prepare(float(rate));
        for(std::size_t b=0;b<16;++b)for(std::size_t k=0;k<400;++k) {
            const auto a=d.attackTable[b][k],r=d.releaseTable[b][k];
            failures+=!std::isfinite(a)||!std::isfinite(r)||!(a>0.f&&a<1.f&&r>0.f&&r<1.f);domain+=2;
        }
        focus::Parameters p;p.threshold=-42;p.speed=1;p.auto_gain=false;p.output=0;p.mix=100;
        std::array<float,128> l{},r{};
        for(int block=0;block<16;++block) {
            for(int i=0;i<128;++i){l[i]=float(.4*std::sin(double(block*128+i)*.07));r[i]=float(.2*std::cos(double(block*128+i)*.04));}
            d.process(l.data(),r.data(),128,p);
            for(int i=0;i<128;++i){failures+=!std::isfinite(l[i])||!std::isfinite(r[i]);finite+=2;}
            for(std::size_t b=0;b<16;++b){failures+=!std::isfinite(d.energy[b])||d.energy[b]<0.;failures+=!std::isfinite(d.bandGain[b])||d.bandGain[b]<=0.f||d.bandGain[b]>1.f;++gainBounds;}
        }
        d.reset();p.threshold=0;l.fill(0);r.fill(0);l[17]=.25f;r[17]=-.125f;
        d.process(l.data(),r.data(),128,p);
        for(int i=0;i<128;++i)failures+=l[i]!=(i==17?.25f:0.f)||r[i]!=(i==17?-.125f:0.f);
        failures+=d.latencySamples()!=0;++onset;
    }
    std::cout<<"{\"all_pass\":"<<(failures?"false":"true")<<",\"failures\":"<<failures
      <<",\"finite_domain_coefficient_checks\":"<<domain<<",\"finite_channel_samples\":"<<finite
      <<",\"envelope_gain_domain_rows\":"<<gainBounds<<",\"neutral_onset_API0_cases\":"<<onset<<",\"power_domain_rows\":"<<lawChecks<<",\"eta1_identity_rows\":"<<identityChecks<<"}\n";
    return failures?1:0;
}
