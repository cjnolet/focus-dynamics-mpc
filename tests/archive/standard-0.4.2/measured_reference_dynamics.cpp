#include <focus/dynamics.hpp>
#include <algorithm>
#include <array>
#include <cmath>
#include <cstddef>
#include <cstdio>
#include <vector>

// Sparse whole-audio observations measured from installed IDX through its public
// VST3 interface. Inputs are procedural; expected values contain no audio/IRs.
// Provenance: docs/measurements/2026-12-15-measured-dynamics-observations.json,
// 2026-12-15-measured-neutral-observations.json and 2026-12-16-lowband-observations.json.
// These tolerances protect the observed dynamics structure while allowing the
// documented residual filter-shape error. Passing is not a sonic-identity claim.
namespace {
constexpr int rate=48000, prefix=rate/2;
constexpr double pi=3.1415926535897932384626433832795;
constexpr double sidePeak=.0625;
int failures=0, checks=0;
struct Stereo { std::vector<float> left,right; };
struct GainStats { double mean, modulation2f; };

double amplitude(int scenario,int i) {
    const double t=double(i)/rate;
    if(scenario==0)return t<1.?.003:(t<5.?.5:.0625);
    return t<1.?.003:(t<2.?.375:(t<2.7?.125:(t<3.7?.5:.003)));
}
Stereo render(int scenario,double frequency,float speed,bool cosineSide) {
    const int frames=(scenario==0?6:4)*rate;
    focus::Dynamics dsp;dsp.prepare(float(rate));
    focus::Parameters p;p.threshold=-24.f;p.auto_gain=false;p.output=0.f;
    p.speed=speed;p.knee=focus::Knee::Hard;p.priority_on_off=false;
    p.priority=0.f;p.tilt=0.f;p.mix=100.f;
    const int latency=dsp.latencySamples();
    Stereo audio{std::vector<float>(prefix+frames+latency),std::vector<float>(prefix+frames+latency)};
    for(int i=0;i<frames;++i) {
        const double angle=2*pi*frequency*double(i)/rate;
        const float pump=float(amplitude(scenario,i)*std::sin(angle));
        const float probe=float(sidePeak*std::sin(angle+(cosineSide?pi/2:0.)));
        audio.left[std::size_t(prefix+i)]=pump+probe;
        audio.right[std::size_t(prefix+i)]=pump-probe;
    }
    for(std::size_t pos=0;pos<audio.left.size();) {
        const auto count=std::min<std::size_t>(37,audio.left.size()-pos);
        dsp.process(audio.left.data()+pos,audio.right.data()+pos,count,p);pos+=count;
    }
    Stereo result{std::vector<float>(frames),std::vector<float>(frames)};
    for(int i=0;i<frames;++i) {
        result.left[std::size_t(i)]=audio.left[std::size_t(prefix+latency+i)];
        result.right[std::size_t(i)]=audio.right[std::size_t(prefix+latency+i)];
    }
    return result;
}
GainStats statistics(const Stereo& sine,const Stereo& cosine,double frequency,
                     double begin,double end) {
    const auto first=std::size_t(std::llround(begin*rate));
    const auto last=std::size_t(std::llround(end*rate));
    double sum=0.,real=0.,imag=0.;
    for(std::size_t i=first;i<last;++i) {
        const double angle=2*pi*frequency*double(i)/rate;
        const double ys=.5*(double(sine.left[i])-double(sine.right[i]));
        const double yc=.5*(double(cosine.left[i])-double(cosine.right[i]));
        const double gain=(yc*std::cos(angle)+ys*std::sin(angle))/sidePeak;
        sum+=gain;
    }
    const double mean=sum/double(last-first);
    for(std::size_t i=first;i<last;++i) {
        const double angle=2*pi*frequency*double(i)/rate;
        const double ys=.5*(double(sine.left[i])-double(sine.right[i]));
        const double yc=.5*(double(cosine.left[i])-double(cosine.right[i]));
        const double gain=(yc*std::cos(angle)+ys*std::sin(angle))/sidePeak;
        real+=(gain-mean)*std::cos(2*angle);
        imag-=(gain-mean)*std::sin(2*angle);
    }
    return {mean,std::hypot(real,imag)/double(last-first)};
}
void measured(const char* name,double actual,double observation,double tolerance) {
    ++checks;const double error=std::abs(actual-observation);
    if(!std::isfinite(actual)||error>tolerance)++failures;
    std::printf("%s: observed %.12g, actual %.12g, error %.6g, tolerance %.6g%s\n",
                name,observation,actual,error,tolerance,error<=tolerance?"":" FAIL");
}
void hardChecks() {
    const auto s1=render(0,1200.,1.f,false),c1=render(0,1200.,1.f,true);
    const auto steady1=statistics(s1,c1,1200.,3.,4.);
    measured("1200 Hard Speed1 steady gain",steady1.mean,.194239763,.002);
    measured("1200 Hard Speed1 steady 2f component",steady1.modulation2f,.000466881,.000025);
    measured("1200 Hard Speed1 release gain",statistics(s1,c1,1200.,5.01,5.02).mean,.551613137,.002);

    const auto s10=render(0,1200.,10.f,false),c10=render(0,1200.,10.f,true);
    const auto steady10=statistics(s10,c10,1200.,3.,4.);
    measured("1200 Hard Speed10 steady gain",steady10.mean,.224150245,.002);
    measured("1200 Hard Speed10 steady 2f component",steady10.modulation2f,.000225273,.000020);
    measured("1200 Hard Speed10 attack gain",statistics(s10,c10,1200.,1.005,1.01).mean,.425223693,.002);
    measured("1200 Hard Speed10 release gain",statistics(s10,c10,1200.,5.02,5.03).mean,.527802717,.002);

    const auto s5=render(1,6173.,5.f,false),c5=render(1,6173.,5.f,true);
    const auto steady5=statistics(s5,c5,6173.,3.25,3.65);
    measured("6173 Hard Speed5 steady gain",steady5.mean,.236317401,.0025);
    measured("6173 Hard Speed5 steady 2f component",steady5.modulation2f,.000096627,.000015);
    measured("6173 Hard Speed5 attack gain",statistics(s5,c5,6173.,1.003,1.007).mean,.481041771,.0025);
    measured("6173 Hard Speed5 release gain",statistics(s5,c5,6173.,3.705,3.71).mean,.431146758,.0025);
    measured("6173 Hard Speed5 recovered neutral gain",statistics(s5,c5,6173.,3.72,3.73).mean,1.,.0025);
}
void softCheck() {
    constexpr int frames=17*rate;
    focus::Dynamics dsp;dsp.prepare(float(rate));
    focus::Parameters p;p.threshold=-24.f;p.auto_gain=false;p.output=0.f;
    p.speed=400.f;p.knee=focus::Knee::Soft;p.priority_on_off=false;
    p.priority=0.f;p.tilt=0.f;p.mix=100.f;
    const int latency=dsp.latencySamples();
    Stereo audio{std::vector<float>(prefix+frames+latency),std::vector<float>(prefix+frames+latency)};
    for(int i=0;i<frames;++i)audio.left[std::size_t(prefix+i)]=audio.right[std::size_t(prefix+i)]=float(.25*std::sin(2*pi*1000.*double(i)/rate));
    for(std::size_t pos=0;pos<audio.left.size();) {
        const auto count=std::min<std::size_t>(37,audio.left.size()-pos);
        dsp.process(audio.left.data()+pos,audio.right.data()+pos,count,p);pos+=count;
    }
    double yr=0.,yi=0.,xr=0.,xi=0.;
    for(int i=16*rate;i<int(16.4*rate);++i) {
        const double angle=2*pi*1000.*double(i)/rate;
        const double y=.5*(double(audio.left[std::size_t(prefix+latency+i)])+double(audio.right[std::size_t(prefix+latency+i)]));
        const double x=double(float(.25*std::sin(angle)));
        yr+=y*std::cos(angle);yi-=y*std::sin(angle);xr+=x*std::cos(angle);xi-=x*std::sin(angle);
    }
    measured("1000 Soft Speed400 steady MID gain",std::hypot(yr,yi)/std::hypot(xr,xi),.405926727,.0035);
}
void lowBandChecks() {
    // Independent IDX level-ladder observations at three rates. The 30 Hz
    // gain slope agrees with 0.4, while its filter response misses these means.
    struct Observation {int sampleRate;double gain;};
    constexpr std::array<Observation,3> observations{{
        {44100,.161162938798326}, {48000,.1539474622142749},
        {96000,.1539269490338722}
    }};
    for(const auto& observation:observations) {
        const int sampleRate=observation.sampleRate, pre=sampleRate/2;
        const int frames=3*sampleRate/2;
        std::array<Stereo,2> output;
        for(int quadrature=0;quadrature<2;++quadrature) {
            focus::Dynamics dsp;dsp.prepare(float(sampleRate));
            focus::Parameters p;p.threshold=-24.f;p.auto_gain=false;
            p.speed=10.f;p.knee=focus::Knee::Hard;p.priority_on_off=false;
            const int delay=dsp.latencySamples();
            Stereo audio{std::vector<float>(pre+frames+delay),std::vector<float>(pre+frames+delay)};
            for(int i=0;i<frames;++i) {
                const double angle=2*pi*30.*double(i)/sampleRate;
                const double pump=.5*std::sin(angle);
                const double probe=.03125*std::sin(angle+(quadrature?pi/2:0.));
                audio.left[std::size_t(pre+i)]=float(pump+probe);
                audio.right[std::size_t(pre+i)]=float(pump-probe);
            }
            for(std::size_t at=0;at<audio.left.size();) {
                const auto count=std::min<std::size_t>(37,audio.left.size()-at);
                dsp.process(audio.left.data()+at,audio.right.data()+at,count,p);at+=count;
            }
            output[std::size_t(quadrature)]={std::vector<float>(frames),std::vector<float>(frames)};
            for(int i=0;i<frames;++i) {
                output[std::size_t(quadrature)].left[std::size_t(i)]=audio.left[std::size_t(pre+delay+i)];
                output[std::size_t(quadrature)].right[std::size_t(i)]=audio.right[std::size_t(pre+delay+i)];
            }
        }
        double sum=0.;
        for(int i=sampleRate;i<sampleRate+sampleRate/4;++i) {
            const double angle=2*pi*30.*double(i)/sampleRate;
            const double ys=.5*(double(output[0].left[std::size_t(i)])-double(output[0].right[std::size_t(i)]));
            const double yc=.5*(double(output[1].left[std::size_t(i)])-double(output[1].right[std::size_t(i)]));
            sum+=(ys*std::sin(angle)+yc*std::cos(angle))/.03125;
        }
        char label[80];std::snprintf(label,sizeof(label),"30 Hz Hard Speed10 observed gain at %d Hz",sampleRate);
        measured(label,sum/double(sampleRate/4),observation.gain,.00025);
    }
}
void neutralReturnCheck() {
    // A separately captured raw Threshold -24 -> 0 -> -24 sequence.
    // No prefix/flush; event samples and only declared latency are preserved.
    constexpr int frames=100000, zeroEvent=36013, backEvent=96030;
    focus::Dynamics dsp;dsp.prepare(float(rate));
    focus::Parameters p;p.threshold=-24.f;p.auto_gain=false;p.output=0.f;
    p.speed=10.f;p.knee=focus::Knee::Soft;p.priority_on_off=false;
    p.priority=0.f;p.tilt=0.f;p.mix=100.f;
    Stereo audio{std::vector<float>(frames),std::vector<float>(frames)};
    for(int i=0;i<frames;++i) {
        const double mono=.38*std::sin(2*pi*1200.*double(i)/rate+.17);
        audio.left[std::size_t(i)]=float(mono);
        audio.right[std::size_t(i)]=float(.95*mono);
    }
    for(int start=0;start<frames;) {
        p.threshold=start<zeroEvent?-24.f:(start<backEvent?0.f:-24.f);
        const int boundary=start<zeroEvent?zeroEvent:(start<backEvent?backEvent:frames);
        const int count=std::min(37,boundary-start);
        dsp.process(audio.left.data()+start,audio.right.data()+start,std::size_t(count),p);
        start+=count;
    }
    const int latency=dsp.latencySamples();
    auto projection=[&](int begin,int end) {
        double yr=0.,yi=0.,xr=0.,xi=0.;
        for(int i=begin;i<end;++i) {
            const double angle=2*pi*1200.*double(i)/rate;
            const double delayed=.975*.38*std::sin(2*pi*1200.*double(i-latency)/rate+.17);
            const double y=.5*(double(audio.left[std::size_t(i)])+double(audio.right[std::size_t(i)]));
            yr+=y*std::cos(angle);yi-=y*std::sin(angle);
            xr+=delayed*std::cos(angle);xi-=delayed*std::sin(angle);
        }
        return std::hypot(yr,yi)/std::hypot(xr,xi);
    };
    // Captures contain noise SD .001; this pure procedural guard omits noise.
    // Absolute gain tolerance .003 covers that difference and filter residual.
    measured("Soft zero return100ms measured gain",projection(40813,41053),.9513747351172006,.003);
    measured("Soft zero return200ms measured gain",projection(45613,46093),.999685552725118,.003);
    measured("Soft zero back-to-active10ms measured gain",projection(96510,96750),.40963538583031983,.003);
}
}
int main() {
    hardChecks();softCheck();neutralReturnCheck();lowBandChecks();
    if(failures){std::fprintf(stderr,"%d / %d measured IDX observations failed\n",failures,checks);return 1;}
    std::printf("All %d sparse measured IDX dynamics observations passed\n",checks);return 0;
}
