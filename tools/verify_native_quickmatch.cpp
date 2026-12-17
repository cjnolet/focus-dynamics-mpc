// Audit actual FOCUS native Quick Match. Exit success guards controls and
// normal full-wet cases; partial-Mix/limiting goal failures are retained in JSON.
#include "mpc_vst2_abi.h"
#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>
#include <cstring>
#include <dlfcn.h>
#include <iomanip>
#include <iostream>
#include <stdexcept>
#include <string>
#include <vector>

namespace {
double hostRate=48000.;
int expectedVersion=502;
int automateCalls=0,displayCalls=0;
VstIntPtr host(AEffect*,VstInt32 op,VstInt32,VstIntPtr,void* ptr,float) {
    switch(op) {
    case audioMasterVersion:return 2400;
    case audioMasterCurrentId:return 0x46517367;
    case audioMasterGetSampleRate:return VstIntPtr(hostRate);
    case audioMasterGetBlockSize:return 128;
    case audioMasterGetVendorString:case audioMasterGetProductString:
        if(ptr)std::strcpy(static_cast<char*>(ptr),"FOCUS QuickMatch audit");return 1;
    case audioMasterIOChanged:return 1;
    case audioMasterUpdateDisplay:++displayCalls;return 1;
    case audioMasterAutomate:++automateCalls;return 1;
    default:return 0;
    }
}
void require(bool ok,const std::string& message) {if(!ok)throw std::runtime_error(message);}
VstIntPtr call(AEffect* e,int op,int index=0,VstIntPtr value=0,void* ptr=nullptr,float opt=0.f) {
    return e->dispatcher(e,op,index,value,ptr,opt);
}
std::string quote(const std::string& value) {
    std::string result="\"";for(char c:value){if(c=='"'||c=='\\')result+='\\';if(c=='\n')result+="\\n";else result+=c;}return result+'"';
}
constexpr int countParams=13;
const std::array<std::string,countParams> ids={"output","threshold","auto_gain","speed","knee","priority","tilt","mix","priority_freq","priority_type","priority_on_off","bypass","quick_match"};
struct State {std::vector<std::uint8_t> bytes;std::array<float,countParams> plain{},normalized{};};
State state(AEffect* e) {
    void* data=nullptr;const auto size=call(e,effGetChunk,0,0,&data);
    require(data&&size>0,"No actual native state chunk");
    State s;s.bytes.assign(static_cast<std::uint8_t*>(data),static_cast<std::uint8_t*>(data)+size);
    std::size_t offset=0;
    auto u32=[&](){require(offset+4<=s.bytes.size(),"Truncated state");std::uint32_t v=0;for(int j=0;j<4;++j)v|=std::uint32_t(s.bytes[offset++])<<(8*j);return v;};
    auto f32=[&](){auto bits=u32();float value;std::memcpy(&value,&bits,4);return value;};
    require(size>=12&&std::memcmp(data,"MPCP",4)==0,"Wrong state magic");offset=4;
    require(u32()==2&&u32()==13,"Wrong state version/count");
    for(int i=0;i<countParams;++i) {
        require(offset<s.bytes.size(),"Missing state ID");const auto length=s.bytes[offset++];
        require(offset+length<=s.bytes.size(),"Truncated state ID");
        std::string id(reinterpret_cast<const char*>(s.bytes.data()+offset),length);offset+=length;
        require(id==ids[i],"Native parameter ID/order changed");s.plain[i]=f32();s.normalized[i]=f32();
        require(std::isfinite(s.plain[i])&&std::isfinite(s.normalized[i]),"Non-finite state");
        require(s.normalized[i]==e->getParameter(e,i),"State/getParameter mismatch");
    }
    require(u32()==0&&offset==s.bytes.size(),"Unexpected extra state");return s;
}
float normalized(int i,float v) {
    switch(i) {
    case 0:return (v+30.f)/54.f;case 1:return (v+48.f)/48.f;
    case 2:case 4:case 10:case 11:case 12:return v;
    case 3:return std::log(v)/std::log(400.f);
    case 5:return (v+18.f)/36.f;case 6:return (v+12.f)/24.f;case 7:return v/100.f;
    case 8:return std::log(v/20.f)/std::log(1000.f);case 9:return v/2.f;default:throw std::runtime_error("Unknown parameter");
    }
}
void set(AEffect* e,int i,float plain) {
    const float value=std::clamp(normalized(i,plain),0.f,1.f);e->setParameter(e,i,value);
    require(e->getParameter(e,i)==value,"Native normalized set/get mismatch");
}
using Entry=AEffect*(*)(audioMasterCallback);
struct Plugin {
    AEffect* e=nullptr;
    Plugin(Entry entry,int rate) {
        hostRate=rate;e=entry(&host);require(e&&e->magic==kEffectMagic&&e->processReplacing,"Bad actual AEffect");
        require(e->uniqueID==0x46517367&&e->version==expectedVersion,"Wrong native UID/version");
        require(e->numParams==13&&e->numPrograms==4&&e->numInputs==2&&e->numOutputs==2,"Native inventory changed");
        call(e,effSetSampleRate,0,0,nullptr,float(rate));call(e,effSetBlockSize,0,128);call(e,effOpen);
        call(e,effSetSampleRate,0,0,nullptr,float(rate));call(e,effSetBlockSize,0,128);call(e,effSetProgram,0,0);
        require(call(e,effCanBeAutomated,12)==0,"Momentary QuickMatch became automatable");
    }
    void resume() {call(e,effMainsChanged,0,1);const auto value=e->getParameter(e,0);e->setParameter(e,0,value<.5f?1.f:0.f);e->setParameter(e,0,value);call(e,effStartProcess);}
    ~Plugin(){if(e){call(e,effStopProcess);call(e,effMainsChanged,0,0);call(e,effClose);}}
};
struct Meter {
    // 0.4.2 used float meter state; the zero-latency core uses double state.
    // Trace each version from actual ABI audio, independently of core internals.
    float input32=0.f,output32=0.f,coefficient32=0.f;
    double input64=0.,output64=0.,coefficient64=0.;
    bool legacy=expectedVersion<500;
    explicit Meter(int rate):coefficient32(1.f-std::exp(-1.f/(float(rate)*.3f))),
        coefficient64(1.-std::exp(-1./(double(rate)*.3))){}
    void update(float l,float r,float y,float z) {
        if(legacy) {
            input32+=coefficient32*(.5f*(l*l+r*r)-input32);
            output32+=coefficient32*(.5f*(y*y+z*z)-output32);
        } else {
            input64+=coefficient64*(.5*(double(l)*l+double(r)*r)-input64);
            output64+=coefficient64*(.5*(double(y)*y+double(z)*z)-output64);
        }
    }
    double input() const {return legacy?double(input32):input64;}
    double output() const {return legacy?double(output32):output64;}
    double outputMinusInputDb() const {return 10.*std::log10(output()/input());}
    float expectedOutput(float previous) const {
        const float ratio=legacy?input32/output32:float(input64/output64);
        return input()>1e-12&&output()>1e-12?std::clamp(previous+10.f*std::log10(ratio),-30.f,24.f):previous;
    }
};
struct Window {
    double input2=0.,output2=0.,inputPeak=0.,outputPeak=0.;long long frames=0;
    void add(float l,float r,float y,float z) {input2+=.5*(double(l)*l+double(r)*r);output2+=.5*(double(y)*y+double(z)*z);inputPeak=std::max({inputPeak,std::abs(double(l)),std::abs(double(r))});outputPeak=std::max({outputPeak,std::abs(double(y)),std::abs(double(z))});++frames;}
    double differenceDb() const{return 10.*std::log10(output2/input2);}
};
struct Config {const char* name;bool bus;float amplitude,threshold;bool automatic;float output,mix;const char* regime;};
const std::array<Config,12> configs={{
    {"tone_neutral_manual_down",false,.08f,0.f,false,6.f,100.f,"fullwet_below_limiting"},
    {"tone_compression_manual_up",false,.08f,-24.f,false,0.f,100.f,"fullwet_below_limiting"},
    {"bus_compression_manual",true,1.f,-24.f,false,0.f,100.f,"fullwet_below_limiting"},
    {"bus_compression_auto",true,1.f,-24.f,true,0.f,100.f,"fullwet_below_limiting"},
    {"tone_compression_auto",false,.08f,-24.f,true,6.f,100.f,"fullwet_below_limiting"},
    {"bus_mix0_manual",true,1.f,-24.f,false,6.f,0.f,"dry"},
    {"bus_mix35_manual",true,1.f,-24.f,false,0.f,35.f,"partial_mix"},
    {"bus_mix75_manual",true,1.f,-24.f,false,0.f,75.f,"partial_mix"},
    {"bus_mix35_auto",true,1.f,-24.f,true,0.f,35.f,"partial_mix"},
    {"tone_strong_output_fullwet",false,.3f,0.f,false,24.f,100.f,"strong_limiting_subunity_input"},
    {"tone_strong_output_mix35",false,.3f,0.f,false,24.f,35.f,"strong_limiting_partial_mix"},
    {"tone_overunity_fullwet",false,1.6f,0.f,false,12.f,100.f,"strong_limiting_overunity_input"},
}};
void source(const Config& config,int rate,long long index,float& l,float& r) {
    constexpr double pi=3.14159265358979323846;const double t=double(index)/double(rate);
    if(config.bus) {
        l=config.amplitude*float(.10*std::sin(2*pi*113*t)+.065*std::sin(2*pi*731*t)+.035*std::sin(2*pi*2791*t));
        r=config.amplitude*float(.085*std::sin(2*pi*173*t+.21)+.055*std::sin(2*pi*1093*t+.47)+.03*std::sin(2*pi*3907*t-.3));
    } else {l=config.amplitude*float(std::sin(2*pi*997*t));r=.85f*config.amplitude*float(std::sin(2*pi*997*t+.37));}
}
struct Renderer {
    AEffect* e;int rate;const Config& config;long long clock=0;Meter meter;
    std::array<float,128> l{},r{},y{},z{};
    Renderer(AEffect* effect,int sr,const Config& c):e(effect),rate(sr),config(c),meter(sr){}
    Window run(int frames,int windowFrames) {
        Window window;const int start=frames-windowFrames;
        for(int first=0;first<frames;) {
            const int count=std::min(128,frames-first);
            for(int i=0;i<count;++i)source(config,rate,clock+i,l[i],r[i]);
            float* input[]={l.data(),r.data()};float* output[]={y.data(),z.data()};e->processReplacing(e,input,output,count);
            for(int i=0;i<count;++i) {
                require(std::isfinite(y[i])&&std::isfinite(z[i]),"Non-finite native audio");meter.update(l[i],r[i],y[i],z[i]);
                if(first+i>=start)window.add(l[i],r[i],y[i],z[i]);
            }
            first+=count;clock+=count;
        }
        require(window.frames==windowFrames,"Invalid RMS window");return window;
    }
};
void array(const std::array<float,countParams>& values) {std::cout<<'[';for(std::size_t i=0;i<values.size();++i){if(i)std::cout<<',';std::cout<<values[i];}std::cout<<']';}
void stateJson(const State& s) {std::cout<<"{\"plain\":";array(s.plain);std::cout<<",\"normalized\":";array(s.normalized);std::cout<<",\"chunk_bytes\":"<<s.bytes.size()<<'}';}
void windowJson(const Window& value,long long endFrame,int rate,const Meter& meter) {
    std::cout<<"{\"frames\":["<<endFrame-value.frames<<','<<endFrame<<"],\"window_seconds\":"<<double(value.frames)/rate
             <<",\"input_stereo_rms\":"<<std::sqrt(value.input2/value.frames)<<",\"output_stereo_rms\":"<<std::sqrt(value.output2/value.frames)
             <<",\"output_minus_input_rms_db\":"<<value.differenceDb()<<",\"input_peak\":"<<value.inputPeak<<",\"output_peak\":"<<value.outputPeak
             <<",\"end_ewma_input_power\":"<<meter.input()<<",\"end_ewma_output_power\":"<<meter.output()<<",\"end_ewma_output_minus_input_db\":"<<meter.outputMinusInputDb()<<'}';
}
int runCase(Entry entry,const Config& config,int rate) {
    Plugin plugin(entry,rate);auto* e=plugin.e;
    const std::array<float,13> requested={config.output,config.threshold,config.automatic?1.f:0.f,10.f,1.f,0.f,0.f,config.mix,1000.f,0.f,0.f,0.f,0.f};
    for(int i=0;i<13;++i)set(e,i,requested[i]);plugin.resume();
    Renderer renderer(e,rate,config);const State initial=state(e);const Window pre=renderer.run(3*rate,rate);
    std::cout<<"{\"name\":"<<quote(config.name)<<",\"rate\":"<<rate<<",\"regime\":"<<quote(config.regime)
             <<",\"latency_samples\":"<<e->initialDelay<<",\"signal\":"<<quote(config.bus?"periodic six-tone stereo bus":"997Hz stereo tone")
             <<",\"requested_plain\":";array(requested);std::cout<<",\"state_before_audio\":";stateJson(initial);
    std::cout<<",\"before_first_click\":";windowJson(pre,renderer.clock,rate,renderer.meter);std::cout<<",\"clicks\":[";
    int failures=0;double firstPost=0.;bool allState=true,allMeter=true,allMomentary=true;int beforeAutomate=automateCalls,beforeDisplay=displayCalls;
    for(int click=0;click<3;++click) {
        State before=state(e);set(e,12,1.f);require(e->getParameter(e,12)==1.f,"QuickMatch did not arm");
        renderer.run(128,128);State after=state(e);const float predicted=renderer.meter.expectedOutput(before.plain[0]);
        const double meterError=std::abs(double(after.plain[0])-predicted);bool onlyOutput=true;
        for(int i=1;i<12;++i)onlyOutput=onlyOutput&&before.normalized[i]==after.normalized[i]&&before.plain[i]==after.plain[i];
        const bool reset=after.normalized[12]==0.f&&after.plain[12]==0.f;
        const bool inRange=after.plain[0]>=-30.f&&after.plain[0]<=24.f;
        allState=allState&&onlyOutput&&inRange;allMomentary=allMomentary&&reset;allMeter=allMeter&&meterError<=.002;
        failures+=!(onlyOutput&&inRange&&reset&&meterError<=.002);
        const double atClick=renderer.meter.outputMinusInputDb();const auto actionFrame=renderer.clock;
        const Window post=renderer.run(2*rate,rate);if(click==0)firstPost=post.differenceDb();
        if(click)std::cout<<',';
        std::cout<<"{\"click\":"<<click+1<<",\"trigger_frame\":"<<actionFrame-128<<",\"output_change_applied_after_frame\":"<<actionFrame
                 <<",\"trigger_block_frames\":128,\"output_before_db\":"<<before.plain[0]<<",\"output_after_db\":"<<after.plain[0]
                 <<",\"output_delta_db\":"<<after.plain[0]-before.plain[0]<<",\"end_trigger_ewma_output_minus_input_db\":"<<atClick
                 <<",\"predicted_output_from_traced_ewma_db\":"<<predicted<<",\"prediction_absolute_error_db\":"<<meterError
                 <<",\"only_output_persistent_changed\":"<<(onlyOutput?"true":"false")<<",\"quick_match_reset_zero\":"<<(reset?"true":"false")
                 <<",\"state_before\":";stateJson(before);std::cout<<",\"state_after\":";stateJson(after);
        std::cout<<",\"after_two_second_settle\":";windowJson(post,renderer.clock,rate,renderer.meter);std::cout<<'}';
    }
    const int automateDuringClicks=automateCalls-beforeAutomate,displayDuringClicks=displayCalls-beforeDisplay;
    const State saved=state(e);const bool stateStable=saved.bytes==state(e).bytes;
    require(call(e,effSetChunk,0,saved.bytes.size(),const_cast<std::uint8_t*>(saved.bytes.data()))==1,"State restore failed");
    const bool stateRecall=state(e).bytes==saved.bytes;
    require(stateStable&&stateRecall,"Post-QuickMatch state bytes are not stable/recallable");
    const bool baseline=config.mix!=100.f||std::string(config.regime)!="fullwet_below_limiting"||std::abs(firstPost)<=.1;
    failures+=!baseline;
    std::cout<<"],\"persistent_parameter_safety_pass\":"<<(allState?"true":"false")
             <<",\"momentary_reset_pass\":"<<(allMomentary?"true":"false")<<",\"traced_meter_prediction_pass\":"<<(allMeter?"true":"false")
             <<",\"post_match_state_byte_stable_and_recallable\":"<<(stateStable&&stateRecall?"true":"false")
             <<",\"below_limiting_fullwet_first_click_within_point1dB\":"<<(std::string(config.regime)=="fullwet_below_limiting"?(baseline?"true":"false"):"null")
             <<",\"host_automate_callbacks_during_clicks\":"<<automateDuringClicks<<",\"host_update_display_callbacks_during_clicks\":"<<displayDuringClicks
             <<",\"baseline_control_and_fullwet_checks_pass\":"<<(failures?"false":"true")<<'}';
    std::cerr<<rate<<' '<<config.name<<" initial "<<pre.differenceDb()<<"dB first "<<firstPost<<"dB "<<(failures?"FAIL":"PASS")<<'\n';
    return failures;
}
}
int main(int argc,char** argv) {
    try {
        require(argc==2||argc==3,"Usage: native_quickmatch_audit actual-native-plugin.dylib [native-version=502]");if(argc==3)expectedVersion=std::stoi(argv[2]);require(expectedVersion>0,"Invalid expected native version");void* library=dlopen(argv[1],RTLD_NOW|RTLD_LOCAL);
        if(!library){const char* error=dlerror();throw std::runtime_error(error?error:"dlopen failed");}
        auto entry=reinterpret_cast<Entry>(dlsym(library,"VSTPluginMain"));require(entry,"VSTPluginMain not found");
        std::cout<<std::setprecision(17)<<"{\"scope\":\"Own FOCUS native QuickMatch functional audit; actual dlopen/processReplacing ABI; no source-included DSP adapter or IDX queries\",\"uid\":\"FQsg\",\"version\":"<<expectedVersion<<",\"programs\":4,\"parameters\":13,\"state_version\":2,\"parameter_ids\":[";
        for(int i=0;i<13;++i){if(i)std::cout<<',';std::cout<<quote(ids[i]);}
        std::cout<<"],\"protocol\":{\"warmup_seconds\":3,\"settle_seconds_after_each_click\":2,\"RMS_window_seconds\":1,\"clicks_per_case\":3,\"process_block_frames\":128,\"meter\":\"Source-defined300ms exponential recent stereo power, independently traced from actual native audio; float state for402, double for500+; not an IDX window claim\",\"meter_prediction_tolerance_db\":0.002,\"fullwet_below_limiting_one_click_tolerance_db\":0.1,\"alignment_or_waveform_gain_fit\":false},\"cases\":[";
        bool first=true;int failures=0;for(int rate:{48000,96000})for(const auto& config:configs){if(!first)std::cout<<',';first=false;failures+=runCase(entry,config,rate);}
        std::cout<<"],\"summary\":{\"cases\":24,\"clicks\":72,\"baseline_control_and_fullwet_check_failures\":"<<failures<<",\"baseline_control_and_fullwet_checks_pass\":"<<(failures?"false":"true")<<"}}\n";
        dlclose(library);return failures?1:0;
    } catch(const std::exception& error){std::cerr<<error.what()<<'\n';return 2;}
}
