#include <focus/dynamics.hpp>
#include <algorithm>
#include <cmath>
#include <cstdio>
#include <vector>

// Four sparse scalar observations from installed IDX public-interface processing.
// Two additional Mix0 property guards extend measured tonal dry transparency
// to a constant probe; their expected DC means were not captured from IDX.
// No captured waveform/IR data. The plateau observations were captured only
// after freezing the two-stage routing and native-block-end Mix predictions.
namespace {
int failures=0,checks=0;
void checked(const char* basis,const char* label,double actual,double expected,double tolerance) {
    ++checks;const double error=std::abs(actual-expected);
    const bool pass=std::isfinite(actual)&&error<=tolerance;
    if(!pass)++failures;
    std::printf("%s %s %.12g actual %.12g error %.8g tolerance %.8g%s\n",label,basis,expected,actual,error,tolerance,pass?"":" FAIL");
}
void observed(const char* label,double actual,double expected,double tolerance) {
    checked("observed",label,actual,expected,tolerance);
}
void property(const char* label,double actual,double expected,double tolerance) {
    checked("expected dry-identity invariant",label,actual,expected,tolerance);
}
focus::Parameters parameters(float mix,float output) {
    focus::Parameters p;p.threshold=0.f;p.auto_gain=false;p.output=output;
    p.speed=10.f;p.knee=focus::Knee::Hard;p.priority_on_off=false;p.mix=mix;
    return p;
}
void process(focus::Dynamics& dsp,std::vector<float>& l,std::vector<float>& r,int first,int last,const focus::Parameters& p) {
    for(int i=first;i<last;i+=37)dsp.process(l.data()+i,r.data()+i,std::size_t(std::min(37,last-i)),p);
}
double mean(const std::vector<float>& values,int first,int last) {
    double result=0.;for(int i=first;i<last;++i)result+=values[std::size_t(i)];
    return result/double(last-first);
}
}
int main() {
    for(int rate:{48000,96000}) {
        focus::Dynamics dsp;dsp.prepare(float(rate));
        std::vector<float> l(std::size_t(rate),.25f),r(std::size_t(rate),.2f);
        process(dsp,l,r,0,rate,parameters(75.f,24.f));
        observed("Mix75 Out24 steady left",mean(l,rate-rate/10,rate),rate==48000?1.4999594688415527:1.4999616146087646,.00002);

        dsp.reset();l.assign(std::size_t(rate),1.25f);r.assign(std::size_t(rate),-1.f);
        process(dsp,l,r,0,rate,parameters(0.f,24.f));
        property("Mix0 over-unity dry left",mean(l,rate-rate/10,rate),1.25,.000001);

        dsp.reset();const int event=int(.63*rate)+29,block=rate==48000?128:256;
        const int first=((event+block-1)/block)*block,last=first+block/2;
        l.assign(std::size_t(last),.34f);r.assign(std::size_t(last),-.26f);
        process(dsp,l,r,0,event,parameters(50.f,21.f));
        process(dsp,l,r,event,last,parameters(15.f,21.f));
        observed("Mix50-to15 first native-block plateau",mean(l,first,last),rate==48000?1.580564621835947:1.5805666455999017,.00002);
    }
    std::printf("%d of %d routing checks failed (4 observations, 2 derived properties)\n",failures,checks);
    return failures?1:0;
}
