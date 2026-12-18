#include <algorithm>
#include <array>
#include <cmath>
#include <complex>
#include <cstddef>
#include <cstdint>
#include <cstring>
#include <iostream>
#include <limits>
#include <vector>
#define private public
#include <focus/dynamics.hpp>
#undef private

static bool same(float a,float b) {return std::memcmp(&a,&b,4)==0;}
static std::size_t selected(float v) {
    const double n=double(float(std::log(double(v))/std::log(400.)));
    return std::size_t(std::clamp(std::floor(std::exp(n*std::log(400.))+.5),1.,400.))-1;
}
int main() {
    constexpr double delta=W092_DELTA;
    std::uint64_t fail=0,coeff=0,domain=0,cache=0,reset=0,recurrence=0,block=0,onset=0,neutral=0;
    double maxRecurrence=0.;
    std::cout.precision(17);
    std::cout<<"{\"delta\":"<<delta<<",\"sparse\":[";
    bool first=true;
    for(int rate:{8000,44100,48000,88200,96000,192000}) {
        focus::Dynamics d;d.prepare(float(rate));
        std::vector<float> values;
        for(int k=1;k<=400;++k)values.push_back(float(k));
        for(int k=1;k<400;++k) {
            float h=float(k)+.5f;
            values.push_back(std::nextafter(h,0.f));values.push_back(h);values.push_back(std::nextafter(h,400.f));
        }
        for(float v:values) {
            d.setDesiredSpeed(v);
            const auto q=selected(v);
            const float at=v-1.f;const auto i=std::size_t(at),next=std::min(std::size_t(399),i+1);
            const float t=at-float(i);
            for(std::size_t b=0;b<d.bands;++b) {
                const float expected=delta<0 ? d.attackTable[b][i]+t*(d.attackTable[b][next]-d.attackTable[b][i]) :
                    (delta==0 ? d.attackTable[b][q] : float(1.-std::exp(-1./(double(rate)*(double(q+1)+delta)*.001*double(d.timeFactor[b])))));
                const float release=d.releaseTable[b][i]+t*(d.releaseTable[b][next]-d.releaseTable[b][i]);
                fail+=!same(expected,d.attackCoeff[b]);fail+=!same(release,d.releaseCoeff[b]);coeff+=2;
                fail+=!(std::isfinite(d.attackCoeff[b])&&d.attackCoeff[b]>0.f&&d.attackCoeff[b]<1.f);
                fail+=!(std::isfinite(d.releaseCoeff[b])&&d.releaseCoeff[b]>0.f&&d.releaseCoeff[b]<1.f);domain+=2;
            }
            const auto a=d.attackCoeff,r=d.releaseCoeff;
            d.setDesiredSpeed(v);fail+=d.attackCoeff!=a||d.releaseCoeff!=r||!same(d.desiredSpeed,v);++cache;
        }
        for(float v:{1.f,1.5f,3.501f,25.f,400.f}) {
            d.setDesiredSpeed(v);const auto a=d.attackCoeff,r=d.releaseCoeff;
            d.reset();fail+=d.desiredSpeed!=-1.f;
            d.setDesiredSpeed(v);fail+=d.attackCoeff!=a||d.releaseCoeff!=r;++reset;
            for(std::size_t b:{std::size_t(0),std::size_t(7),std::size_t(15)}) {
                if(!first)std::cout<<",";first=false;
                std::cout<<"{\"rate\":"<<rate<<",\"speed\":"<<v<<",\"q\":"<<selected(v)+1
                    <<",\"band\":"<<b<<",\"factor\":"<<d.timeFactor[b]<<",\"coefficient\":"<<d.attackCoeff[b]<<"}";
                for(float c:{d.attackCoeff[b],d.releaseCoeff[b]}) {
                    double state=0.;
                    for(int n=1;n<=2048;++n) {
                        state+=(1.-state)*double(c);
                        const double exact=1.-std::pow(1.-double(c),n);
                        const double error=std::abs(state-exact);
                        maxRecurrence=std::max(maxRecurrence,error);
                        fail+=error>32.*std::numeric_limits<double>::epsilon()*double(n+1);++recurrence;
                    }
                }
            }
        }
    }
    for(int rate:{44100,48000,96000})for(float speed:{1.5f,10.f,400.f})for(int mode=0;mode<3;++mode) {
        constexpr std::size_t n=2048;
        std::vector<float> l(n),r(n);
        for(std::size_t i=17;i<n;++i){l[i]=float(.12*std::cos(.11*double(i-17)));r[i]=float(.08*std::cos(.071*double(i-17)));}
        focus::Parameters p;p.speed=speed;p.priority_on_off=false;p.auto_gain=false;
        p.threshold=mode==0?0.f:-36.f;p.bypass=mode==2;
        focus::Dynamics a,b;a.prepare(float(rate));b.prepare(float(rate));
        auto al=l,ar=r,bl=l,br=r;
        a.process(al.data(),ar.data(),n,p);
        std::size_t at=0,j=0;const std::size_t parts[]={1,37,128,19};
        while(at<n){const auto count=std::min(parts[j++%4],n-at);b.process(bl.data()+at,br.data()+at,count,p);at+=count;}
        fail+=al!=bl||ar!=br;++block;
        a.reset();auto cl=l,cr=r;a.process(cl.data(),cr.data(),n,p);fail+=al!=cl||ar!=cr;++reset;
        std::size_t found=n;for(std::size_t i=0;i<n;++i)if(al[i]!=0.f||ar[i]!=0.f){found=i;break;}
        fail+=found!=17||a.latencySamples()!=0;++onset;
        if(mode!=1){fail+=al!=l||ar!=r;++neutral;}
        for(float x:al)fail+=!std::isfinite(x);
        for(float x:ar)fail+=!std::isfinite(x);
    }
    std::cout<<"],\"failures\":"<<fail<<",\"coefficient_checks\":"<<coeff<<",\"domain_checks\":"<<domain
        <<",\"cache_checks\":"<<cache<<",\"reset_checks\":"<<reset<<",\"recurrence_checks\":"<<recurrence
        <<",\"maximum_recurrence_error\":"<<maxRecurrence<<",\"block_checks\":"<<block
        <<",\"onset_API0_checks\":"<<onset<<",\"neutral_checks\":"<<neutral<<",\"all_pass\":"<<(fail?"false":"true")<<"}\n";
    return fail?1:0;
}
