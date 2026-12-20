#pragma once
#include <array>
#include <atomic>
#include <cstdint>
#include <limits>
#include <type_traits>
#include "history_native.hpp"

namespace h031 {
// One serialized/non-reentrant writer. At most Readers uniquely owned reader
// channels, one live Pin per channel. Constructor/destruction are quiescent.
// Snapshot acquisition has ONE attempt; false means no snapshot was acquired.
// Pins cannot outlive this object. No thread may access slots except via Pin.
// With Slots >= Readers+2 each valid non-wrapping write finds a slot even when
// all readers remain paused. Every accepted request updates cumulative H007
// history; readers may observe only a later cumulative publication.
struct Snapshot {
    h007::History history{};
    std::array<float,3> publicRaw{{.5f,.5f,1.f}};
    std::uint32_t epoch=0;
};
enum class Applied { Accepted, Invalid, Saturated, Exhausted };
struct NoHook { void operator()(int) const noexcept {} };

template<std::size_t Readers=2,std::size_t Slots=Readers+2>
class Publication {
    static_assert(Readers>0 && Slots>1 && Slots<0xffffffffu,"bounded indices");
    static_assert(std::atomic<std::uint32_t>::is_always_lock_free,
                  "requires always lock-free 32-bit atomics");
    static_assert(std::is_trivially_copyable<Snapshot>::value,"fixed payload");
    static constexpr std::uint32_t vacant=0xffffffffu;
public:
    class Pin {
        friend class Publication;
        Publication* owner_=nullptr;
        std::uint32_t reader_=0,slot_=0;
    public:
        Pin() noexcept = default;
        Pin(const Pin&)=delete;
        Pin& operator=(const Pin&)=delete;
        ~Pin(){release();}
        const Snapshot& value() const noexcept {return owner_->slots_[slot_];}
        void release() noexcept {
            if(owner_){owner_->hazards_[reader_].store(vacant,std::memory_order_seq_cst);owner_=nullptr;}
        }
    };
    Publication() noexcept { Snapshot s;for(int a=0;a<3;++a)s.history[a]=h007::reset(a,s.publicRaw[a]);resetQuiescent(s); }
    // ALL callers/readers must be quiescent. This is not a publication method
    // for a concurrent program/state/lifecycle mutation.
    void resetQuiescent(Snapshot s) noexcept {
        for(int a=0;a<3;++a)s.history[a].raw=s.publicRaw[a];
        s.epoch=0;writer_=s;
        for(auto& h:hazards_)h.store(vacant,std::memory_order_relaxed);
        for(auto& slot:slots_)slot=writer_;
        current_.store(0,std::memory_order_seq_cst);
    }
    // The ONE serialized writer only; never a reader/audio/lifecycle-overlap
    // accessor. A separate UI publication can copy the accepted held targets.
    Snapshot writerSnapshot() const noexcept {return writer_;}
    Publication(const Publication&)=delete;
    Publication& operator=(const Publication&)=delete;

    // Hook is instrumentation only: stage 0 after first index load, stage 1
    // after announcement. Production uses NoHook, which never blocks/calls out.
    template<class Hook=NoHook>
    bool tryPin(std::uint32_t reader,Pin& out,Hook hook={}) noexcept {
        if(reader>=Readers || out.owner_ || hazards_[reader].load(std::memory_order_seq_cst)!=vacant)return false;
        const auto s=current_.load(std::memory_order_seq_cst);
        hook(0);
        hazards_[reader].store(s,std::memory_order_seq_cst);
        hook(1);
        if(current_.load(std::memory_order_seq_cst)!=s){
            hazards_[reader].store(vacant,std::memory_order_seq_cst);return false;
        }
        out.owner_=this;out.reader_=reader;out.slot_=s;return true;
    }
    Applied apply(int axis,float originalRequest,float publicNormalized) noexcept {
        if(axis<0 || axis>2 || !std::isfinite(originalRequest) || originalRequest<0.f || originalRequest>1.f ||
           !std::isfinite(publicNormalized) || publicNormalized<0.f || publicNormalized>1.f)return Applied::Invalid;
        if(writer_.epoch==std::numeric_limits<std::uint32_t>::max())return Applied::Exhausted;
        const auto current=current_.load(std::memory_order_seq_cst);
        // Sample each hazard ONCE. Rescanning per candidate could chase moving
        // readers and falsely report saturation despite the cardinality bound.
        std::array<std::uint32_t,Readers> observed{};
        for(std::size_t r=0;r<Readers;++r)
            observed[r]=hazards_[r].load(std::memory_order_seq_cst);
        std::uint32_t chosen=vacant;
        for(std::uint32_t s=0;s<Slots;++s){
            if(s==current)continue;
            bool protectedSlot=false;
            for(auto h:observed)protectedSlot |= h==s;
            if(!protectedSlot){chosen=s;break;}
        }
        if(chosen==vacant)return Applied::Saturated; // no writer mutation
        Snapshot next=writer_;
        h007::write(next.history[axis],axis,originalRequest); // exact H007 equations
        next.publicRaw[axis]=publicNormalized;
        // H007 serial encoder binds raw to the SAME public snapshot; original
        // request raw is not needed by any subsequent H007 dispatch equation.
        for(int a=0;a<3;++a)next.history[a].raw=next.publicRaw[a];
        ++next.epoch;
        slots_[chosen]=next; // never current or protected at selection
        current_.store(chosen,std::memory_order_seq_cst);
        writer_=next;
        return Applied::Accepted;
    }
private:
    std::array<Snapshot,Slots> slots_{};
    std::array<std::atomic<std::uint32_t>,Readers> hazards_{};
    std::atomic<std::uint32_t> current_{0};
    Snapshot writer_{}; // accessed by the ONE serialized writer only
};
} // namespace h031
