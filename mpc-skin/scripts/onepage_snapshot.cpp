// Snapshot public native parameters after processing original generated audio.
#include "mpc_vst2_abi.h"
#include <dlfcn.h>
#include <array>
#include <cmath>
#include <chrono>
#include <thread>
#include <cstring>
#include <iostream>
#include <iomanip>
#include <stdexcept>
static VstIntPtr host(AEffect*,VstInt32 op,VstInt32,VstIntPtr,void*,float){if(op==audioMasterVersion)return 2400;if(op==audioMasterGetSampleRate)return 48000;if(op==audioMasterGetBlockSize)return 128;return 0;}
static std::string quote(const char* p){std::string r="\"";for(;*p;++p){if(*p=='"'||*p=='\\')r+='\\';r+=*p;}return r+'"';}
int main(int argc,char** argv){try {
 if(argc!=2)throw std::runtime_error("plugin path required");
 void* lib=dlopen(argv[1],RTLD_NOW|RTLD_LOCAL);if(!lib)throw std::runtime_error(dlerror());
 using Entry=AEffect*(*)(audioMasterCallback);auto entry=reinterpret_cast<Entry>(dlsym(lib,"VSTPluginMain"));if(!entry)throw std::runtime_error("no entry point");auto* e=entry(host);
 auto call=[&](int op,int i=0,VstIntPtr v=0,void* ptr=nullptr,float x=0){return e->dispatcher(e,op,i,v,ptr,x);};
 call(effSetSampleRate,0,0,nullptr,48000);call(effSetBlockSize,0,128);call(effOpen);call(effSetProgram,0,0);call(effMainsChanged,0,1);call(effStartProcess);
 auto set=[&](int i,float n){e->setParameter(e,i,n);};set(0,30.f/54.f);set(1,.5f);set(2,0);set(5,24.f/36.f);set(6,15.f/24.f);set(199,.5f);set(384,30.f/54.f);
 std::array<float,128> l{},r{},ol{},orr{};float* input[]={l.data(),r.data()};float* output[]={ol.data(),orr.data()};
 for(int block=0;block<600;++block){for(int i=0;i<128;++i){const double t=double(block*128+i)/48000.;l[i]=float(.14*std::sin(6.28318530718*110*t)+.12*std::sin(6.28318530718*733*t)+.07*std::sin(6.28318530718*3100*t));r[i]=float(.13*std::sin(6.28318530718*157*t)+.11*std::sin(6.28318530718*1100*t)+.06*std::sin(6.28318530718*6800*t));}e->processReplacing(e,input,output,128);std::this_thread::sleep_for(std::chrono::milliseconds(1));}
 std::this_thread::sleep_for(std::chrono::milliseconds(50));std::cout<<std::setprecision(9)<<"{\"source\":\"actual native plugin, original generated stereo tones,48000Hz\",\"params\":[";
 for(int i=0;i<e->numParams;++i){char b[256]={};call(effGetParamDisplay,i,0,b);if(i)std::cout<<',';std::cout<<"{\"index\":"<<i<<",\"normalized\":"<<e->getParameter(e,i)<<",\"display\":"<<quote(b)<<'}';}
 std::cout<<"]}\n";call(effStopProcess);call(effMainsChanged,0,0);call(effClose);dlclose(lib);return 0;
}catch(const std::exception& e){std::cerr<<e.what()<<'\n';return 1;}}
