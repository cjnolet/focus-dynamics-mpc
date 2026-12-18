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

uint32_t bits(float f){uint32_t u;std::memcpy(&u,&f,4);return u;}
struct Stats{long long samples=0,mismatches=0;double peak=0;uint64_t hash=1469598103934665603ull;};
void compare(Stats&s,float a,float b){require(std::isfinite(a)&&std::isfinite(b),"nonfinite");++s.samples;if(bits(a)!=bits(b))++s.mismatches;s.peak=std::max(s.peak,std::abs(double(a)-b));s.hash=hashValue(s.hash,a);}
void controls(AEffect*e,int cfg,int stage){
 static constexpr float values[]={-3.75f,.2499990463256836f,-1.2500005960464478f,8.25f};
 set(e,0,stage==3?23.35f:values[(cfg+stage)%4]);set(e,1,stage==0?-30.f:stage==1?-12.f:stage==2?-40.f:-24.f);
 set(e,2,float((cfg+stage)%2));set(e,3,stage==0?1.49f:stage==1?10.51f:stage==2?77.25f:399.49f);
 set(e,4,float(stage%2));set(e,5,stage%2?7.f:-9.f);set(e,6,stage%2?-4.f:5.f);set(e,7,stage==0?35.f:stage==1?63.f:stage==2?100.f:90.f);
 set(e,8,stage%2?331.f:8351.f);set(e,9,float(stage%3));set(e,10,float(stage!=0));set(e,11,float(stage==2));set(e,12,0.f);set(e,199,float(cfg%3));set(e,384,0.f);
}
void signal(int rate,long long n,float&l,float&r){double t=double(n)/rate;constexpr double pi=3.14159265358979323846;l=float(.12*std::cos(2*pi*127*t)+.08*std::sin(2*pi*797*t));r=float(.11*std::cos(2*pi*191*t+.2)+.07*std::sin(2*pi*2791*t));}
Stats run(Entry candidate,Entry mainEntry,int rate,int cfg,int pattern){
 Plugin plug(candidate,rate);auto*e=plug.e;controls(e,cfg,0);plug.resume();focus::Dynamics core;core.prepare(float(rate));Stats stats;
 std::array<float,512>l{},r{},a{},b{},y{},z{};long long at=0,total=rate/2;int block=0,stage=-1;static constexpr int sizes[]={1,37,63,129,511,19,256};
 while(at<total){int nextStage=std::min(3,int(at/(rate/8)));if(nextStage!=stage){stage=nextStage;controls(e,cfg,stage);}auto p=parameters(state(e));
  int count=int(std::min<long long>(pattern?sizes[block%7]:128,std::min<long long>(total-at,(stage+1)*(rate/8)-at)));if(count<=0)count=int(total-at);
  for(int i=0;i<count;++i){signal(rate,at+i,l[i],r[i]);a[i]=l[i];b[i]=r[i];}float*in[]={l.data(),r.data()};float*out[]={pattern?l.data():y.data(),pattern?r.data():z.data()};e->processReplacing(e,in,out,count);
  {mpc::ScopedDenormalsOff scoped;core.process(a.data(),b.data(),count,p);}for(int i=0;i<count;++i){compare(stats,out[0][i],a[i]);compare(stats,out[1][i],b[i]);}require(e->initialDelay==0&&core.latencySamples()==0,"nonzero latency");at+=count;++block;
 }
 const State saved=state(e);Plugin other(mainEntry,rate);other.resume();require(call(other.e,effSetChunk,0,saved.bytes.size(),const_cast<unsigned char*>(saved.bytes.data()))==1,"candidate to main chunk");require(samePersistent(saved,state(other.e)),"candidate to main persistent");
 set(other.e,0,-4.75f);set(other.e,7,27.25f);const State reverse=state(other.e);require(call(e,effSetChunk,0,reverse.bytes.size(),const_cast<unsigned char*>(reverse.bytes.data()))==1,"main to candidate chunk");require(samePersistent(reverse,state(e)),"main to candidate persistent");
 core.reset();auto p=parameters(state(e));auto resetCheck=[&](){for(int i=0;i<511;++i){signal(rate,i,l[i],r[i]);a[i]=l[i];b[i]=r[i];}float*in[]={l.data(),r.data()};float*out[]={y.data(),z.data()};e->processReplacing(e,in,out,511);{mpc::ScopedDenormalsOff scoped;core.process(a.data(),b.data(),511,p);}for(int i=0;i<511;++i){compare(stats,y[i],a[i]);compare(stats,z[i],b[i]);}};
 resetCheck();call(e,effMainsChanged,0,0);call(e,effMainsChanged,0,1);core.reset();resetCheck();require(samePersistent(reverse,state(e)),"persistent changed by process");return stats;
}
void metadata(Entry entry){for(int rate:{44100,48000,96000}){Plugin plug(entry,rate);auto*e=plug.e;state(e);std::array<std::string,4>names={"Full Reset","Gentle Control","Bus Focus","Fast Hard"};for(int i=0;i<4;++i){call(e,effSetProgram,0,i);require(text(e,effGetProgramName)==names[i],"program name");}call(e,effSetProgram,0,0);plug.resume();std::array<float,512>l{},r{};l[17]=r[17]=.25f;float*in[]={l.data(),r.data()};e->processReplacing(e,in,in,512);int onset=-1;for(int i=0;i<512;++i)if(l[i]!=0||r[i]!=0){onset=i;break;}require(e->initialDelay==0&&onset==17,"impulse/API delay");}}
}
int main(int argc,char**argv){try{require(argc==3,"candidate main libraries");void*c=dlopen(argv[1],RTLD_NOW|RTLD_LOCAL);require(c,"candidate dlopen");void*m=dlopen(argv[2],RTLD_NOW|RTLD_LOCAL);require(m,"main dlopen");auto ce=reinterpret_cast<Entry>(dlsym(c,"VSTPluginMain"));auto me=reinterpret_cast<Entry>(dlsym(m,"VSTPluginMain"));require(ce&&me,"entry");metadata(ce);std::cout<<std::setprecision(17)<<"{\"complete\":true,\"metadata_rates\":3,\"ordered_ids\":387,\"program_checks\":12,\"state_bytes\":8944,\"state_version\":2,\"latency_zero\":true,\"cases\":[";bool first=true;
 for(int rate:{44100,48000,96000})for(int cfg=0;cfg<4;++cfg)for(int pattern=0;pattern<2;++pattern){auto s=run(ce,me,rate,cfg,pattern);if(!first)std::cout<<',';first=false;std::cout<<"{\"rate\":"<<rate<<",\"config\":"<<cfg<<",\"pattern\":"<<pattern<<",\"in_place\":"<<(pattern?"true":"false")<<",\"compared_samples\":"<<s.samples<<",\"mismatches\":"<<s.mismatches<<",\"max_error\":"<<s.peak<<",\"fnv1a64\":"<<quote(std::to_string(s.hash))<<",\"two_state_directions_pass\":true,\"state_load_and_resume_core_parity\":true}";std::cout.flush();}
 std::cout<<"],\"case_count\":24,\"saved_audio\":0}\n";dlclose(m);dlclose(c);return 0;}catch(const std::exception&e){std::cerr<<e.what()<<'\n';return 2;}}
