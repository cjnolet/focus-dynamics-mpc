#include "mpc_plugin.h"
#include <focus/dynamics.hpp>
#include <dlfcn.h>
#include <algorithm>
#include <array>
#include <atomic>
#include <chrono>
#include <cmath>
#include <cstdint>
#include <cstring>
#include <iomanip>
#include <iostream>
#include <stdexcept>
#include <string>
#include <thread>
#include <vector>

namespace {
constexpr int N=387;
std::array<std::atomic<unsigned long long>,N> notifications{};
std::array<std::atomic<float>,N> lastNotification{};
std::atomic<unsigned long long> displays{0};
double hostRate=48000.;
VstIntPtr host(AEffect*,VstInt32 op,VstInt32 index,VstIntPtr,void* ptr,float value) {
    switch(op) {
    case audioMasterVersion:return 2400;
    case audioMasterCurrentId:return 0x46517367;
    case audioMasterGetSampleRate:return VstIntPtr(hostRate);
    case audioMasterGetBlockSize:return 512;
    case audioMasterGetVendorString:case audioMasterGetProductString:
        if(ptr)std::strcpy(static_cast<char*>(ptr),"W012 owned FOCUS native host");return 1;
    case audioMasterIOChanged:return 1;
    case audioMasterUpdateDisplay:++displays;return 1;
    case audioMasterAutomate:
        if(index>=0&&index<N){lastNotification[index].store(value);++notifications[index];}return 1;
    default:return 0;
    }
}
void require(bool ok,const std::string& message){if(!ok)throw std::runtime_error(message);}
VstIntPtr call(AEffect* e,int op,int index=0,VstIntPtr value=0,void* ptr=nullptr,float opt=0){return e->dispatcher(e,op,index,value,ptr,opt);}
std::string quote(const std::string& s){std::string q="\"";for(char c:s){if(c=='"'||c=='\\')q+='\\';if(c=='\n')q+="\\n";else q+=c;}return q+'"';}
std::string text(AEffect* e,int op,int index=0){char s[256]={};call(e,op,index,0,s);return s;}
std::string expectedId(int i){
    static const std::array<std::string,13> ids={"output","threshold","auto_gain","speed","knee","priority","tilt","mix","priority_freq","priority_type","priority_on_off","bypass","quick_match"};
    return i<13?ids[i]:i==13?"out_l":i==14?"out_r":i<199?"ui_curve_"+std::to_string(i-15):i==199?"spectrum_mode":i<292?"ui_in_spectrum_"+std::to_string(i-200):i<384?"ui_out_spectrum_"+std::to_string(i-292):i==384?"input_gain":i==385?"in_l":"in_r";
}
const std::array<int,15> persistent={0,1,2,3,4,5,6,7,8,9,10,11,12,199,384};
struct State{std::vector<unsigned char> bytes;std::array<float,N> plain{},norm{};};
State state(AEffect* e){
    void* ptr=nullptr;auto n=call(e,effGetChunk,0,0,&ptr);require(n==8944&&ptr,"State chunk not8944");
    State s;s.bytes.assign(static_cast<unsigned char*>(ptr),static_cast<unsigned char*>(ptr)+n);size_t at=0;
    auto u32=[&](){require(at+4<=s.bytes.size(),"Truncated uint32");uint32_t u=0;for(int j=0;j<4;++j)u|=uint32_t(s.bytes[at++])<<(8*j);return u;};
    auto f32=[&](){auto u=u32();float f;std::memcpy(&f,&u,4);return f;};
    require(std::memcmp(s.bytes.data(),"MPCP",4)==0,"State magic");at=4;require(u32()==2&&u32()==N,"State version/count");
    for(int i=0;i<N;++i){require(at<s.bytes.size(),"Missing ID");size_t len=s.bytes[at++];require(at+len<=s.bytes.size(),"Truncated ID");std::string id(reinterpret_cast<char*>(s.bytes.data()+at),len);at+=len;require(id==expectedId(i),"Wrong ID/order");s.plain[i]=f32();s.norm[i]=f32();require(std::isfinite(s.plain[i])&&std::isfinite(s.norm[i]),"Nonfinite state");}
    require(u32()==0&&at==s.bytes.size(),"State trailing bytes");
    for(int i:persistent)require(s.norm[i]==e->getParameter(e,i),"Persistent state/get mismatch");return s;
}
bool samePersistent(const State&a,const State&b){for(int i:persistent)if(a.norm[i]!=b.norm[i]||a.plain[i]!=b.plain[i])return false;return true;}
float normal(int i,float v){switch(i){case 0:case 384:return (v+30.f)/54.f;case 1:return (v+48.f)/48.f;case 2:case 4:case 10:case 11:case 12:return v;case 3:return std::log(v)/std::log(400.f);case 5:return(v+18.f)/36.f;case 6:return(v+12.f)/24.f;case 7:return v/100.f;case 8:return std::log(v/20.f)/std::log(1000.f);case 9:case 199:return v/2.f;default:throw std::runtime_error("Unknown set index");}}
void set(AEffect*e,int i,float v){float n=std::clamp(normal(i,v),0.f,1.f);e->setParameter(e,i,n);require(e->getParameter(e,i)==n,"Set/get norm mismatch");}
focus::Parameters parameters(const State&s){focus::Parameters p;p.output=s.plain[0];p.threshold=s.plain[1];p.auto_gain=s.plain[2]>=.5f;p.speed=s.plain[3];p.knee=s.plain[4]>=.5f?focus::Knee::Soft:focus::Knee::Hard;p.priority=s.plain[5];p.tilt=s.plain[6];p.mix=s.plain[7];p.priority_freq=s.plain[8];p.priority_type=static_cast<focus::PriorityType>(int(std::lround(s.plain[9])));p.priority_on_off=s.plain[10]>=.5f;p.bypass=s.plain[11]>=.5f;return p;}
using Entry=AEffect*(*)(audioMasterCallback);
struct Plugin{
    AEffect*e=nullptr;
    Plugin(Entry entry,int rate){hostRate=rate;e=entry(&host);require(e&&e->magic==kEffectMagic&&e->processReplacing,"Invalid ABI");require(e->uniqueID==0x46517367&&e->version==505,"UID/version");require(e->numParams==N&&e->numPrograms==4&&e->numInputs==2&&e->numOutputs==2,"Inventory");require(text(e,effGetVendorString)=="FreqHeads"&&text(e,effGetEffectName)=="FOCUS Dynamics","Branding");call(e,effSetSampleRate,0,0,nullptr,float(rate));call(e,effSetBlockSize,0,512);call(e,effOpen);call(e,effSetProgram,0,0);require(call(e,effCanBeAutomated,12)==0,"Button automatable");}
    void resume(){call(e,effMainsChanged,0,1);call(e,effStartProcess);}
    ~Plugin(){if(e){call(e,effStopProcess);call(e,effMainsChanged,0,0);call(e,effClose);}}
};
uint64_t hashValue(uint64_t h,float f){uint32_t bits;std::memcpy(&bits,&f,4);for(int j=0;j<4;++j){h^=(bits>>(8*j))&255u;h*=1099511628211ull;}return h;}
struct Window{double input2=0,output2=0;long long frames=0,clipped=0;void add(float l,float r,float y,float z){input2+=.5*(double(l)*l+double(r)*r);output2+=.5*(double(y)*y+double(z)*z);++frames;clipped+=std::abs(y)>=.989999f;clipped+=std::abs(z)>=.989999f;}double error()const{return input2>0&&output2>0?10.*std::log10(output2/input2):0.;}};
struct Config{std::string name,kind;int rate=48000,pattern=0,knee=1;bool automatic=false;float mix=100,output=0,threshold=-24;int guard=0;};
struct Click{float before=0,after=0,expected=0;bool onlyOutput=true,reset=true,parity=true,guard=true,notification=true,resetNotification=true;unsigned long long outputCallbacks=0,buttonCallbacks=0,displayCallbacks=0;float notified=0;Window window;};
struct Row{
    Config c;std::array<Click,3>clicks;bool audioExact=true,stateRecall=true,resumeExact=true,loadExact=true,latency=true;
    double maxError=0;long long samples=0,mismatches=0;uint64_t hash=1469598103934665603ull;int onset=-1;
};
void signal(const Config&c,long long n,float&l,float&r){
    if(c.kind=="silence"){l=r=0;return;}const double t=double(n)/c.rate,pi=3.14159265358979323846;
    if(c.kind=="strong_limiting"){l=.30f*float(std::sin(2*pi*997*t));r=.255f*float(std::sin(2*pi*997*t+.37));return;}
    l=float(.10*std::sin(2*pi*113*t)+.065*std::sin(2*pi*731*t)+.035*std::sin(2*pi*2791*t));
    r=float(.085*std::sin(2*pi*173*t+.21)+.055*std::sin(2*pi*1093*t+.47)+.03*std::sin(2*pi*3907*t-.3));
}
void compare(Row&r,float a,float b,bool stream=true){require(std::isfinite(a)&&std::isfinite(b),"Nonfinite audio");double d=std::abs(double(a)-b);r.maxError=std::max(r.maxError,d);if(a!=b){r.audioExact=false;++r.mismatches;}++r.samples;if(stream)r.hash=hashValue(r.hash,a);}
Row render(Entry entry,const Config&c){
    Plugin plug(entry,c.rate);auto*e=plug.e;Row row;row.c=c;
    const std::array<float,13>initial={c.output,c.threshold,c.automatic?1.f:0.f,10.f,float(c.knee),0.f,0.f,c.guard==1?0.f:c.mix,1000.f,0.f,0.f,c.guard==3?1.f:0.f,0.f};
    for(int i=0;i<13;++i)set(e,i,initial[i]);set(e,199,0);set(e,384,0);plug.resume();
    auto s=state(e);auto p=parameters(s);focus::Dynamics core;core.prepare(float(c.rate));row.latency=e->initialDelay==0&&core.latencySamples()==0;
    std::array<float,512>l{},r{},y{},z{},a{},b{};long long offset=0,total=11ll*c.rate;int block=0;int clickIndex=0;bool trigger=false;State before;
    unsigned long long outputBefore=0,buttonBefore=0,displayBefore=0;
    const auto outputParam=mpc::floatParam("output","Output",-30,24,0,"dB",1);
    while(offset<total){
        if(clickIndex<3&&offset==(5+2*clickIndex)*1ll*c.rate){
            if(c.guard==2)set(e,7,0);if(c.guard==4)set(e,11,1);
            before=state(e);p=parameters(before);outputBefore=notifications[0].load();buttonBefore=notifications[12].load();displayBefore=displays.load();set(e,12,1);trigger=true;
        }
        static constexpr int irregular[]={1,37,63,129,511,19,256};int count=c.pattern?irregular[block%7]:128;
        if(trigger)count=128;
        count=int(std::min<long long>(count,total-offset));
        if(clickIndex<3&&!trigger)count=int(std::min<long long>(count,(5+2*clickIndex)*1ll*c.rate-offset));
        require(count>0&&count<=512,"Block bounds");
        for(int i=0;i<count;++i){signal(c,offset+i,l[i],r[i]);a[i]=l[i];b[i]=r[i];}
        const bool inplace=c.pattern!=0;float*inputs[]={l.data(),r.data()};float*outputs[]={inplace?l.data():y.data(),inplace?r.data():z.data()};
        e->processReplacing(e,inputs,outputs,count);
        focus::Parameters expected=p;
        {mpc::ScopedDenormalsOff scoped;core.process(a.data(),b.data(),count,p);if(!p.bypass)core.quickMatch(expected);}
        for(int i=0;i<count;++i){compare(row,outputs[0][i],a[i]);compare(row,outputs[1][i],b[i]);if(row.onset<0&&(outputs[0][i]!=0||outputs[1][i]!=0))row.onset=int(offset+i);long long n=offset+i;for(int k=0;k<3;++k)if(n>=(6+2*k)*1ll*c.rate&&n<(7+2*k)*1ll*c.rate){float il,ir;signal(c,n,il,ir);row.clicks[k].window.add(il,ir,outputs[0][i],outputs[1][i]);}}
        offset+=count;++block;row.latency=row.latency&&e->initialDelay==0;
        if(trigger){
            auto after=state(e);auto&cl=row.clicks[clickIndex];cl.before=before.plain[0];cl.after=after.plain[0];cl.expected=outputParam.toPlain(outputParam.toNormalised(expected.output));
            cl.parity=after.norm[0]==outputParam.toNormalised(expected.output)&&after.plain[0]==cl.expected;
            for(int i:persistent)if(i!=0&&i!=12)cl.onlyOutput=cl.onlyOutput&&before.norm[i]==after.norm[i]&&before.plain[i]==after.plain[i];
            cl.reset=after.norm[12]==0&&after.plain[12]==0;cl.guard=c.guard==0&&c.kind!="silence"?true:after.norm[0]==before.norm[0];
            std::this_thread::sleep_for(std::chrono::milliseconds(45));cl.outputCallbacks=notifications[0].load()-outputBefore;cl.buttonCallbacks=notifications[12].load()-buttonBefore;cl.displayCallbacks=displays.load()-displayBefore;cl.notified=lastNotification[0].load();
            cl.notification=after.norm[0]==before.norm[0]||(cl.outputCallbacks>0&&cl.notified==after.norm[0]);
            cl.resetNotification=cl.buttonCallbacks==1 && lastNotification[12].load()==0.f;
            p=parameters(after);++clickIndex;trigger=false;
        }
    }
    require(clickIndex==3,"Click coverage");for(const auto&cl:row.clicks)require(cl.window.frames==c.rate,"RMS window coverage");
    const State saved=state(e);set(e,0,-7);set(e,7,22);set(e,199,1);set(e,384,3);
    require(call(e,effSetChunk,0,saved.bytes.size(),const_cast<unsigned char*>(saved.bytes.data()))==1,"Load state rejected");row.stateRecall=samePersistent(saved,state(e));p=parameters(state(e));core.reset();
    auto resetBlock=[&](bool&exact){for(int i=0;i<511;++i){signal(c,i,l[i],r[i]);a[i]=l[i];b[i]=r[i];}float*in[]={l.data(),r.data()};float*out[]={y.data(),z.data()};e->processReplacing(e,in,out,511);{mpc::ScopedDenormalsOff scoped;core.process(a.data(),b.data(),511,p);}for(int i=0;i<511;++i){exact=exact&&y[i]==a[i]&&z[i]==b[i];compare(row,y[i],a[i],false);compare(row,z[i],b[i],false);}};
    resetBlock(row.loadExact);call(e,effMainsChanged,0,0);call(e,effMainsChanged,0,1);core.reset();resetBlock(row.resumeExact);row.stateRecall=row.stateRecall&&samePersistent(saved,state(e));return row;
}
void emit(const Row&r){
    const auto&c=r.c;std::cout<<"{\"name\":"<<quote(c.name)<<",\"kind\":"<<quote(c.kind)<<",\"rate\":"<<c.rate<<",\"pattern\":"<<c.pattern<<",\"in_place\":"<<(c.pattern?"true":"false")<<",\"mix\":"<<c.mix<<",\"auto_gain\":"<<(c.automatic?"true":"false")<<",\"knee\":"<<c.knee<<",\"requested_guard\":"<<c.guard<<",\"native_core_audio_exact\":"<<(r.audioExact?"true":"false")<<",\"maximum_absolute_error\":"<<r.maxError<<",\"mismatched_channel_samples\":"<<r.mismatches<<",\"compared_channel_samples\":"<<r.samples<<",\"full_output_fnv1a64\":"<<quote(std::to_string(r.hash))<<",\"first_nonzero_sample\":"<<r.onset<<",\"latency_zero\":"<<(r.latency?"true":"false")<<",\"persistent_state_recall\":"<<(r.stateRecall?"true":"false")<<",\"state_load_reset_audio_exact\":"<<(r.loadExact?"true":"false")<<",\"resume_reset_audio_exact\":"<<(r.resumeExact?"true":"false")<<",\"clicks\":[";
    for(int i=0;i<3;++i){if(i)std::cout<<',';const auto&v=r.clicks[i];std::cout<<"{\"click\":"<<i+1<<",\"trigger_frame\":"<<(5+2*i)*c.rate<<",\"trigger_block_frames\":128,\"output_before_db\":"<<v.before<<",\"output_after_db\":"<<v.after<<",\"core_expected_output_db\":"<<v.expected<<",\"output_control_parity\":"<<(v.parity?"true":"false")<<",\"only_output_changed\":"<<(v.onlyOutput?"true":"false")<<",\"button_reset_zero\":"<<(v.reset?"true":"false")<<",\"requested_guard_preserved_output\":"<<(v.guard?"true":"false")<<",\"output_notifications\":"<<v.outputCallbacks<<",\"button_notifications\":"<<v.buttonCallbacks<<",\"display_updates\":"<<v.displayCallbacks<<",\"last_notified_output_normalized\":";if(v.outputCallbacks)std::cout<<v.notified;else std::cout<<"null";std::cout<<",\"output_notification_gate\":"<<(v.notification?"true":"false")<<",\"reset_notification_exact_zero\":"<<(v.resetNotification?"true":"false")<<",\"rms_window_frames\":["<<(6+2*i)*c.rate<<','<<(7+2*i)*c.rate<<"],\"input_zero\":"<<(v.window.input2==0?"true":"false")<<",\"output_zero\":"<<(v.window.output2==0?"true":"false")<<",\"output_minus_input_rms_db\":";if(v.window.input2>0&&v.window.output2>0)std::cout<<v.window.error();else std::cout<<"null";std::cout<<",\"clipped_channel_samples\":"<<v.window.clipped<<'}';}
    std::cout<<"]}";
}
void metadata(Entry entry){
    std::cout<<"[";bool first=true;for(int rate:{44100,48000,96000}){Plugin p(entry,rate);auto*e=p.e;auto s=state(e);for(int i=0;i<N;++i)require((call(e,effCanBeAutomated,i)!=0)==(i<12||i==384),"Automatable inventory");std::array<std::string,4>names={"Full Reset","Gentle Control","Bus Focus","Fast Hard"};for(int i=0;i<4;++i){call(e,effSetProgram,0,i);require(text(e,effGetProgramName)==names[i],"Program name mismatch");}call(e,effSetProgram,0,0);p.resume();std::array<float,512>l{},r{};l[0]=r[0]=.25f;float*in[]={l.data(),r.data()};e->processReplacing(e,in,in,512);int onset=-1;for(int i=0;i<512;++i)if(l[i]!=0||r[i]!=0){onset=i;break;}require(e->initialDelay==0&&onset==0,"Signal/API latency");if(!first)std::cout<<',';first=false;std::cout<<"{\"rate\":"<<rate<<",\"uid\":\"FQsg\",\"vendor\":\"FreqHeads\",\"version\":505,\"parameters\":387,\"persistent_controls\":15,\"programs\":4,\"all_ordered_ids_verified\":true,\"all_program_names_verified\":true,\"state_version\":2,\"state_bytes\":"<<s.bytes.size()<<",\"reported_latency\":"<<e->initialDelay<<",\"impulse_onset\":"<<onset<<'}';}std::cout<<']';
}
}
int main(int argc,char**argv){try{
    require(argc==2,"Usage: native_quickmatch candidate-native.dylib");void*lib=dlopen(argv[1],RTLD_NOW|RTLD_LOCAL);if(!lib){const char*e=dlerror();throw std::runtime_error(e?e:"dlopen");}auto entry=reinterpret_cast<Entry>(dlsym(lib,"VSTPluginMain"));require(entry,"Entry missing");std::cout<<std::setprecision(17)<<"{\"metadata\":";metadata(entry);std::cout<<",\"cases\":[";bool first=true;int count=0;
    auto run=[&](Config c){Row r=render(entry,c);if(!first)std::cout<<',';first=false;emit(r);std::cout.flush();++count;std::cerr<<"completed "<<count<<' '<<c.name<<'\n';};
    for(int rate:{44100,48000,96000})for(float mix:{35.f,100.f})for(bool automatic:{false,true})for(int knee:{0,1})for(int pattern:{0,1}){Config c;c.rate=rate;c.mix=mix;c.automatic=automatic;c.knee=knee;c.pattern=pattern;c.kind="stationary";c.name="stationary-r"+std::to_string(rate)+"-m"+std::to_string(int(mix))+"-a"+std::to_string(int(automatic))+"-k"+std::to_string(knee)+"-p"+std::to_string(pattern);run(c);}
    for(int rate:{44100,48000,96000})for(float mix:{35.f,100.f})for(bool automatic:{false,true}){Config c;c.rate=rate;c.mix=mix;c.automatic=automatic;c.pattern=1;c.output=24;c.threshold=0;c.kind="strong_limiting";c.name="limiting-r"+std::to_string(rate)+"-m"+std::to_string(int(mix))+"-a"+std::to_string(int(automatic));run(c);}
    for(int rate:{44100,48000,96000})for(int guard:{1,2,3,4}){Config c;c.rate=rate;c.pattern=1;c.mix=35;c.automatic=true;c.output=6;c.guard=guard;c.kind="requested_guard";c.name="guard-r"+std::to_string(rate)+"-g"+std::to_string(guard);run(c);}
    for(int rate:{44100,48000,96000}){Config c;c.rate=rate;c.pattern=1;c.kind="silence";c.output=6;c.name="silence-r"+std::to_string(rate);run(c);}
    std::cout<<"],\"case_count\":"<<count<<",\"all_audio_transient_in_memory\":true,\"no_effIdle_calls\":true}\n";dlclose(lib);return 0;
}catch(const std::exception&e){std::cerr<<"SETUP_FAILURE "<<e.what()<<'\n';return 2;}}
