#include "focus/spectrum_analyzer.hpp"
#include <atomic>
#include <cstdlib>
#include <iostream>
#include <new>
#include <stdexcept>
#include <thread>

namespace {
thread_local bool inAudio=false;
thread_local bool failNextNothrow=false;
std::atomic<std::size_t> audioAllocations{0},audioDeletes{0},allAllocations{0};
void noteAllocation() noexcept {
    allAllocations.fetch_add(1,std::memory_order_relaxed);
    if(inAudio)audioAllocations.fetch_add(1,std::memory_order_relaxed);
}
void noteDelete(void* value) noexcept {
    if(value && inAudio)audioDeletes.fetch_add(1,std::memory_order_relaxed);
}
struct AudioScope {
    AudioScope() {inAudio=true;}
    ~AudioScope() {inAudio=false;}
};
void require(bool value,const char* message) {
    if(!value)throw std::runtime_error(message);
}
}
void* operator new(std::size_t bytes) {
    noteAllocation();
    if(auto* value=std::malloc(bytes?bytes:1))return value;
    throw std::bad_alloc();
}
void* operator new[](std::size_t bytes) {return ::operator new(bytes);}
void* operator new(std::size_t bytes,const std::nothrow_t&) noexcept {
    if(failNextNothrow) {failNextNothrow=false;return nullptr;}
    try {return ::operator new(bytes);}catch(...) {return nullptr;}
}
void* operator new[](std::size_t bytes,const std::nothrow_t& value) noexcept {
    return ::operator new(bytes,value);
}
void operator delete(void* value) noexcept {noteDelete(value);std::free(value);}
void operator delete[](void* value) noexcept {::operator delete(value);}
void operator delete(void* value,std::size_t) noexcept {::operator delete(value);}
void operator delete[](void* value,std::size_t) noexcept {::operator delete(value);}
void operator delete(void* value,const std::nothrow_t&) noexcept {::operator delete(value);}
void operator delete[](void* value,const std::nothrow_t&) noexcept {::operator delete(value);}

