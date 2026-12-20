#pragma once
// Owned prototype, not installed in production. Exactly two writers: one
// serialized control actor and one audio actor. Each reader owns one channel.
// The bounded audio APIs never spin, allocate, lock, or invoke a host callback.
#include <array>
#include <atomic>
#include <cmath>
#include <cstdint>
#include <cstring>

namespace focus::controlDelivery {
struct NoFrequencyHook { void operator()(unsigned) const noexcept {} };

template<unsigned GenerationBits=29>
class CommittedFrequency {
    static_assert(GenerationBits>0 && GenerationBits<=29,"nonwrapping token budget");
public:
    enum class Origin : std::uint32_t { Host=0, Feedback=1, Restored=2 };
    enum class Result { Written, Invalid, Conflict, Saturated, Exhausted };
    struct Record {
        float normalized=0.f;
        double physicalHz=20.;
        std::uint32_t hostEpoch=0,sourceControlEpoch=0,token=0;
        Origin origin=Origin::Host;
    };
    static constexpr unsigned slotCount=8,readerCount=5;
    static constexpr std::uint32_t maximumGeneration=(std::uint32_t(1)<<GenerationBits)-1;
    static bool valid(float normalized,double physicalHz) noexcept {
        return std::isfinite(normalized) && normalized>=0.f && normalized<=1.f &&
            std::isfinite(physicalHz) && physicalHz>=20. && physicalHz<=20000. &&
            std::floor(physicalHz)==physicalHz;
    }
    CommittedFrequency() noexcept { initialiseQuiescent(0.f,20.); }
    CommittedFrequency(const CommittedFrequency&)=delete;
    CommittedFrequency& operator=(const CommittedFrequency&)=delete;
    // No reader/writer/process may overlap this operation. This resets all
    // transient authority history; it is NOT a shared-delivery state decoder.
    bool initialiseQuiescent(float normalized,double hz) noexcept {
        if(!valid(normalized,hz))return false;
        Record r;r.normalized=normalized;r.physicalHz=hz;r.origin=Origin::Restored;
        for(auto& h:hazards_)h.store(0,std::memory_order_relaxed);
        for(auto& s:slots_){store(s,r);s.claimed.store(0,std::memory_order_relaxed);}
        active_.store(0,std::memory_order_seq_cst);return true;
    }
    bool tryRead(unsigned reader,Record& out) const noexcept {
        if(reader>=readerCount)return false;
        const auto token=active_.load(),index=token&7u;
        hazards_[reader].store(index+1u);
        if(active_.load()!=token){hazards_[reader].store(0);return false;}
        const auto& s=slots_[index];Record r;
        const auto n=s.normalized.load();
        const auto hz=std::uint64_t(s.low.load())|(std::uint64_t(s.high.load())<<32);
        std::memcpy(&r.normalized,&n,4);std::memcpy(&r.physicalHz,&hz,8);
        r.hostEpoch=s.host.load();r.sourceControlEpoch=s.control.load();
        r.origin=Origin(s.origin.load());r.token=token;
        if(active_.load()!=token){hazards_[reader].store(0);return false;}
        hazards_[reader].store(0);out=r;return true;
    }
    // Non-real-time only; fairness is not guaranteed under continuous changes.
    Record read(unsigned reader) const noexcept {
        Record r;if(reader>=readerCount)return r;
        while(!tryRead(reader,r)){}return r;
    }
    template<class Hook=NoFrequencyHook>
    Result tryFeedback(const Record& expected,float normalized,double hz,
                       std::uint32_t sourceControlEpoch,Record& committed,Hook hook={}) noexcept {
        if(!valid(normalized,hz))return Result::Invalid;
        auto next=expected;next.normalized=normalized;next.physicalHz=hz;
        next.sourceControlEpoch=sourceControlEpoch;next.origin=Origin::Feedback;
        return tryCommit(expected,next,committed,hook);
    }
    // One serialized external writer. Equal writes are still distinct facts.
    // Audio cannot call this method; its retry loop has no real-time promise.
    Result hostWrite(float normalized,double hz,std::uint32_t controlEpoch,
                     Record& committed) noexcept {
        if(!valid(normalized,hz))return Result::Invalid;
        for(;;) {
            const auto old=read(1);
            if(old.hostEpoch==0xffffffffu)return Result::Exhausted;
            auto next=old;next.normalized=normalized;next.physicalHz=hz;
            ++next.hostEpoch;next.sourceControlEpoch=controlEpoch;next.origin=Origin::Host;
            const auto result=tryCommit(old,next,committed,NoFrequencyHook{});
            if(result!=Result::Conflict && result!=Result::Saturated)return result;
        }
    }
private:
    static_assert(std::atomic<std::uint32_t>::is_always_lock_free,"lock-free32 required");
    struct Slot { std::atomic<std::uint32_t> claimed{0},normalized{0},low{0},high{0},
                  host{0},control{0},origin{0}; };
    static void store(Slot& slot,const Record& r) noexcept {
        std::uint32_t n;std::uint64_t hz;
        std::memcpy(&n,&r.normalized,4);std::memcpy(&hz,&r.physicalHz,8);
        slot.normalized.store(n);slot.low.store(std::uint32_t(hz));slot.high.store(std::uint32_t(hz>>32));
        slot.host.store(r.hostEpoch);slot.control.store(r.sourceControlEpoch);slot.origin.store(std::uint32_t(r.origin));
    }
    bool protectedSlot(unsigned index) const noexcept {
        if((active_.load()&7u)==index)return true;
        for(const auto& h:hazards_)if(h.load()==index+1u)return true;
        return false;
    }
    int reserve() noexcept {
        for(unsigned i=0;i<slotCount;++i) {
            if(protectedSlot(i))continue;
            std::uint32_t vacant=0;
            if(slots_[i].claimed.compare_exchange_strong(vacant,1)) {
                if(!protectedSlot(i))return int(i);
                slots_[i].claimed.store(0);
            }
        }
        return -1;
    }
    template<class Hook>
    Result tryCommit(const Record& expected,Record next,Record& committed,Hook hook) noexcept {
        const auto generation=expected.token>>3;
        if(generation==maximumGeneration)return Result::Exhausted;
        const int index=reserve();if(index<0)return Result::Saturated;
        store(slots_[unsigned(index)],next);hook(0);
        // Increment only from the successful predecessor. Competing writers may
        // propose the same generation, but only one can win the predecessor CAS.
        const auto token=((generation+1u)<<3)|std::uint32_t(index);
        auto old=expected.token;
        const bool published=active_.compare_exchange_strong(old,token);
        slots_[unsigned(index)].claimed.store(0);
        if(!published)return Result::Conflict;
        next.token=token;committed=next;return Result::Written;
    }
    std::array<Slot,slotCount>slots_{};
    std::atomic<std::uint32_t>active_{0};
    mutable std::array<std::atomic<std::uint32_t>,readerCount>hazards_{};
};
} // namespace focus::controlDelivery
