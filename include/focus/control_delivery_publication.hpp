#pragma once
// Owned, format-neutral ingress publication. One serialized control writer;
// each reader channel belongs to exactly one actor and has at most one Pin.
// No host feedback, public-cache mutation, DSP, timer or lifecycle policy.
#include "control_delivery.hpp"
#include <array>
#include <atomic>
#include <cstdint>
#include <limits>
#include <type_traits>

namespace focus::controlDelivery {
struct IngressSnapshot {
    OriginalImage original{};
    std::array<std::uint32_t, parameterCount> lastWriteEpoch{};
    std::uint32_t epoch=0;
};
static_assert(std::is_trivially_copyable<IngressSnapshot>::value,"fixed ingress payload");

enum class PublicationResult {Accepted,Invalid,Saturated,Exhausted,Uninitialized};
struct PublicationNoHook {void operator()(int) const noexcept {}};

template<std::size_t Readers=2,std::size_t Slots=Readers+2,
         std::uint32_t EpochLimit=std::numeric_limits<std::uint32_t>::max()>
class IngressPublication {
    static_assert(Readers>0 && Slots>=Readers+2 && Slots<0xffffffffu,"one spare beyond all hazards/current");
    static_assert(EpochLimit>0,"nonzero epoch space");
    static_assert(std::atomic<std::uint32_t>::is_always_lock_free,"ARM32 needs only lock-free32-bit atomics");
    static constexpr std::uint32_t vacant=0xffffffffu;
public:
    class Pin {
        friend class IngressPublication;
        IngressPublication* owner_=nullptr;
        std::uint32_t reader_=0,slot_=0;
    public:
        Pin() noexcept=default;
        Pin(const Pin&)=delete;
        Pin& operator=(const Pin&)=delete;
        ~Pin(){release();}
        explicit operator bool() const noexcept {return owner_!=nullptr;}
        const IngressSnapshot& value()const noexcept {return owner_->slots_[slot_];}
        void release()noexcept {
            if(owner_){owner_->hazards_[reader_].store(vacant,std::memory_order_seq_cst);owner_=nullptr;}
        }
    };
    IngressPublication()noexcept {
        for(auto& hazard:hazards_)hazard.store(vacant,std::memory_order_relaxed);
        current_.store(0,std::memory_order_relaxed);
    }
    IngressPublication(const IngressPublication&)=delete;
    IngressPublication& operator=(const IngressPublication&)=delete;

    // Constructor/new-state/program transaction only: ALL actors must be
    // quiescent. This is deliberately separate from DSP prepare/reset. Reset
    // the corresponding IngressCursor explicitly in the same transaction.
    // Invalid initialization is transactional and leaves the old image intact.
    bool resetQuiescent(const OriginalImage& initial)noexcept {
        for(unsigned i=0;i<parameterCount;++i)
            if(!validOriginal(Parameter(i),initial[i]))return false;
        IngressSnapshot next;next.original=initial;
        writer_=next;
        for(auto& hazard:hazards_)hazard.store(vacant,std::memory_order_relaxed);
        for(auto& slot:slots_)slot=next;
        current_.store(0,std::memory_order_seq_cst);initialized_=true;return true;
    }
    // The one control writer only. Neither an audio reader nor a UI reader may
    // inspect this mirror, and it is not an overlapping lifecycle accessor.
    IngressSnapshot writerSnapshot()const noexcept {return writer_;}

