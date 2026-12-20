#ifdef NDEBUG
#undef NDEBUG
#endif
#include <array>
#include <atomic>
#include <cassert>
#include <chrono>
#include <cstdio>
#include <cstring>
#include <thread>
#include <vector>
#include "../mpc/plugins/Focus DX/src/FocusDynamics.cpp"

static std::atomic<bool> echoEnabled{false},echoAttempted{false};
struct FocusQuickMatchTestAccess {
    static auto frequency(const FocusDynamics& p){return p.frequencyAuthority.read(1);}
    static auto epoch(const FocusDynamics& p){return p.sharedIngress.writerSnapshot().epoch;}
    static float sdkFrequency(const FocusDynamics& p){return focus::nativePriorityFrequency(p.mpc::Plugin::getNormalised(8));}
    static auto errors(const FocusDynamics& p){return p.deliveryFailures.load();}
    static bool notificationOverlap(FocusDynamics& p) {
        const auto old=p.controlWriterRejections.load(),epochBefore=epoch(p),tokenBefore=frequency(p).token;
        bool saw=false;
        {
            FocusDynamics::ControlOperation operation(p,true);assert(operation);
            echoAttempted.store(false);echoEnabled.store(true);
            p.frequencyNotifications.store(true);
            for(unsigned i=0;i<1000 && !echoAttempted.load();++i)std::this_thread::sleep_for(std::chrono::milliseconds(1));
            saw=echoAttempted.load();
            assert(p.controlSequence.load()&1u);
        }
        assert(!(p.controlSequence.load()&1u));
        assert(epoch(p)==epochBefore && frequency(p).token==tokenBefore);
        assert(p.controlWriterRejections.load()==old+1);
        return saw;
    }
};
static VstIntPtr host(AEffect* e,VstInt32 op,VstInt32 index,VstIntPtr,void* ptr,float opt) {
    if(op==1)return 2400;
    if(op==2)return 0x46517367;
    if(op==16)return 44100;
    if(op==17)return 512;
    if((op==32||op==33)&&ptr){std::strcpy(static_cast<char*>(ptr),"Independent final native probe");return 1;}
    if(op==audioMasterAutomate && index==8 && echoEnabled.exchange(false)) {
        e->setParameter(e,8,opt);echoAttempted.store(true);
    }
    if(op==13||op==42)return 1;
    return 0;
}
struct Instance {
    AEffect* e=VSTPluginMain(host);FocusDynamics& p=*static_cast<FocusDynamics*>(e->object);
    Instance(){call(effOpen);call(effSetSampleRate,0,0,nullptr,44100);call(effSetBlockSize,0,512);call(effSetProgram,0,0);}
    ~Instance(){call(effStopProcess);call(effMainsChanged,0,0);call(effClose);}
    VstIntPtr call(int op,int i=0,VstIntPtr v=0,void* ptr=nullptr,float opt=0){return e->dispatcher(e,op,i,v,ptr,opt);}
    void text(int i,const char* value){assert(call(effString2Parameter,i,0,const_cast<char*>(value))==1);}
    void block(){std::array<float,512> z{},l{},r{};float* in[]={z.data(),z.data()};float* out[]={l.data(),r.data()};e->processReplacing(e,in,out,512);}
    double hz(){return focus::nativePriorityFrequency(e->getParameter(e,8));}
    void staleMirror(){
        text(1,"-24");text(2,"Manual ");text(5,"18");text(8,"20");
        call(effMainsChanged,0,1);call(effStartProcess);block();block();
        text(5,"-8.1");text(8,"62");block();block();
        assert(hz()==20. && FocusQuickMatchTestAccess::sdkFrequency(p)==62.);
    }
};
static h007::Bytes partial(unsigned version,bool threshold) {
    h007::Bytes b{'M','P','C','P'};h007::put32(b,version);h007::put32(b,threshold?1:0);
    if(threshold){const char* id="threshold";b.push_back(std::uint8_t(std::strlen(id)));b.insert(b.end(),id,id+std::strlen(id));h007::put32(b,h007::bits(-12.f));if(version==2)h007::put32(b,h007::bits(.75f));}
    h007::put32(b,0);return b;
}
int main() {
    unsigned invalidChecks=0,partialCases=0,partialPreserved=0;bool guard=false;
    {
        Instance x;x.staleMirror();
        for(const auto bad: {-1,999}) {
            const auto old=FocusQuickMatchTestAccess::frequency(x.p);
            const auto epoch=FocusQuickMatchTestAccess::epoch(x.p);
            assert(x.call(effSetProgram,0,bad)==0);
            assert(x.hz()==20. && FocusQuickMatchTestAccess::frequency(x.p).token==old.token && FocusQuickMatchTestAccess::epoch(x.p)==epoch);
            ++invalidChecks;
        }
        guard=FocusQuickMatchTestAccess::notificationOverlap(x.p);assert(guard);
        assert(FocusQuickMatchTestAccess::errors(x.p)==0);
    }
    std::printf("{\"invalid_program_noops\":%u,\"actual_meter_echo_overlap_guard\":%s,\"partial_cases\":[",invalidChecks,guard?"true":"false");
    for(unsigned version: {1u,2u})for(bool threshold: {false,true}) {
        Instance x;x.staleMirror();auto state=partial(version,threshold);
        const auto returned=x.call(effSetChunk,0,VstIntPtr(state.size()),state.data());
        assert(returned==1);
        const double current=x.hz();assert(current==20.);partialPreserved+=current==20.;
        if(partialCases++)std::printf(",");
        std::printf("{\"version\":%u,\"threshold_record\":%s,\"public_frequency_hz\":%.17g,\"omitted_frequency_preserved\":%s}",version,threshold?"true":"false",current,current==20.?"true":"false");
    }
    std::printf("],\"partial_omitted_frequency_preserved\":%u,\"partial_cases_total\":%u,\"vendor_loads\":0,\"owned_ABI_only\":true}\n",partialPreserved,partialCases);
}
