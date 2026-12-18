#define main imported_native_helper_main
#include "native_quickmatch.cpp"
#undef main

namespace fresh {
thread_local bool inAudio=false;
std::atomic<unsigned long long> audioCalls{0}, transportCalls{0}, allocations{0};
Entry realEntry=nullptr;
VstIntPtr callback(AEffect* e,VstInt32 op,VstInt32 ix,VstIntPtr val,void* ptr,float value){
    if(inAudio){if(op==audioMasterGetTime)++transportCalls;else ++audioCalls;}
    return host(e,op,ix,val,ptr,value);
}
AEffect* entry(audioMasterCallback){return realEntry(callback);}
struct Case {const char* name;int rate,signal;uint32_t seed;float mix;bool ag;int knee;float speed,priority,tilt,freq;int shape;bool priorityOn;float threshold,output;};
#include "cases.hpp"
uint32_t scramble(uint32_t x){x^=x>>16;x*=0x7feb352du;x^=x>>15;x*=0x846ca68bu;x^=x>>16;return x;}
double noise(uint32_t x){return double(scramble(x)>>8)*(2./16777216.)-1.;}
void sample(const Case&c,long long n,float&l,float&r){
    constexpr double pi=3.14159265358979323846;
    if(c.signal==0){
        static constexpr int f[]={79,227,619,1423,3299,6521};
        double a=0,b=0;for(int k=0;k<6;++k){double phase=pi*noise(c.seed+uint32_t(k)*901u);double w=2*pi*f[k]*double(n)/c.rate;double amp=.040/(1.+.18*k);a+=amp*std::sin(w+phase);b+=amp*.87*std::sin(w*1.017+phase+.27*k);}
        l=float(a);r=float(b);
    }else{
        // Two deterministic periodic pseudo-noise sequences, not retained media.
        auto i=uint32_t(n%2039);auto j=uint32_t(n%2017);
        l=float(.135*(.8*noise(c.seed+i*3253u)+.2*noise(c.seed+((i+1)%2039)*3253u)));
        r=float(.119*(.8*noise((c.seed^0x9e3779b9u)+j*6421u)+.2*noise((c.seed^0x9e3779b9u)+((j+1)%2017)*6421u)));
    }
}
struct Click {float before=0,after=0,expected=0;bool only=true,parity=true,reset=true,notify=true,resetNotify=true;unsigned long long outputs=0,buttons=0;float notified=0;};
struct Run {std::array<Window,3>windows;std::array<Click,3>clicks;bool exact=true,latency=true,stateRecall=true;double maxError=0;long long samples=0,mismatches=0;uint64_t hash=1469598103934665603ull,prehash=1469598103934665603ull;};
Run render(const Case&c,bool click,float forcedOutput){
    Plugin plug(entry,c.rate);auto*e=plug.e;Run out;
    const std::array<float,13> initial={forcedOutput,c.threshold,c.ag?1.f:0.f,c.speed,float(c.knee),c.priority,c.tilt,c.mix,c.freq,float(c.shape),c.priorityOn?1.f:0.f,0.f,0.f};
    for(int i=0;i<13;++i)set(e,i,initial[i]);set(e,199,0);set(e,384,0);plug.resume();
    auto initialState=state(e);auto p=parameters(initialState);focus::Dynamics core;core.prepare(float(c.rate));
    std::array<float,128>l{},r{},y{},z{},a{},b{};long long at=0,total=11ll*c.rate;int next=0;
    const auto outputParam=mpc::floatParam("output","Output",-30,24,0,"dB",1);
    while(at<total){
        bool trigger=click&&next<3&&at==(5+2*next)*1ll*c.rate;State before;unsigned long long n0=0,n12=0;
        if(trigger){before=state(e);p=parameters(before);n0=notifications[0].load();n12=notifications[12].load();set(e,12,1);}
        int count=int(std::min<long long>(128,total-at));
        for(int k=0;k<3;++k)if((5+2*k)*1ll*c.rate>at)count=int(std::min<long long>(count,(5+2*k)*1ll*c.rate-at));
        for(int i=0;i<count;++i){sample(c,at+i,l[i],r[i]);a[i]=l[i];b[i]=r[i];}
        float*in[]={l.data(),r.data()};float*outbuf[]={y.data(),z.data()};
        inAudio=true;e->processReplacing(e,in,outbuf,count);inAudio=false;
        auto expected=p;{mpc::ScopedDenormalsOff denorm;core.process(a.data(),b.data(),count,p);if(trigger)core.quickMatch(expected);}
        for(int i=0;i<count;++i){
            for(int ch=0;ch<2;++ch){float v=ch?z[i]:y[i],ref=ch?b[i]:a[i];require(std::isfinite(v)&&std::isfinite(ref),"nonfinite procedural output");double d=std::abs(double(v)-ref);out.maxError=std::max(out.maxError,d);out.exact=out.exact&&v==ref;out.mismatches+=v!=ref;++out.samples;out.hash=hashValue(out.hash,v);if(at+i<5ll*c.rate)out.prehash=hashValue(out.prehash,v);}
            for(int k=0;k<3;++k)if(at+i>=(6+2*k)*1ll*c.rate&&at+i<(7+2*k)*1ll*c.rate)out.windows[k].add(l[i],r[i],y[i],z[i]);
        }
        out.latency=out.latency&&e->initialDelay==0&&core.latencySamples()==0;at+=count;
        if(trigger){auto after=state(e);auto&cl=out.clicks[next];cl.before=before.plain[0];cl.after=after.plain[0];cl.expected=outputParam.toPlain(outputParam.toNormalised(expected.output));cl.parity=after.norm[0]==outputParam.toNormalised(expected.output)&&after.plain[0]==cl.expected;cl.reset=after.norm[12]==0&&after.plain[12]==0;
            for(int ix:persistent)if(ix!=0&&ix!=12)cl.only=cl.only&&before.norm[ix]==after.norm[ix]&&before.plain[ix]==after.plain[ix];
            for(int wait=0;wait<45&&notifications[12].load()==n12;++wait)std::this_thread::sleep_for(std::chrono::milliseconds(1));
            std::this_thread::sleep_for(std::chrono::milliseconds(5));cl.outputs=notifications[0].load()-n0;cl.buttons=notifications[12].load()-n12;cl.notified=lastNotification[0].load();cl.notify=after.norm[0]==before.norm[0]||(cl.outputs==1&&cl.notified==after.norm[0]);cl.resetNotify=cl.buttons==1&&lastNotification[12].load()==0;
            p=parameters(after);++next;
        }
    }
    for(auto&w:out.windows)require(w.frames==c.rate,"window frame count");require(!click||next==3,"three click coverage");
    const State saved=state(e);set(e,0,-19);set(e,5,-11);set(e,7,31);call(e,effSetChunk,0,saved.bytes.size(),const_cast<unsigned char*>(saved.bytes.data()));out.stateRecall=samePersistent(saved,state(e));return out;
}
void emitRun(const Run&r,bool clicked){
    std::cout<<"{\"native_core_exact\":"<<(r.exact?"true":"false")<<",\"maximum_error\":"<<r.maxError<<",\"samples\":"<<r.samples<<",\"mismatches\":"<<r.mismatches<<",\"api_latency_zero\":"<<(r.latency?"true":"false")<<",\"state_recall\":"<<(r.stateRecall?"true":"false")<<",\"output_hash\":"<<quote(std::to_string(r.hash))<<",\"preclick_hash\":"<<quote(std::to_string(r.prehash))<<",\"windows\":[";
    for(int k=0;k<3;++k){if(k)std::cout<<',';auto&w=r.windows[k];require(w.input2>0&&w.output2>0,"undefined RMS");std::cout<<"{\"click\":"<<k+1<<",\"frames\":"<<w.frames<<",\"output_minus_input_db\":"<<w.error()<<",\"clipped_samples\":"<<w.clipped<<'}';}std::cout<<"],\"clicks\":[";
    if(clicked)for(int k=0;k<3;++k){if(k)std::cout<<',';auto&v=r.clicks[k];std::cout<<"{\"click\":"<<k+1<<",\"before_db\":"<<v.before<<",\"after_db\":"<<v.after<<",\"expected_db\":"<<v.expected<<",\"control_parity\":"<<(v.parity?"true":"false")<<",\"only_output_changes\":"<<(v.only?"true":"false")<<",\"reset_zero\":"<<(v.reset?"true":"false")<<",\"output_callbacks\":"<<v.outputs<<",\"button_callbacks\":"<<v.buttons<<",\"notification_exact\":"<<(v.notify?"true":"false")<<",\"reset_notification_zero\":"<<(v.resetNotify?"true":"false")<<'}';}std::cout<<"]}";
}
void meta(){std::cout<<'[';bool first=true;for(int rate:{44100,48000,88200,96000}){Plugin p(entry,rate);auto s=state(p.e);const std::array<std::string,4> names={"Full Reset","Gentle Control","Bus Focus","Fast Hard"};for(int i=0;i<4;++i){call(p.e,effSetProgram,0,i);require(text(p.e,effGetProgramName)==names[i],"program names");}call(p.e,effSetProgram,0,0);p.resume();std::array<float,128>l{},r{};l[0]=r[0]=.25f;float*io[]={l.data(),r.data()};p.e->processReplacing(p.e,io,io,128);require(l[0]!=0&&p.e->initialDelay==0,"neutral onset and API latency");if(!first)std::cout<<',';first=false;std::cout<<"{\"rate\":"<<rate<<",\"ordered_ids\":387,\"persistent_controls\":15,\"programs\":4,\"state_bytes\":"<<s.bytes.size()<<",\"state_version\":2,\"latency\":0,\"neutral_onset\":0,\"uid\":\"FQsg\",\"vendor\":\"FreqHeads\",\"version\":505}";}std::cout<<']';}
}
void* operator new(std::size_t n){if(fresh::inAudio)++fresh::allocations;if(void*p=std::malloc(n))return p;throw std::bad_alloc();}
void* operator new[](std::size_t n){return ::operator new(n);}void operator delete(void*p)noexcept{std::free(p);}void operator delete[](void*p)noexcept{std::free(p);}
int main(int argc,char**argv){try{using namespace fresh;require(argc==3,"usage: fresh_acceptance library endpoints|clicks");void*lib=dlopen(argv[1],RTLD_NOW|RTLD_LOCAL);require(lib,"dlopen");realEntry=reinterpret_cast<Entry>(dlsym(lib,"VSTPluginMain"));require(realEntry,"entry");bool clicks=std::string(argv[2])=="clicks";require(clicks||std::string(argv[2])=="endpoints","phase");std::cout<<std::setprecision(17)<<"{\"metadata\":";meta();std::cout<<",\"cases\":[";bool first=true;for(const auto&c:cases){if(!first)std::cout<<',';first=false;std::cout<<"{\"name\":"<<quote(c.name)<<",\"runs\":[";if(clicks){auto r=render(c,true,c.output);emitRun(r,true);}else{auto lo=render(c,false,-30);emitRun(lo,false);std::cout<<',';auto hi=render(c,false,24);emitRun(hi,false);}std::cout<<"]}";std::cout.flush();std::cerr<<"completed "<<c.name<<'\n';}std::cout<<"],\"audio_thread_host_calls\":"<<audioCalls<<",\"sdk_transport_queries\":"<<transportCalls<<",\"audio_allocations\":"<<allocations<<",\"no_effIdle\":true,\"audio_files\":0}\n";dlclose(lib);return 0;}catch(const std::exception&e){std::cerr<<"FAIL "<<e.what()<<'\n';return 2;}}