    // Reuses h031's bounded hazard publication. A reader announces one current
    // slot, validates the index once and either holds it or returns false.
    // Failure changes no caller cursor. There is no spin or retry loop.
    template<class Hook=PublicationNoHook>
    bool tryPin(std::uint32_t reader,Pin& out,Hook hook={})noexcept {
        if(!initialized_ || reader>=Readers || out.owner_ ||
           hazards_[reader].load(std::memory_order_seq_cst)!=vacant)return false;
        const auto slot=current_.load(std::memory_order_seq_cst);hook(0);
        hazards_[reader].store(slot,std::memory_order_seq_cst);hook(1);
        if(current_.load(std::memory_order_seq_cst)!=slot){
            hazards_[reader].store(vacant,std::memory_order_seq_cst);return false;
        }
        out.owner_=this;out.reader_=reader;out.slot_=slot;return true;
    }
    PublicationResult apply(Parameter parameter,OriginalValue original)noexcept {
        if(!initialized_)return PublicationResult::Uninitialized;
        if(!validOriginal(parameter,original))return PublicationResult::Invalid;
        if(writer_.epoch==EpochLimit)return PublicationResult::Exhausted;
        auto next=writer_;const unsigned i=unsigned(parameter);
        next.original[i]=original;next.lastWriteEpoch[i]=++next.epoch;
        return publish(next);
    }
    // Atomic publication of an explicit selected-point batch. Every selected
    // point advances the nonwrapping epoch, including equal-value assignments.
    // Duplicate controls coalesce to their last selected point in the snapshot.
    // Existing h031 remains the owner of cumulative P/T/Mix delivery history;
    // this transport does not reconstruct intermediate writes from endpoints.
    PublicationResult applySelectedBatch(const Batch& batch)noexcept {
        if(!initialized_)return PublicationResult::Uninitialized;
        if(!batch.valid || batch.count>Batch::capacity)return PublicationResult::Invalid;
        std::uint32_t writes=0;
        for(unsigned n=0;n<batch.count;++n){
            const auto& point=batch.points[n];if(!point.selected)continue;
            if(!validOriginal(point.parameter,point.original))return PublicationResult::Invalid;
            ++writes;
        }
        if(writes>EpochLimit-writer_.epoch)return PublicationResult::Exhausted;
        if(writes==0)return PublicationResult::Accepted;
        auto next=writer_;
        for(unsigned n=0;n<batch.count;++n){
            const auto& point=batch.points[n];if(!point.selected)continue;
            const unsigned i=unsigned(point.parameter);
            next.original[i]=point.original;next.lastWriteEpoch[i]=++next.epoch;
        }
        return publish(next);
    }
private:
    PublicationResult publish(const IngressSnapshot& next)noexcept {
        const auto current=current_.load(std::memory_order_seq_cst);
        std::array<std::uint32_t,Readers> observed{};
        for(std::size_t r=0;r<Readers;++r)observed[r]=hazards_[r].load(std::memory_order_seq_cst);
        std::uint32_t chosen=vacant;
        for(std::uint32_t s=0;s<Slots;++s){
            if(s==current)continue;bool protectedSlot=false;
            for(auto h:observed)protectedSlot|=h==s;
            if(!protectedSlot){chosen=s;break;}
        }
        // Current plus at most Readers distinct hazards cannot cover all
        // Readers+2 slots, even when both readers remain parked indefinitely.
        if(chosen==vacant)return PublicationResult::Saturated;
        slots_[chosen]=next;current_.store(chosen,std::memory_order_seq_cst);
        writer_=next;return PublicationResult::Accepted;
    }
    std::array<IngressSnapshot,Slots> slots_{};
    std::array<std::atomic<std::uint32_t>,Readers> hazards_{};
    std::atomic<std::uint32_t> current_{0};
    IngressSnapshot writer_{};
    bool initialized_=false; // Modified only while ALL actors are quiescent.
};

class IngressCursor {
public:
    // Per-reader/actor state. DSP reset must not call this if pre-start or
    // unconsumed control ingress needs to survive. Control reset/restore may.
    void resetQuiescent()noexcept {lastWrite_.fill(0);epoch_=0;}
    std::uint32_t epoch()const noexcept {return epoch_;}
    // A successful read produces <=12 selected points ordered by last original
    // writer epoch. Re-reading the same snapshot is a valid empty batch. Failure
    // leaves BOTH output and cursor unchanged; callers can retain their image
    // and pass a separately initialized empty valid Batch on pin conflict.
    bool select(const IngressSnapshot& snapshot,Batch& output)noexcept {
        if(snapshot.epoch<epoch_)return false;
        std::array<unsigned,parameterCount> order{};unsigned count=0;std::uint32_t maximum=0;
        for(unsigned i=0;i<parameterCount;++i){
            const auto stamp=snapshot.lastWriteEpoch[i];
            if(stamp>snapshot.epoch || stamp<lastWrite_[i] ||
               !validOriginal(Parameter(i),snapshot.original[i]))return false;
            if(stamp!=lastWrite_[i] && stamp<=epoch_)return false;
            if(stamp>maximum)maximum=stamp;
            if(stamp!=lastWrite_[i])order[count++]=i;
        }
        if(maximum!=snapshot.epoch)return false;
        for(unsigned i=1;i<count;++i){
            const unsigned value=order[i];unsigned j=i;
            while(j && snapshot.lastWriteEpoch[order[j-1]]>snapshot.lastWriteEpoch[value]){
                order[j]=order[j-1];--j;
            }
            order[j]=value;
        }
        // Nonzero stamps must be unique: one original selected write owns each
        // epoch. This also rejects forged equal-epoch, different-control images.
        for(unsigned i=1;i<count;++i)
            if(snapshot.lastWriteEpoch[order[i-1]]==snapshot.lastWriteEpoch[order[i]])return false;
        Batch next;
        for(unsigned i=0;i<count;++i){const unsigned index=order[i];
            if(!next.append({Parameter(index),snapshot.original[index],true}))return false;
        }
        output=next;lastWrite_=snapshot.lastWriteEpoch;epoch_=snapshot.epoch;return true;
    }
private:
    std::array<std::uint32_t,parameterCount> lastWrite_{};
    std::uint32_t epoch_=0;
};
static_assert(std::is_trivially_copyable<IngressCursor>::value,"reader owns no heap/host handles");
} // namespace focus::controlDelivery
