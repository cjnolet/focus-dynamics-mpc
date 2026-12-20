#ifdef NDEBUG
#undef NDEBUG
#endif
#include <array>
#include <cassert>
#include <chrono>
#include <cmath>
#include <condition_variable>
#include <cstdio>
#include <cstring>
#include <mutex>
#include <thread>
#include "../mpc/plugins/Focus DX/src/FocusDynamics.cpp"

// Only this test target enables the barrier. The ordinary native binary has
// neither the callback nor any synchronization introduced by this seam.
struct Observation {
    std::uint32_t snapshotEpoch=0,hostSourceEpoch=0,publishedEpoch=0;
    std::uint32_t consumedBefore=0,consumedAfter=0,cachedBefore=0,cachedAfter=0;
    std::uint32_t hostToken=0,tokenAfter=0;
    float snapshotPriority=0,snapshotTilt=0,snapshotFrequency=0;
    float deliveredPriority=0,deliveredTilt=0,deliveredFrequency=0;
    float followingPriority=0,followingTilt=0,followingFrequency=0;
    double publicAfter=0,publicFollowing=0;
};
struct Barrier {
    std::mutex mutex;
    std::condition_variable condition;
    bool armed=false,reached=false,released=false;
    Observation observation;
} barrier;
struct FocusQuickMatchTestAccess {
    static auto snapshot(const FocusDynamics& p){return p.audioIngress;}
    static auto published(const FocusDynamics& p){return p.sharedIngress.writerSnapshot();}
    static auto frequency(const FocusDynamics& p){return p.frequencyAuthority.read(1);}
    static auto delivered(const FocusDynamics& p){return p.deliveredControls;}
    static auto output(const FocusDynamics& p){return p.deliveredOutput;}
    static auto failures(const FocusDynamics& p){return p.deliveryFailures.load();}
    static auto consumed(const FocusDynamics& p){return p.consumedFrequencyToken;}
    static auto cached(const FocusDynamics& p){return p.audioFrequency.token;}
};
void focus_native_control_cut_hook(void* address) {
    std::unique_lock<std::mutex> lock(barrier.mutex);
    if(!barrier.armed)return;
    auto& p=*static_cast<FocusDynamics*>(address);
    const auto snapshot=FocusQuickMatchTestAccess::snapshot(p);
    auto& observation=barrier.observation;
    observation.snapshotEpoch=snapshot.epoch;
    observation.snapshotPriority=snapshot.original[6].physical;
    observation.snapshotTilt=snapshot.original[7].physical;
    observation.snapshotFrequency=snapshot.original[9].physical;
    observation.consumedBefore=FocusQuickMatchTestAccess::consumed(p);
    observation.cachedBefore=FocusQuickMatchTestAccess::cached(p);
    barrier.reached=true;
    barrier.condition.notify_one();
    barrier.condition.wait(lock,[]{return barrier.released;});
    barrier.armed=false;
}
static VstIntPtr host(AEffect*,VstInt32 op,VstInt32,VstIntPtr,void* ptr,float) {
    if(op==1)return 2400;
    if(op==2)return 0x46517367;
    if(op==16)return 44100;
    if(op==17)return 512;
    if((op==32 || op==33) && ptr){std::strcpy(static_cast<char*>(ptr),"Owned native control cut test");return 1;}
    if(op==13 || op==42)return 1;
    return 0;
}
static std::uint64_t comparedChannelSamples=0;
struct Instance {
    AEffect* e=VSTPluginMain(host);
    FocusDynamics& p=*static_cast<FocusDynamics*>(e->object);
    focus::Dynamics expected;
    std::size_t offset=0;
    Instance(){
        assert(e && e->numParams==387 && e->numPrograms==4);
        call(effOpen);call(effSetSampleRate,0,0,nullptr,44100);
        call(effSetBlockSize,0,512);call(effSetProgram,0,0);
    }
    ~Instance(){call(effStopProcess);call(effMainsChanged,0,0);call(effClose);}
    VstIntPtr call(int op,int index=0,VstIntPtr value=0,void* ptr=nullptr,float opt=0){return e->dispatcher(e,op,index,value,ptr,opt);}
    void text(int index,const char* value){assert(call(effString2Parameter,index,0,const_cast<char*>(value))==1);}
    void block(){
        std::array<float,512> left,right,expectedLeft,expectedRight,outLeft{},outRight{};
        for(unsigned i=0;i<512;++i){
            const double t=double(offset+i)/44100.;
            left[i]=float(.13*std::sin(2*3.141592653589793*83*t)+.08*std::sin(2*3.141592653589793*2107*t));
            right[i]=float(.11*std::sin(2*3.141592653589793*117*t)+.07*std::sin(2*3.141592653589793*6911*t));
        }
        expectedLeft=left;expectedRight=right;
        float* in[]={left.data(),right.data()};float* out[]={outLeft.data(),outRight.data()};
        e->processReplacing(e,in,out,512);
        const auto delivered=FocusQuickMatchTestAccess::delivered(p);
        expected.process(expectedLeft.data(),expectedRight.data(),512,delivered,FocusQuickMatchTestAccess::output(p));
        assert(std::memcmp(expectedLeft.data(),outLeft.data(),sizeof(expectedLeft))==0);
        assert(std::memcmp(expectedRight.data(),outRight.data(),sizeof(expectedRight))==0);
        comparedChannelSamples+=1024;offset+=512;
    }
    double publicHz(){return focus::nativePriorityFrequency(e->getParameter(e,8));}
    void initial(){
        text(1,"-24");text(2,"Manual ");text(5,"0");text(6,"0");text(8,"37");
        call(effMainsChanged,0,1);call(effStartProcess);expected.prepare(44100.f);
        block();block();assert(publicHz()==37.);text(5,"9");
    }
};
static Observation exercise(bool interveningTilt) {
    Instance x;x.initial();
    {
        std::lock_guard<std::mutex> lock(barrier.mutex);
        barrier.observation={};barrier.armed=true;barrier.reached=false;barrier.released=false;
    }
    std::thread audio([&]{x.block();});
    {
        std::unique_lock<std::mutex> lock(barrier.mutex);
        assert(barrier.condition.wait_for(lock,std::chrono::seconds(5),[]{return barrier.reached;}));
    }
    // A single serialized control actor completes these calls while audio has
    // already selected its ingress context. No SDK methods are called by audio.
    if(interveningTilt)x.text(6,"6");
    x.text(8,"1000");
    const auto frequency=FocusQuickMatchTestAccess::frequency(x.p);
    const auto published=FocusQuickMatchTestAccess::published(x.p);
    assert(frequency.origin==decltype(frequency.origin)::Host);
    assert(frequency.physicalHz==1000. && published.original[9].physical==1000.);
    {
        std::lock_guard<std::mutex> lock(barrier.mutex);
        barrier.observation.hostSourceEpoch=frequency.sourceControlEpoch;
        barrier.observation.publishedEpoch=published.epoch;
        barrier.observation.hostToken=frequency.token;
        barrier.released=true;
    }
    barrier.condition.notify_one();audio.join();
    auto observation=barrier.observation;
    const auto delivered=FocusQuickMatchTestAccess::delivered(x.p);
    observation.deliveredPriority=delivered.priority;
    observation.deliveredTilt=delivered.tilt;
    observation.deliveredFrequency=delivered.priority_freq;
    observation.publicAfter=x.publicHz();
    observation.tokenAfter=FocusQuickMatchTestAccess::frequency(x.p).token;
    observation.consumedAfter=FocusQuickMatchTestAccess::consumed(x.p);
    observation.cachedAfter=FocusQuickMatchTestAccess::cached(x.p);
    x.block();
    const auto following=FocusQuickMatchTestAccess::delivered(x.p);
    observation.followingPriority=following.priority;
    observation.followingTilt=following.tilt;
    observation.followingFrequency=following.priority_freq;
    observation.publicFollowing=x.publicHz();
    assert(FocusQuickMatchTestAccess::failures(x.p)==0);
    assert(observation.snapshotPriority==9.f && observation.snapshotTilt==0.f && observation.snapshotFrequency==37.f);
    assert((observation.hostSourceEpoch>observation.snapshotEpoch)==interveningTilt);
    assert(observation.deliveredPriority==9.f && observation.deliveredTilt==0.f);
    assert(observation.followingPriority==9.f && observation.followingTilt==(interveningTilt?6.f:0.f));
    return observation;
}
static void print(const char* name,const Observation& o) {
    std::printf("{\"scenario\":\"%s\",\"snapshot_epoch\":%u,\"host_source_epoch\":%u,\"published_epoch\":%u,"
        "\"snapshot_P_T_F\":[%.9g,%.9g,%.9g],\"delivered_P_T_F\":[%.9g,%.9g,%.9g],\"following_P_T_F\":[%.9g,%.9g,%.9g],"
        "\"public_frequency_after\":%.17g,\"public_frequency_following\":%.17g,\"host_token\":%u,\"token_after\":%u,"
        "\"consumed_before\":%u,\"consumed_after\":%u,\"cached_before\":%u,\"cached_after\":%u}",
        name,o.snapshotEpoch,o.hostSourceEpoch,o.publishedEpoch,
        o.snapshotPriority,o.snapshotTilt,o.snapshotFrequency,o.deliveredPriority,o.deliveredTilt,o.deliveredFrequency,
        o.followingPriority,o.followingTilt,o.followingFrequency,o.publicAfter,o.publicFollowing,o.hostToken,o.tokenAfter,
        o.consumedBefore,o.consumedAfter,o.cachedBefore,o.cachedAfter);
}
int main(){
    const auto future=exercise(true),equal=exercise(false);
    assert(future.deliveredFrequency==37.);
    assert(future.publicAfter==1000. && future.tokenAfter==future.hostToken);
    assert(future.consumedAfter==future.consumedBefore && future.cachedAfter==future.cachedBefore);
    assert(future.followingFrequency==1000. && future.publicFollowing==1000.);
    // Equal source epoch means the new Frequency coexisted with the selected
    // other controls. Preserve existing coexisting-cut/stale-notice behavior;
    // this test does not impose literal full-snapshot inclusion semantics.
    assert(equal.hostSourceEpoch==equal.snapshotEpoch);
    assert(equal.deliveredFrequency==1000. && equal.publicAfter==37.);
    assert(equal.followingFrequency==37. && equal.publicFollowing==37.);
    std::printf("{\"pass\":true,\"owned_ABI_only\":true,\"vendor_loads\":0,\"test_only_barrier\":true,\"cases\":[");
    print("future_other_control_context_deferred",future);std::printf(",");print("equal_other_control_context_preserved",equal);
    std::printf("],\"native_core_compared_channel_samples\":%llu}\n",(unsigned long long)comparedChannelSamples);
}
