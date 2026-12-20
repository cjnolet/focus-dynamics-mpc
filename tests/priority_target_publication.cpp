#include "../mpc/plugins/FOCUS Dynamics/src/FOCUSDynamics.cpp"
#include <iostream>
#include <memory>
#include <stdexcept>

namespace {
void require(bool condition,const char* message) {
    if(!condition)throw std::runtime_error(message);
}
bool sameTarget(const focus::Parameters& a,const focus::Parameters& b) {
    return a.priority==b.priority && a.tilt==b.tilt && a.priority_freq==b.priority_freq &&
        a.priority_type==b.priority_type && a.priority_on_off==b.priority_on_off;
}
}

// Manual display reads are allowed only after joining the production worker.
// All control operations below are serialized; this test never borrows either
// reader channel of the audio/history publication.
struct FocusQuickMatchTestAccess {
    static void stopWorker(FOCUSDynamics& p) {
        p.stopMeters.store(true,std::memory_order_release);
        if(p.meterThread.joinable())p.meterThread.join();
    }
    static void startDisplayWorker(FOCUSDynamics& p) {
        // SDK host/effect pointers were assigned while the original worker was
        // joined. Exercise the actual publisher concurrently without racing
        // that unrelated host binding or adding a second publication reader.
        require(!p.meterThread.joinable(),"worker was not joined before restart");
        p.stopMeters.store(false,std::memory_order_release);
        p.meterThread=std::thread([&p] {
            while(!p.stopMeters.load(std::memory_order_acquire)) {
                p.publishCurve();std::this_thread::yield();
            }
        });
    }
    static bool cacheAvailable(FOCUSDynamics& p) {
        focus::TrimPublication::Pin pin;
        return p.curveTargetsPublication.tryPin(pin) && pin.value().valid;
    }
    static focus::Parameters target(FOCUSDynamics& p) {
        focus::TrimPublication::Pin pin;
        require(p.curveTargetsPublication.tryPin(pin) && pin.value().valid,"missing display target");
        return pin.value().processed;
    }
    static void render(FOCUSDynamics& p) {p.publishCurve();}
    template<class Change> static void whilePinned(FOCUSDynamics& p,Change change) {
        focus::TrimPublication::Pin pin;
        require(p.curveTargetsPublication.tryPin(pin) && pin.value().valid,"missing pinned target");
        const auto before=pin.value().processed;
        change();
        require(sameTarget(before,pin.value().processed),"lifecycle/reset overwrote a pinned display target");
    }
};

namespace {
class Fixture {
public:
    Fixture() {
        auto owned=std::make_unique<FOCUSDynamics>();
        FocusQuickMatchTestAccess::stopWorker(*owned);
        plugin=owned.get();
        effect=FOCUSDynamics::installOutputIngress(mpc::detail::createEffect(owned.release(),&callback));
        require(effect!=nullptr,"effect creation failed");effect->user=this;
        for(int a=0;a<2;++a)history[a]=h007::reset(a,plugin->getNormalised(FOCUSDynamics::Priority+a));
        require(plugin->numParams()==387 && effect->numPrograms==4,"parameter/program inventory changed");
        const auto& speed=plugin->param(FOCUSDynamics::Speed);
        require(speed.min==1 && speed.max==400 && speed.def==10,"physical Speed range/default changed");
        for(int i=0;i<FOCUSDynamics::CurvePoints;++i) {
            const auto& param=plugin->param(FOCUSDynamics::CurveStart+i);
            require(param.id=="ui_curve_"+std::to_string(i) && param.min==-18 && param.max==18,
                    "legacy curve ID/range changed");
        }
    }
    ~Fixture(){if(effect)effect->dispatcher(effect,effClose,0,0,nullptr,0);}
    void raw(int index,float value) {
        effect->setParameter(effect,index,value);
        if(index==FOCUSDynamics::Priority || index==FOCUSDynamics::Tilt)
            h007::write(history[index-FOCUSDynamics::Priority],index-FOCUSDynamics::Priority,value);
    }
    void text(int index,const char* value) {
        float request=0;
        require(h007::textRaw(index-FOCUSDynamics::Priority,value,request),"model text conversion failed");
        require(effect->dispatcher(effect,effString2Parameter,index,0,const_cast<char*>(value),0)==1,
                "public text setter failed");
        h007::write(history[index-FOCUSDynamics::Priority],index-FOCUSDynamics::Priority,request);
    }
    void frequency(float hz) {raw(FOCUSDynamics::PriorityFreq,plugin->param(FOCUSDynamics::PriorityFreq).toNormalised(hz));}
    void verify() {
        const auto target=FocusQuickMatchTestAccess::target(*plugin);
        require(target.priority==float(history[0].held) && target.tilt==float(history[1].held),
                "display used raw rather than held Priority/Tilt");
        const float hz=focus::nativePriorityFrequency(plugin->getNormalised(FOCUSDynamics::PriorityFreq));
        require(target.priority_freq==hz && std::floor(hz)==hz,"display frequency differs from native one-Hz target");
        require(int(target.priority_type)==plugin->getInt(FOCUSDynamics::PriorityType) &&
                target.priority_on_off==(plugin->getInt(FOCUSDynamics::PriorityOn)==1),
                "shape/enable setter did not publish target");
        const auto expected=focus::ui::priorityVisibleProfileCurve<FOCUSDynamics::CurvePoints>(
            hz,float(history[0].held),float(history[1].held),int(target.priority_type),target.priority_on_off);
        FocusQuickMatchTestAccess::render(*plugin);
        for(int i=0;i<FOCUSDynamics::CurvePoints;++i) {
            const float actual=plugin->get(FOCUSDynamics::CurveStart+i);
            maxError=std::max(maxError,std::abs(double(actual)-expected[std::size_t(i)]));
            require(std::abs(actual-expected[std::size_t(i)])<=.00101f,"published line differs from held visible Priority profile");
            ++points;
        }
        ++cases;
    }
    std::vector<std::uint8_t> save() {
        void* bytes=nullptr;const auto size=effect->dispatcher(effect,effGetChunk,0,0,&bytes,0);
        require(size>0 && bytes,"public save failed");
        const auto* data=static_cast<const std::uint8_t*>(bytes);return {data,data+size};
    }
    void load(const std::vector<std::uint8_t>& state) {
        require(effect->dispatcher(effect,effSetChunk,0,state.size(),const_cast<std::uint8_t*>(state.data()),0)==1,
                "public state restore failed");
    }
    void program(int index) {
        effect->dispatcher(effect,effSetProgram,0,index,nullptr,0);
        for(int a=0;a<2;++a)history[a]=h007::reset(a,plugin->getNormalised(FOCUSDynamics::Priority+a));
    }
    void resume(float rate) {
        effect->dispatcher(effect,effSetSampleRate,0,0,nullptr,rate);
        effect->dispatcher(effect,effSetBlockSize,0,128,nullptr,0);
        effect->dispatcher(effect,effMainsChanged,0,1,nullptr,0);
    }
    FOCUSDynamics* plugin=nullptr;
    std::array<h007::Delivery,2> history{};
    unsigned cases=0,points=0,callbackChecks=0,liveCallbacks=0;
    bool liveControlChanges=false; // Set before worker start; cleared after join.
    double maxError=0;
private:
    static VstIntPtr callback(AEffect* effect,VstInt32 opcode,VstInt32 index,VstIntPtr,void*,float) {
        if(opcode==audioMasterVersion)return 2400;
        if(!effect || !effect->user)return 0;
        auto& f=*static_cast<Fixture*>(effect->user);
        if(opcode==audioMasterAutomate && index>=FOCUSDynamics::CurveStart &&
           index<FOCUSDynamics::CurveStart+FOCUSDynamics::CurvePoints) {
            if(f.liveControlChanges)++f.liveCallbacks;
            else {
                // With the writer parked, a failed new read would mean the
                // publisher retained its sole reader pin across this callback.
                // With a moving writer, tryPin may legally fail its one attempt.
                require(FocusQuickMatchTestAccess::cacheAvailable(*f.plugin),"display pin survived into host callback");
                ++f.callbackChecks;
            }
        }
        return 0;
    }
    AEffect* effect=nullptr;
};
}

