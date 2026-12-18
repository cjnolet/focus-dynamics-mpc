#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>
#include <cstring>
#include <iostream>
#include <vector>
extern "C" {
void* focus_core_new(float);
void focus_core_free(void*);
int focus_core_latency(void*);
void focus_core_reset(void*);
void focus_core_process(void*, float*, float*, std::size_t, const float*);
}
namespace {
int failures=0;
std::uint64_t checks=0, nonlinearWitnesses=0, apiReadbacks=0;
double maxError=0.;
double ceiling(double value) {return std::max(-.99, std::min(.99, value));}
// Independently evaluate the documented float lookup construction, not core state.
double target(float db) {
    if(db==0.f)return 1.;
    const double at=(double(db)+120.)*200.;
    const auto index=std::size_t(at);
    const float lo=float(std::pow(10.,(-120.+.005*double(index))/20.));
    const float hi=float(std::pow(10.,(-120.+.005*double(index+1))/20.));
    return float(double(lo)+(at-double(index))*(double(hi)-double(lo)));
}
struct Segment {int count;bool bypass;float output,mix;};
std::vector<Segment> program(bool initialBypass) {
    return {{409,initialBypass,24,100},{1237,false,18,63},
        {177,true,-12,14},{981,true,24,91},{359,false,-8,37},
        {503,true,4,0},{901,false,-20,100},{165,true,-30,100}};
}
std::array<std::vector<float>,2> input(int frames) {
    std::array<std::vector<float>,2> x;
    for(auto& c:x)c.resize(frames);
    for(int i=0;i<frames;++i) {
        // Exact antiphase keeps MID detector input zero, so wet=input even
        // for over-ceiling values. This independently isolates scalar routing.
        x[0][i]=float(1.3*std::sin(.017*double(i))+.11*std::cos(.037*double(i)));
        x[1][i]=-x[0][i];
    }
    return x;
}
std::array<std::vector<float>,2> expected(int rate,const std::vector<Segment>& segments,
        const std::array<std::vector<float>,2>& x) {
    auto result=x;
    const double alpha=1.-std::exp(-1./(double(rate)*.020));
    double g=1.,m=segments.front().bypass?0.:1.,held=1.;
    int at=0;
    for(const auto& s:segments) {
        if(!s.bypass)held=target(s.output);
        for(int i=0;i<s.count;++i,++at) {
            g+=(held-g)*alpha;
            m+=((s.bypass?0.:double(s.mix)*.01)-m)*alpha;
            for(int c=0;c<2;++c) {
                const double dry=x[c][at];
                const double first=ceiling(dry+m*(g*dry-dry));
                const double value=s.bypass?ceiling(dry+m*(first-dry)):first;
                result[c][at]=float(value);
                if(s.bypass && std::abs(value-ceiling(dry+m*m*(g*dry-dry)))>1e-3)++nonlinearWitnesses;
            }
        }
    }
    return result;
}
std::array<std::vector<float>,2> render(void* core,int block,const std::vector<Segment>& segments,
        const std::array<std::vector<float>,2>& x) {
    auto y=x;
    int at=0;
    for(const auto& s:segments) {
        const float values[12]={float(s.bypass),0,0,s.output,10,0,0,0,s.mix,1000,0,0};
        for(int offset=0;offset<s.count;) {
            const auto n=std::min(block,s.count-offset);
            ++apiReadbacks;if(focus_core_latency(core)!=0)++failures;
            focus_core_process(core,y[0].data()+at,y[1].data()+at,std::size_t(n),values);
            ++apiReadbacks;if(focus_core_latency(core)!=0)++failures;
            offset+=n;at+=n;
        }
    }
    return y;
}
}
int main() {
    for(int rate:{44100,48000,96000,192000})for(bool initialBypass:{false,true}) {
        const auto segments=program(initialBypass);
        int frames=0;for(const auto& s:segments)frames+=s.count;
        const auto x=input(frames),reference=expected(rate,segments,x);
        std::array<std::vector<float>,2> prior;
        for(int block:{128,1,37}) {
            void* core=focus_core_new(float(rate));
            if(!core)return 2;
            const auto y=render(core,block,segments,x);
            for(int c=0;c<2;++c)for(int i=0;i<frames;++i) {
                const double error=std::abs(double(y[c][i])-reference[c][i]);
                maxError=std::max(maxError,error);++checks;
                if(!std::isfinite(y[c][i])||error>1e-6)++failures;
            }
            if(block==128)prior=y;
            else for(int c=0;c<2;++c) {
                ++checks;if(std::memcmp(y[c].data(),prior[c].data(),frames*sizeof(float)))++failures;
            }
            focus_core_reset(core);
            const auto reset=render(core,block,segments,x);
            for(int c=0;c<2;++c) {
                ++checks;if(std::memcmp(reset[c].data(),y[c].data(),frames*sizeof(float)))++failures;
            }
            focus_core_free(core);
        }
    }
    if(nonlinearWitnesses==0)++failures;
    std::cout<<"{\"checks\":"<<checks<<",\"failures\":"<<failures
        <<",\"max_formula_error\":"<<maxError<<",\"nonlinear_witnesses\":"<<nonlinearWitnesses
        <<",\"api_zero_latency_readbacks\":"<<apiReadbacks<<"}\n";
    return failures?1:0;
}