int main() {try {
    using Analyzer=focus::SpectrumAnalyzer;
    const auto before=allAllocations.load();
    Analyzer analyzer,other;
    require(allAllocations.load()==before,"constructing an Off analyzer allocated storage");
    require(sizeof(Analyzer)<512,"Off analyzer still embeds spectrum buffers");
    require(Analyzer::bufferBytes()>=1246656 && Analyzer::bufferBytes()<1250000,
            "unexpected analyzer buffer allocation size");
    require(analyzer.allocatedBytes()==0 && analyzer.allocationCount()==0,
            "Off analyzer reports allocated storage");
    const auto* floor=&analyzer.inputLevels();
    require(floor==&analyzer.outputLevels() && floor==&other.inputLevels() &&
            floor==&other.outputLevels(),"Off analyzers do not share one immutable floor");
    for(auto level:*floor)require(level==Analyzer::floorDb,"Off floor is not silent");
    {
        AudioScope audio;
        require(!analyzer.beginInput(nullptr,nullptr,128),"Off analyzer accepted input");
        analyzer.finishOutput(nullptr,nullptr);
    }
    require(analyzer.capturedFrames()==0 && analyzer.droppedBlocks()==0,
            "Off calls altered capture statistics");
    analyzer.restart(false);analyzer.restart(true);analyzer.release();analyzer.collect();
    require(analyzer.allocatedBytes()==0,"Off restart/collection allocated storage");

    failNextNothrow=true;
    require(!analyzer.update(0.f),"failed allocation produced a spectrum");
    require(analyzer.allocatedBytes()==0 && analyzer.allocationFailures()==1 &&
            &analyzer.inputLevels()==floor,"allocation failure did not remain safely Off");
    require(!analyzer.update(0.f),"empty new analyzer produced a spectrum");
    require(analyzer.allocatedBytes()==Analyzer::bufferBytes() &&
            analyzer.allocationCount()==1,"worker activation did not allocate once");
    require(&analyzer.inputLevels()!=floor,"Live analyzer returned the Off shared floor");
    const auto allocations=allAllocations.load();
    std::array<float,128> left{},right{};
    left.fill(.2f);right.fill(-.1f);
    for(int block=0;block<40;++block) {
        bool captured;
        {AudioScope audio;captured=analyzer.beginInput(left.data(),right.data(),left.size());
         if(captured)analyzer.finishOutput(left.data(),right.data());}
        analyzer.update(0.f);
    }
    require(allAllocations.load()==allocations,"Live capture/update allocated additional buffers");
    require(analyzer.capturedFrames()>4096 && analyzer.fftCount()>0,"Live capture did not analyze audio");
    const auto captured=analyzer.capturedFrames();
    {AudioScope audio;analyzer.finishOutput(nullptr,nullptr);}
    require(analyzer.capturedFrames()==captured,"finish without a lease republished old samples");
    const auto levels=analyzer.inputLevels();
    const auto output=analyzer.outputLevels();
    const auto freezeBytes=analyzer.allocatedBytes();
    // Freeze makes no capture/update calls. Resuming clears history and queue
    // visibility but preserves the held levels until new analysis/decay.
    analyzer.restart(false);
    require(analyzer.inputLevels()==levels && analyzer.outputLevels()==output &&
            analyzer.allocatedBytes()==freezeBytes,"Freeze/resume lost levels or storage");
    require(!analyzer.update(0.f),"resume reused hidden frozen history");
    require(analyzer.inputLevels()==levels,"zero-time resume decayed held levels");

    bool pending=false;
    {AudioScope audio;pending=analyzer.beginInput(left.data(),right.data(),left.size());}
    require(pending,"could not acquire in-flight capture");
    const auto dropped=analyzer.droppedBlocks();
    {AudioScope audio;require(!analyzer.beginInput(left.data(),right.data(),left.size()),
                            "overlapping begin replaced a pending capture");}
    require(analyzer.droppedBlocks()==dropped+1,"overlap did not record a discontinuity");
    analyzer.release();
    require(&analyzer.inputLevels()==floor && &analyzer.outputLevels()==floor &&
            analyzer.activeDisplayPoints()==0,"Off exposed retired live data");
    require(analyzer.allocatedBytes()==freezeBytes && !analyzer.collect(),
            "Off reclaimed an in-flight audio generation");
    const auto waitingAllocations=analyzer.allocationCount();
    require(!analyzer.update(0.f) && analyzer.allocationCount()==waitingAllocations,
            "reactivation allocated while an old lease remained in flight");
    analyzer.release();
    {AudioScope audio;analyzer.finishOutput(left.data(),right.data());}
    require(analyzer.collect() && analyzer.allocatedBytes()==0 && analyzer.releaseCount()==1,
            "Off did not collect after the final audio lease");
    require(analyzer.capturedFrames()==captured+left.size(),"retired lease did not finish safely");
    require(&analyzer.inputLevels()==floor,"collection exposed a dead buffer");

    analyzer.setSampleRate(96000.f);analyzer.update(0.f);
    require(analyzer.allocationCount()==2,"Off/On reused old storage");
    for(auto level:analyzer.inputLevels())require(level==Analyzer::floorDb,"Off/On reused old levels");
    {AudioScope audio;pending=analyzer.beginInput(left.data(),right.data(),left.size());
     if(pending)analyzer.finishOutput(left.data(),right.data());}
    require(!analyzer.update(0.f),"Off/On reused old FFT history");
    // Oversized and queue-full failures must release their acquisition, because
    // callers do not call finishOutput after a false beginInput.
    {AudioScope audio;require(!analyzer.beginInput(nullptr,nullptr,Analyzer::queueSize+1),
                            "oversized capture was accepted");}
    analyzer.release();require(analyzer.allocatedBytes()==0,"oversized capture leaked its lease");
    analyzer.update(0.f);
    std::array<float,Analyzer::queueSize> fullLeft{},fullRight{};
    {AudioScope audio;pending=analyzer.beginInput(fullLeft.data(),fullRight.data(),fullLeft.size());
     if(pending)analyzer.finishOutput(fullLeft.data(),fullRight.data());}
    require(pending,"could not fill an empty capture queue");
    {AudioScope audio;require(!analyzer.beginInput(nullptr,nullptr,1),"full queue accepted another frame");}
    analyzer.release();require(analyzer.allocatedBytes()==0,"queue-full capture leaked its lease");

    // Worker Off/On ticks race real callback captures. Only the worker owns
    // storage destruction; the callback remains bounded even during retirement.
    std::atomic<bool> stop{false};
    std::thread producer([&] {
        while(!stop.load(std::memory_order_acquire)) {
            AudioScope audio;
            if(analyzer.beginInput(left.data(),right.data(),left.size()))
                analyzer.finishOutput(left.data(),right.data());
        }
    });
    for(int tick=0;tick<1000;++tick) {
        if(tick%3==0)analyzer.release();
        else if(tick%3==1)analyzer.collect();
        else {analyzer.update(0.f);analyzer.restart(false);}
        analyzer.setSampleRate(tick%2?48000.f:192000.f);
    }
    stop.store(true,std::memory_order_release);producer.join();
    analyzer.release();
    require(analyzer.collect() && analyzer.allocatedBytes()==0,"racing Off/On retained storage after audio stopped");
    require(analyzer.allocationCount()==analyzer.releaseCount(),"allocation/release lifecycle counts disagree");
    require(audioAllocations.load()==0 && audioDeletes.load()==0,"audio callback allocated or freed memory");
    std::cout<<"Spectrum memory: Off "<<sizeof(Analyzer)<<" bytes + 0 heap, Live "
             <<Analyzer::bufferBytes()<<" heap bytes; lifecycle, failure, Freeze and concurrent RT checks passed\n";
    return 0;
}catch(const std::exception& error) {std::cerr<<error.what()<<'\n';return 1;}}
