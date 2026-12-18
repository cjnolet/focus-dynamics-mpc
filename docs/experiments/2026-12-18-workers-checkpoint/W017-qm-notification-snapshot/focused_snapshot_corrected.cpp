#define main imported_w012_main
#include "native_quickmatch.cpp"
#undef main
#include <focus/spectrum_analyzer.hpp>
// White-box only: compile exact frozen wrapper unchanged, expose mailbox/drain.
#define private public
#include "source/mpc/plugins/FOCUS Dynamics/src/FOCUSDynamics.cpp"
#undef private

namespace focus_test {
thread_local bool audioCaller=false;
std::atomic<unsigned long long> audioHostCalls{0}, audioTransportQueries{0}, rtAllocations{0};
struct Event { int index=0; float value=0,readback=0; bool audio=false; };
std::array<Event,32768> events{};
std::atomic<unsigned> count{0};
std::atomic<bool> capture{false},armGate{false},blocked{false},releaseGate{false};
VstIntPtr callback(AEffect* e,VstInt32 op,VstInt32 index,VstIntPtr,void* ptr,float value) {
    if(audioCaller){if(op==audioMasterGetTime)++audioTransportQueries;else ++audioHostCalls;}
    if(op==audioMasterVersion)return 2400;
    if(op==audioMasterGetSampleRate)return VstIntPtr(hostRate);
    if(op==audioMasterGetBlockSize)return 512;
    if(op==audioMasterGetVendorString || op==audioMasterGetProductString){if(ptr)std::strcpy(static_cast<char*>(ptr),"W017 owned snapshot host");return 1;}
    if(op==audioMasterAutomate && index==13 && armGate.exchange(false)) {
        blocked.store(true,std::memory_order_release);
        while(!releaseGate.load(std::memory_order_acquire))std::this_thread::yield();
    }
    if(op==audioMasterAutomate && (index==0 || index==12) && capture.load()) {
        const auto n=count.load();
        if(n>=events.size())std::abort();
        events[n]={index,value,e->getParameter(e,index),audioCaller};
        count.store(n+1,std::memory_order_release);
    }
    return 0;
}
struct Owned {
    AEffect* e=nullptr; FOCUSDynamics* p=nullptr;
    explicit Owned(int rate){hostRate=rate;e=VSTPluginMain(callback);require(e,"entry");p=static_cast<FOCUSDynamics*>(e->object);call(e,effSetSampleRate,0,0,nullptr,float(rate));call(e,effSetBlockSize,0,512);call(e,effOpen);call(e,effMainsChanged,0,1);}
    void stopWorker(){p->stopMeters.store(true,std::memory_order_release);if(p->meterThread.joinable())p->meterThread.join();}
    void close(){if(e){call(e,effMainsChanged,0,0);call(e,effClose);e=nullptr;p=nullptr;}}
    ~Owned(){close();}
};
void pause(int ms){std::this_thread::sleep_for(std::chrono::milliseconds(ms));}
template<class F>void waitFor(F fn,const char* label){for(int i=0;i<2000&&!fn();++i)pause(1);require(fn(),label);}
std::uint32_t bits(float f){std::uint32_t v;std::memcpy(&v,&f,4);return v;}
float unpack(std::uint64_t v){auto u=std::uint32_t(v);float f;std::memcpy(&f,&u,4);return f;}
struct Totals {unsigned long long drains=0,outputs=0,resets=0,getterDifferences=0,blocks=0,stateLoads=0,actualBurstClicks=0,closeCycles=0;};
void checkEvents(std::uint64_t snapshot,unsigned begin,unsigned end,Totals& t){
    const bool pending=(snapshot & FOCUSDynamics::MatchReset)!=0,changed=(snapshot & FOCUSDynamics::MatchOutput)!=0;
    const unsigned expected=pending?(changed?2:1):0;
    require(end-begin==expected,"drain event count");
    if(pending){
        ++t.drains;
        if(changed){auto& ev=events[begin++];require(ev.index==0 && bits(ev.value)==std::uint32_t(snapshot),"Output callback differs from published snapshot");require(!ev.audio,"Output on audio thread");++t.outputs;t.getterDifferences+=ev.value!=ev.readback;}
        auto& ev=events[begin];require(ev.index==12&&ev.value==0.f,"QuickMatch callback is not exact zero");require(!ev.audio,"reset on audio thread");++t.resets;t.getterDifferences+=ev.value!=ev.readback;
    }
}
void process(Owned& o,int frames,int rate,int& sample){
    std::array<float,128> l{},r{};
    for(int i=0;i<frames;++i){l[i]=float(.1*std::sin(2.*3.141592653589793*997*(sample+i)/rate));r[i]=l[i]*.7f;}
    float* io[]={l.data(),r.data()};audioCaller=true;o.e->processReplacing(o.e,io,io,frames);audioCaller=false;sample+=frames;
    for(int i=0;i<frames;++i)require(std::isfinite(l[i])&&std::isfinite(r[i]),"nonfinite focus scratch");
}
void deterministic(int rate,Totals& t){
    Owned o(rate);o.stopWorker();count.store(0);capture.store(true);
    // Every batch includes changes followed by a no-change latest click.
    for(int batch=0;batch<40;++batch){
        for(int click=0;click<20;++click)o.p->publishMatchSnapshot(float(1+batch*20+click)/1000.f,click!=19);
        const auto expected=o.p->matchNotifications.load(std::memory_order_acquire);
        require((expected & FOCUSDynamics::MatchOutput)!=0,"coalescing lost an earlier changed flag");
        o.e->setParameter(o.e,0,.99f);o.e->setParameter(o.e,12,1.f);
        unsigned begin=count.load();std::uint64_t snapshot=0;
        std::thread worker([&]{snapshot=o.p->publishMatchNotifications();});worker.join();
        require(snapshot==expected,"deterministic latest snapshot mismatch");
        checkEvents(snapshot,begin,count.load(),t);
        require(o.p->publishMatchNotifications()==0,"empty drain did not clear pending");
    }
    o.p->publishMatchSnapshot(.25f,false);unsigned begin=count.load();std::uint64_t snapshot=0;
    std::thread worker([&]{snapshot=o.p->publishMatchNotifications();});worker.join();checkEvents(snapshot,begin,count.load(),t);
    require(!(snapshot & FOCUSDynamics::MatchOutput),"unchanged-only click generated Output event");
    capture.store(false);
}
void concurrent(int rate,Totals& t){
    Owned o(rate);o.stopWorker();set(o.e,1,-18);set(o.e,2,0);count.store(0);capture.store(true);
    std::atomic<bool> done{false},pauseWriter{false},writerPaused{false};
    std::atomic<unsigned long long> drainCount{0},outCount{0},resetCount{0},differences{0};
    std::atomic<bool> drainerFailed{false};
    std::thread writer([&]{unsigned n=0;while(!done.load()){
        if(pauseWriter.load()){writerPaused.store(true);while(pauseWriter.load()&&!done.load())std::this_thread::yield();writerPaused.store(false);continue;}
        o.e->setParameter(o.e,5,normal(5,float(n%37)-18));o.e->setParameter(o.e,0,float(n%1001)/1000.f);o.e->setParameter(o.e,12,1.f);++n;
    }});
    std::thread drainer([&]{try{Totals local;while(!done.load()){
        unsigned begin=count.load();auto snapshot=o.p->publishMatchNotifications();checkEvents(snapshot,begin,count.load(),local);std::this_thread::yield();
    }unsigned begin=count.load();auto snapshot=o.p->publishMatchNotifications();checkEvents(snapshot,begin,count.load(),local);
    drainCount=local.drains;outCount=local.outputs;resetCount=local.resets;differences=local.getterDifferences;
    }catch(...){drainerFailed=true;}});
    int sample=0;
    try{
        for(int block=0;block<2400;++block){process(o,128,rate,sample);++t.blocks;
            if(block%200==0){pauseWriter.store(true);waitFor([&]{return writerPaused.load();},"writer pause");auto saved=state(o.e);call(o.e,effSetChunk,0,saved.bytes.size(),saved.bytes.data());call(o.e,effMainsChanged,0,1);require(samePersistent(saved,state(o.e)),"serialized state restore");++t.stateLoads;pauseWriter.store(false);waitFor([&]{return !writerPaused.load();},"writer resume");}
        }
    }catch(...){done=true;pauseWriter=false;writer.join();drainer.join();throw;}
    done=true;pauseWriter=false;writer.join();drainer.join();require(!drainerFailed,"concurrent snapshot gate failure");
    t.drains+=drainCount;t.outputs+=outCount;t.resets+=resetCount;t.getterDifferences+=differences;
    // Once writes stop, consume one final real click and compare final readback.
    o.e->setParameter(o.e,12,1.f);process(o,128,rate,sample);
    unsigned begin=count.load();std::uint64_t snapshot=0;std::thread finalWorker([&]{snapshot=o.p->publishMatchNotifications();});finalWorker.join();checkEvents(snapshot,begin,count.load(),t);
    require(snapshot & FOCUSDynamics::MatchReset,"final click not consumed");
    require(bits(o.e->getParameter(o.e,0))==std::uint32_t(snapshot)&&o.e->getParameter(o.e,12)==0.f,"quiescent final getter/reset");capture.store(false);
}
void joinedBurstAndClose(int rate,Totals& t){
    Owned o(rate);set(o.e,1,-18);set(o.e,2,0);int sample=0;
    for(int n=0;n<rate;n+=128)process(o,std::min(128,rate-n),rate,sample);
    releaseGate=false;blocked=false;armGate=true;process(o,128,rate,sample);waitFor([]{return blocked.load();},"joined worker gate");
    count=0;capture=true;
    try{for(int click=0;click<20;++click){o.e->setParameter(o.e,12,1.f);process(o,128,rate,sample);++t.actualBurstClicks;}
        auto expected=o.p->matchNotifications.load(std::memory_order_acquire);
        require(expected & FOCUSDynamics::MatchReset,"actual burst missing snapshot");
        require(bits(o.e->getParameter(o.e,0))==std::uint32_t(expected)&&o.e->getParameter(o.e,12)==0.f,"actual burst final getters");
        releaseGate=true;waitFor([&]{return count.load()>=(expected & FOCUSDynamics::MatchOutput?2u:1u);},"joined callbacks");
        o.stopWorker();checkEvents(expected,0,count.load(),t);
    }catch(...){releaseGate=true;throw;}
    o.close();auto closed=count.load();pause(75);require(count.load()==closed,"callback after close");capture=false;++t.closeCycles;
    for(int cycle=0;cycle<4;++cycle){Owned pending(rate);int at=0;pending.e->setParameter(pending.e,12,1.f);process(pending,128,rate,at);capture=true;pending.close();auto end=count.load();pause(40);require(count.load()==end,"pending close callback after destruction");capture=false;++t.closeCycles;}
}
}
void* operator new(std::size_t n){if(focus_test::audioCaller)++focus_test::rtAllocations;if(void* p=std::malloc(n))return p;throw std::bad_alloc();}
void* operator new[](std::size_t n){return ::operator new(n);}
void operator delete(void* p)noexcept{std::free(p);}void operator delete[](void* p)noexcept{std::free(p);}
int main(){try{using namespace focus_test;Totals t;for(int rate:{44100,48000,96000}){deterministic(rate,t);concurrent(rate,t);joinedBurstAndClose(rate,t);}require(audioHostCalls==0,"audio-thread host call");require(rtAllocations==0,"audio-thread allocation");require(t.getterDifferences>0,"did not exercise getter/snapshot divergence");std::cout<<"{\"all_pass\":true,\"rates\":3,\"deterministic_bursts\":120,\"deterministic_publications\":2403,\"concurrent_audio_blocks\":"<<t.blocks<<",\"serialized_state_loads\":"<<t.stateLoads<<",\"drained_snapshots\":"<<t.drains<<",\"Output_callbacks\":"<<t.outputs<<",\"QuickMatch_exact_zero_callbacks\":"<<t.resets<<",\"legitimate_getter_differences\":"<<t.getterDifferences<<",\"actual_burst_clicks\":"<<t.actualBurstClicks<<",\"close_cycles\":"<<t.closeCycles<<",\"after_close_callbacks\":0,\"audio_host_calls\":"<<audioHostCalls<<",\"existing_sdk_audio_transport_queries\":"<<audioTransportQueries<<",\"audio_allocations\":"<<rtAllocations<<"}\n";return 0;}catch(const std::exception& e){std::cerr<<"FOCUSED_FAILURE "<<e.what()<<'\n';return 2;}}