int main(){try {
    Fixture f;f.verify(); // Constructor publishes before the worker starts.
    f.raw(FOCUSDynamics::Priority,float((-12.049+18.)/36.));
    f.raw(FOCUSDynamics::Tilt,float((6.029+12.)/24.));
    require(std::abs(f.plugin->get(FOCUSDynamics::Priority)-float(f.history[0].held))>.01f,
            "off-grid fixture does not distinguish raw gain and held gain");
    for(int type=0;type<3;++type)for(float hz:{20.f,55.f,1000.f,19999.6f}) {
        f.raw(FOCUSDynamics::PriorityType,float(type)*.5f);f.frequency(hz);f.verify();
    }
    f.text(FOCUSDynamics::Priority,"-6.05 dB");f.text(FOCUSDynamics::Tilt,"-3.15 dB");f.verify();
    for(float enabled:{0.f,1.f}) {f.raw(FOCUSDynamics::PriorityOn,enabled);f.verify();}
    const auto saved=f.save();const auto savedHistory=f.history;
    FocusQuickMatchTestAccess::whilePinned(*f.plugin,[&]{f.program(2);});f.verify();
    FocusQuickMatchTestAccess::whilePinned(*f.plugin,[&]{f.load(saved);});
    f.history=savedHistory;f.verify();
    for(float rate:{44100.f,48000.f,96000.f}) {
        FocusQuickMatchTestAccess::whilePinned(*f.plugin,[&]{f.resume(rate);});f.verify();
    }
    require(f.callbackChecks>0,"host callback release check did not execute");
    f.liveControlChanges=true;
    FocusQuickMatchTestAccess::startDisplayWorker(*f.plugin);
    for(unsigned i=0;i<100;++i) {
        f.raw(FOCUSDynamics::Priority,float((i*17u)%1001u)/1000.f);
        f.raw(FOCUSDynamics::Tilt,float((i*31u)%1001u)/1000.f);
        f.raw(FOCUSDynamics::PriorityType,float(i%3u)*.5f);
        f.frequency(i%2u?55.f:1234.4f);
        f.text(FOCUSDynamics::Priority,i%2u?"-12.05 dB":"6.15 dB");
        f.text(FOCUSDynamics::Tilt,i%2u?"3.15 dB":"-6.05 dB");
        f.program(int(i%4u));f.load(saved);f.history=savedHistory;
        if(i%5u==0)f.resume(i%2u?48000.f:96000.f);
    }
    FocusQuickMatchTestAccess::stopWorker(*f.plugin);f.liveControlChanges=false;f.verify();
    require(f.liveCallbacks>0,"live-worker lifecycle case did not publish a curve");
    std::cout<<"{\"pass\":true,\"target_cases\":"<<f.cases<<",\"published_points\":"<<f.points
             <<",\"live_worker_lifecycle_iterations\":100,\"live_curve_notifications\":"<<f.liveCallbacks
             <<",\"pin_released_callback_checks\":"<<f.callbackChecks
             <<",\"max_legacy_monitor_db_error\":"<<f.maxError<<"}\n";
    return 0;
}catch(const std::exception& error){std::cerr<<error.what()<<'\n';return 1;}}
