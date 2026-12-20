#include "mpc_vst2_abi.h"
#include <focus/dynamics.hpp>
#include <dlfcn.h>
#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>
#include <cstring>
#include <iomanip>
#include <iostream>
#include <stdexcept>
#include <string>
#include <vector>

static double hostRate=48000;static int hostBlock=512,ioChanged=0;
static VstIntPtr host(AEffect*,VstInt32 op,VstInt32,VstIntPtr,void* ptr,float) {
 switch(op) {
  case audioMasterVersion:return 2400;case audioMasterCurrentId:return 0x46517367;
  case audioMasterGetSampleRate:return (VstIntPtr)hostRate;case audioMasterGetBlockSize:return hostBlock;
  case audioMasterGetVendorString:case audioMasterGetProductString:if(ptr)std::strcpy((char*)ptr,"FOCUS ABI validation");return 1;
  case audioMasterIOChanged:++ioChanged;return 1;case audioMasterUpdateDisplay:return 1;default:return 0;
 }
}
static void require(bool b,const std::string& message) {if(!b)throw std::runtime_error(message);}
static VstIntPtr dispatch(AEffect* e,int op,int index=0,VstIntPtr value=0,void* ptr=nullptr,float opt=0) {return e->dispatcher(e,op,index,value,ptr,opt);}
static std::string quote(const std::string& s) {std::string r="\"";for(char c:s){if(c=='"'||c=='\\')r+='\\';if(c=='\n')r+="\\n";else r+=c;}return r+'"';}
static std::string text(AEffect* e,int op,int index=0){char s[256]={};dispatch(e,op,index,0,s);return s;}
static const std::array<std::string,13> ids={"output","threshold","auto_gain","speed","knee","priority","tilt","mix","priority_freq","priority_type","priority_on_off","bypass","quick_match"};
struct State {std::vector<uint8_t> bytes;std::array<float,13> plain{},norm{};float inputNorm=0.f,spectrumNorm=0.f;};
static State state(AEffect* e) {
 void* ptr=nullptr;const auto n=dispatch(e,effGetChunk,0,0,&ptr);require(n>0&&ptr,"No state chunk");State s;s.bytes.assign((uint8_t*)ptr,(uint8_t*)ptr+n);size_t k=0;
 auto u32=[&](){require(k+4<=s.bytes.size(),"Truncated chunk");uint32_t v=0;for(int j=0;j<4;++j)v|=uint32_t(s.bytes[k++])<<(8*j);return v;};
 auto f32=[&](){uint32_t v=u32();float f;std::memcpy(&f,&v,4);return f;};
 require(s.bytes.size()>=12&&std::memcmp(s.bytes.data(),"MPCP",4)==0,"State magic");k=4;require(u32()==2,"State version");require(u32()==387,"State parameter count");
 for(int i=0;i<387;++i){
  require(k<s.bytes.size(),"Missing ID length");size_t len=s.bytes[k++];require(k+len<=s.bytes.size(),"Truncated ID");std::string id((char*)s.bytes.data()+k,len);k+=len;
  std::string expected=i<13?ids[i]:i==13?"out_l":i==14?"out_r":i<199?"ui_curve_"+std::to_string(i-15):i==199?"spectrum_mode":i<292?"ui_in_spectrum_"+std::to_string(i-200):i<384?"ui_out_spectrum_"+std::to_string(i-292):i==384?"input_gain":i==385?"in_l":"in_r";
  require(id==expected,"Wrong parameter ID/order");const float plain=f32(),normal=f32();require(std::isfinite(plain)&&std::isfinite(normal),"Nonfinite parameter state");
  if(i<13){s.plain[i]=plain;s.norm[i]=normal;require(normal==e->getParameter(e,i),"Normalized state/readback mismatch");}
  if(i==384){s.inputNorm=normal;require(normal==e->getParameter(e,i),"Input trim state/readback mismatch");}
  if(i==199)s.spectrumNorm=normal;
 }
 require(u32()==0,"Unexpected extra state");require(k==s.bytes.size(),"Unexpected trailing state");return s;
}
static bool samePersistent(const State& a,const State& b){return a.plain==b.plain&&a.norm==b.norm&&a.inputNorm==b.inputNorm&&a.spectrumNorm==b.spectrumNorm;}
static float norm(int i,float value){switch(i){case 0:return (value+30.f)/54.f;case 1:return (value+48.f)/48.f;case 2:case 4:case 10:case 11:case 12:return value;case 3:return std::log(value)/std::log(400.f);case 5:return (value+18.f)/36.f;case 6:return (value+12.f)/24.f;case 7:return value/100.f;case 8:return std::log(value/20.f)/std::log(1000.f);case 9:return value/2.f;default:return 0;}}
static void set(AEffect* e,int i,float plain){float v=std::clamp(norm(i,plain),0.f,1.f);e->setParameter(e,i,v);require(e->getParameter(e,i)==v,"set/get normalized mismatch");}
static focus::Parameters parameters(const State& s){focus::Parameters p;p.output=s.plain[0];p.threshold=s.plain[1];p.auto_gain=s.plain[2]>=.5f;p.speed=s.plain[3];p.knee=s.plain[4]>=.5f?focus::Knee::Soft:focus::Knee::Hard;p.priority=s.plain[5];p.tilt=s.plain[6];p.mix=s.plain[7];p.priority_freq=s.plain[8];p.priority_type=static_cast<focus::PriorityType>(int(std::lround(s.plain[9])));p.priority_on_off=s.plain[10]>=.5f;p.bypass=s.plain[11]>=.5f;return p;}
using Entry=AEffect*(*)(audioMasterCallback);
struct Plugin {
 AEffect* e=nullptr;explicit Plugin(Entry entry,int sr){hostRate=sr;hostBlock=512;e=entry(&host);require(e&&e->magic==kEffectMagic,"Bad AEffect");require(e->uniqueID==0x46517367,"UID changed");require(e->version==10000,"Native version is not 1.0.0");require(e->numParams==387&&e->numPrograms==4&&e->numInputs==2&&e->numOutputs==2,"Native inventory changed");require(e->resvd2==0&&e->object&&e->processReplacing,"Bad ABI fields");require(text(e,effGetVendorString)=="FreqHeads","Vendor changed");require(text(e,effGetEffectName)=="FOCUS Dynamics","Product changed");dispatch(e,effSetSampleRate,0,0,nullptr,float(sr));dispatch(e,effSetBlockSize,0,512);dispatch(e,effOpen);dispatch(e,effSetSampleRate,0,0,nullptr,float(sr));dispatch(e,effSetBlockSize,0,512);dispatch(e,effOpen);dispatch(e,effSetProgram,0,0);}
 void resume(){dispatch(e,effMainsChanged,0,1);float old=e->getParameter(e,0);e->setParameter(e,0,old<.5f?1.f:0.f);e->setParameter(e,0,old);dispatch(e,effStartProcess);}
 ~Plugin(){if(e){dispatch(e,effStopProcess);dispatch(e,effMainsChanged,0,0);dispatch(e,effClose);}}
};
struct Change {int index;float value;};
struct Event {int sample;std::vector<Change> changes;int action=0;}; //1save,2load,3resume
static std::vector<Event> events(int profile,int sr) {
 const int t=sr/4;
 std::vector<Event> r;
 auto add=[&](int n,std::initializer_list<Change> c){r.push_back({n,c,0});};
 if(profile==0){add(t+3,{{0,-9}});add(t+1031,{{0,6}});add(2*t+63,{{0,-24}});add(3*t+129,{{0,18}});add(4*t+187,{{0,0}});add(5*t+1,{{0,-3}});}
 if(profile==1){add(t+1,{{7,0}});add(2*t+63,{{7,37}});add(3*t+64,{{7,100}});add(4*t+65,{{7,13}});add(5*t+127,{{7,75}});add(6*t+129,{{7,100}});}
 if(profile==2||profile==3){add(t+3,{{2,1}});add(2*t+11,{{1,-21}});add(3*t+63,{{1,-27}});add(4*t+129,{{2,0}});add(5*t+193,{{1,-39},{2,1}});add(6*t+17,{{2,0}});}
 if(profile==4||profile==5){add(t+1,{{0,9},{7,35},{2,1}});add(2*t+63,{{0,-6},{7,83},{1,-27}});add(3*t+129,{{4,0},{0,12},{7,50}});add(4*t+187,{{2,0},{7,0}});add(5*t+3,{{0,24},{7,100}});add(6*t+57,{{0,-12},{7,70},{4,1},{2,1}});}
 if(profile==6){add(t+17,{{0,6},{7,40},{2,1},{4,0}});r.push_back({2*t+1,{},1});add(3*t+7,{{0,-18},{7,0},{2,0}});r.push_back({4*t+31,{},2});add(5*t+79,{{0,3},{7,85}});r.push_back({6*t+13,{},3});}
 if(profile==7){add(t+1,{{11,1}});add(2*t+63,{{0,12},{7,23},{2,1}});add(3*t+65,{{11,0}});add(4*t+193,{{0,-9},{7,100},{2,0}});add(5*t+17,{{11,1}});add(6*t+3,{{11,0}});}
 std::sort(r.begin(),r.end(),[](const Event&a,const Event&b){return a.sample<b.sample;});return r;
}
struct Row {int rate,profile,pattern;bool inplace;double maxError=0,relative=0,peak=0;long long samples=0;int events=0,parameterChanges=0,stateRestores=0,resumes=0;bool pass=false;};
static Row render(Entry entry,int sr,int profile,int pattern,bool inplace) {
 Plugin plug(entry,sr);auto* e=plug.e;for(auto c:std::vector<Change>{{0,0},{1,profile==0?0.f:-24.f},{2,0},{3,10},{4,profile==3?0.f:1.f},{5,0},{6,0},{7,100},{8,1000},{9,0},{10,0},{11,0},{12,0}})set(e,c.index,c.value);
 if(profile==5){set(e,0,24);set(e,1,-36);set(e,7,60);}
 plug.resume();focus::Dynamics core;core.prepare(float(sr));auto p=parameters(state(e));require(e->initialDelay==core.latencySamples(),"Latency differs from core");int delay=e->initialDelay,total=2*sr+2*delay;auto ev=events(profile,sr);size_t ei=0;int offset=0,block=0;State saved;Row row{sr,profile,pattern,inplace};double diff2=0,reference2=0;
 std::array<float,512> il{},ir{},ol{},orr{},el{},er{};
 // Dynamics::process consumes a delivered image, not the latest requested controls.
 // Match the native adapter globally: hold the last active image through Bypass.
 focus::Parameters delivered{};
 focus::Dynamics::DeliveredOutputTarget deliveredOutput{};
 while(offset<total){
  while(ei<ev.size()&&ev[ei].sample==offset){const auto& v=ev[ei++];for(auto c:v.changes){set(e,c.index,c.value);++row.parameterChanges;}if(v.action==1)saved=state(e);if(v.action==2){require(!saved.bytes.empty(),"State not saved");require(dispatch(e,effSetChunk,0,saved.bytes.size(),saved.bytes.data())==1,"State load failed");State after=state(e);require(samePersistent(after,saved),"Persistent controls differ after restore");core.reset();delivered={};deliveredOutput={};++row.stateRestores;}if(v.action==3){dispatch(e,effMainsChanged,0,0);dispatch(e,effMainsChanged,0,1);core.reset();delivered={};deliveredOutput={};++row.resumes;}p=parameters(state(e));++row.events;}
  static const int irregular[]={1,37,63,129,511,19,256};int count=pattern==0?128:irregular[block%7];count=std::min(count,total-offset);if(ei<ev.size())count=std::min(count,ev[ei].sample-offset);require(count>0,"Nonpositive block");
  for(int i=0;i<count;++i){double t=double(offset+i)/sr;float a=offset+i<2*sr?float(.27*std::sin(6.283185307179586*1000*t)+.06*std::sin(6.283185307179586*113*t)):0;float b=offset+i<2*sr?float(.22*std::sin(6.283185307179586*311*t)+.08*std::sin(6.283185307179586*3200*t+.2)):0;if(profile==5){a*=2.7f;b*=2.7f;}il[i]=el[i]=a;ir[i]=er[i]=b;ol[i]=orr[i]=17.f;}
  float* ins[]={il.data(),ir.data()};float* outs[]={inplace?il.data():ol.data(),inplace?ir.data():orr.data()};e->processReplacing(e,ins,outs,count);auto image=p;if(p.bypass){image=delivered;image.bypass=true;}else{delivered=p;deliveredOutput=core.outputTarget(p.output);}core.process(el.data(),er.data(),count,image,deliveredOutput);
  for(int i=0;i<count;++i)for(int c=0;c<2;++c){float a=outs[c][i],b=c?er[i]:el[i];require(std::isfinite(a)&&std::isfinite(b),"Nonfinite audio");double d=double(a)-b;row.maxError=std::max(row.maxError,std::abs(d));row.peak=std::max(row.peak,double(std::abs(a)));diff2+=d*d;reference2+=double(b)*b;++row.samples;}
  offset+=count;++block;
 }
 row.relative=std::sqrt(diff2/std::max(reference2,1e-30));row.pass=row.maxError<=1e-5&&row.relative<=1e-5;return row;
}
static void metadata(Entry entry,int sr,std::ostream& o) {
 Plugin p(entry,sr);auto* e=p.e;State defaults=state(e);const std::array<float,13> expected={0,0,1,10,1,0,0,100,1000,0,1,0,0};double maxDefaultError=0,maxEndpointError=0;
 for(int i=0;i<13;++i){maxDefaultError=std::max(maxDefaultError,double(std::abs(defaults.plain[i]-expected[i])));require(std::abs(defaults.plain[i]-expected[i])<=std::max(3e-6f,3e-6f*std::abs(expected[i])),"Default contract mismatch");require((dispatch(e,effCanBeAutomated,i)!=0)==(i<12),"Automatable contract mismatch");}
 const std::array<float,13> lo={-30,-48,0,1,0,-18,-12,0,20,0,0,0,0},hi={24,0,1,400,1,18,12,100,20000,2,1,1,1};
 // Quick Match is a momentary action: its readback and saved value return to zero instead of latching.
 for(int i=0;i<13;++i)for(float n:{0.f,.5f,1.f}){e->setParameter(e,i,n);State s=state(e);float expect=lo[i]+n*(hi[i]-lo[i]);if(i==3||i==8)expect=lo[i]*std::pow(hi[i]/lo[i],n);if(i==2||i==4||i>=9)expect=std::round(expect);if(i==12)expect=0.f;double d=std::abs(double(s.plain[i])-expect);maxEndpointError=std::max(maxEndpointError,d);require(d<=std::max(3e-6,3e-6*std::abs(double(expect))),"Range/curve contract mismatch");}
 require(dispatch(e,effSetChunk,0,defaults.bytes.size(),defaults.bytes.data())==1,"Default state restore failed");require(samePersistent(state(e),defaults),"Default persistent state mismatch");p.resume();int delay=focus::Dynamics::latencyForSampleRate(float(sr));require(e->initialDelay==delay,"Reported latency mismatch");const int impulse=4096,length=impulse+delay+1024;std::vector<float> l(length),r(length);l[impulse]=r[impulse]=.25f;
 for(int n=0;n<length;n+=128){float* x[]={l.data()+n,r.data()+n};e->processReplacing(e,x,x,std::min(128,length-n));}
 auto at=std::max_element(l.begin(),l.end(),[](float a,float b){return std::abs(a)<std::abs(b);});int observed=int(at-l.begin())-impulse;require(observed==delay,"Measured impulse latency mismatch");
 o<<"{\"rate\":"<<sr<<",\"uid\":\"FQsg\",\"version\":"<<e->version<<",\"vendor\":"<<quote(text(e,effGetVendorString))<<",\"product\":"<<quote(text(e,effGetEffectName))<<",\"parameters\":387,\"programs\":4,\"latency_reported\":"<<e->initialDelay<<",\"latency_measured\":"<<observed<<",\"chunk_bytes\":"<<defaults.bytes.size()<<",\"chunk_version\":2,\"persistent_state_identical\":true,\"live_monitor_bytes_may_change\":true,\"all387_ids_order_verified\":true,\"defaults_max_plain_error\":"<<maxDefaultError<<",\"endpoint_curve_max_plain_error\":"<<maxEndpointError<<",\"quick_match_nonautomatable\":true}";
}
int main(int argc,char** argv){try{require(argc==2,"Usage: native_automation plugin.dylib");void* lib=dlopen(argv[1],RTLD_NOW|RTLD_LOCAL);if(!lib){const char* err=dlerror();throw std::runtime_error(err?err:"dlopen failed");}auto entry=reinterpret_cast<Entry>(dlsym(lib,"VSTPluginMain"));require(entry,"Missing VSTPluginMain");std::cout<<std::setprecision(17)<<"{\"host\":\"actual VST2 ABI dlopen/processReplacing; no CAPI or source-included adapter\",\"reference_contract\":\"Native adapter delivered image: last active Parameters and DeliveredOutputTarget held through ordinary Bypass; both cleared at existing reference-core reset boundaries. Finite native/core interoperability; no IDX identity claim.\",\"metadata\":[";bool first=true;for(int sr:{44100,48000,96000}){if(!first)std::cout<<',';first=false;metadata(entry,sr,std::cout);}std::cout<<"],\"comparisons\":[";first=true;int fails=0;double maxError=0,maxRelative=0;for(int sr:{44100,48000,96000})for(int profile=0;profile<8;++profile)for(int pattern=0;pattern<2;++pattern)for(bool inplace:{false,true}){Row r=render(entry,sr,profile,pattern,inplace);if(!first)std::cout<<',';first=false;std::cout<<"{\"rate\":"<<r.rate<<",\"profile\":"<<r.profile<<",\"block_pattern\":"<<quote(pattern?"1,37,63,129,511,19,256":"128")<<",\"in_place\":"<<(r.inplace?"true":"false")<<",\"compared_channel_samples\":"<<r.samples<<",\"timeline_events\":"<<r.events<<",\"parameter_set_calls\":"<<r.parameterChanges<<",\"state_restore_events\":"<<r.stateRestores<<",\"resume_reset_events\":"<<r.resumes<<",\"maximum_absolute_error\":"<<r.maxError<<",\"relative_rms_error\":"<<r.relative<<",\"maximum_wrapper_peak\":"<<r.peak<<",\"pass\":"<<(r.pass?"true":"false")<<'}';maxError=std::max(maxError,r.maxError);maxRelative=std::max(maxRelative,r.relative);fails+=!r.pass;}
 std::cout<<"],\"summary\":{\"comparisons\":96,\"failures\":"<<fails<<",\"maximum_absolute_error\":"<<maxError<<",\"maximum_relative_rms_error\":"<<maxRelative<<",\"io_changed_callbacks\":"<<ioChanged<<",\"all_pass\":"<<(fails?"false":"true")<<"}}\n";dlclose(lib);return fails?1:0;}catch(const std::exception& e){std::cerr<<e.what()<<'\n';return 2;}}
