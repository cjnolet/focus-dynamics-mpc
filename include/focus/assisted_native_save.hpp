#pragma once
#include <array>
#include <atomic>
#include <cstdint>
#include <type_traits>
#include "history_native.hpp"
#include "committed_output.hpp"

namespace h050 {
// These 15 SDK controls are written ONLY by the one serialized control actor.
// Monitor/curve/spectrum samples in the ordinary 387-record envelope are NOT
// part of this transaction. QuickMatch is a zero-valued momentary user control.
struct Snapshot {
    h007::History history{};
    focus::CommittedOutput::Record output{};
    std::array<float,15> user{};
};
struct NoHook { void operator()(int) const noexcept {} };
enum class Path { Pending, Direct, Assisted };

// H047 Need/Claimed/Ready protocol, specialized to one serialized nonRT saver.
// One writer publishes at logical-operation completion. Audio never accesses
// this object. Three slots guarantee a free slot with one paused saver pin.
// Save may retry indefinitely under an unfair schedule; writer never retries,
// waits, allocates, or calls a non-test hook. All lifecycle is quiescent.
template<unsigned TagBits=28>
class Assisted {
    static_assert(TagBits>0 && TagBits<=28,"finite tag");
    static_assert(std::atomic<std::uint32_t>::is_always_lock_free,"lockfree32");
    static_assert(std::is_trivially_copyable<Snapshot>::value,"fixed payload");
    static constexpr std::uint32_t vacant=0xffffffffu,mask=(1u<<TagBits)-1u;
    enum Phase:std::uint32_t { Idle,Need,Claimed,Ready };
    static constexpr std::uint32_t pack(std::uint32_t t,Phase p){return (t<<2)|p;}
    std::array<Snapshot,3> slots_{};
    std::atomic<std::uint32_t> current_{0},hazard_{vacant},request_{0};
    Snapshot writer_{},box_{};
    std::uint32_t saveTag_=0;
    bool active_=false; // ONE serialized saver only
public:
    class Pin {
        friend class Assisted;
        Assisted* owner_=nullptr;std::uint32_t slot_=0;
    public:
        Pin()=default;Pin(const Pin&)=delete;Pin& operator=(const Pin&)=delete;
        ~Pin(){release();}
        const Snapshot& value()const noexcept{return owner_->slots_[slot_];}
        void release()noexcept{if(owner_){owner_->hazard_.store(vacant,std::memory_order_seq_cst);owner_=nullptr;}}
    };
    Assisted()=default;Assisted(const Assisted&)=delete;Assisted& operator=(const Assisted&)=delete;
    void resetQuiescent(Snapshot s)noexcept {
        writer_=box_=s;for(auto& q:slots_)q=s;
        hazard_.store(vacant,std::memory_order_relaxed);current_.store(0,std::memory_order_seq_cst);
        request_.store(0,std::memory_order_seq_cst);saveTag_=0;active_=false;
    }
    Snapshot writerCopy()const noexcept{return writer_;} // writer only
    template<class Hook=NoHook> void publish(Snapshot s,Hook hook={})noexcept {
        const auto cur=current_.load(std::memory_order_seq_cst),h=hazard_.load(std::memory_order_seq_cst);
        std::uint32_t chosen=0;
        for(std::uint32_t k=0;k<3;++k)if(k!=cur&&k!=h){chosen=k;break;}
        slots_[chosen]=s;writer_=s;current_.store(chosen,std::memory_order_seq_cst);hook(0);
        auto r=request_.load(std::memory_order_seq_cst);if((r&3u)!=Need)return;
        hook(1);const auto claimed=(r&~3u)|Claimed;
        if(!request_.compare_exchange_strong(r,claimed,std::memory_order_seq_cst))return;
        hook(2);box_=s;hook(3);auto expected=claimed;
        const bool ack=request_.compare_exchange_strong(expected,(claimed&~3u)|Ready,std::memory_order_seq_cst);
        hook(ack?4:5);
    }
    template<class Hook=NoHook> bool tryPin(Pin& p,Hook hook={})noexcept {
        if(p.owner_ || hazard_.load(std::memory_order_seq_cst)!=vacant)return false;
        const auto s=current_.load(std::memory_order_seq_cst);hook(0);
        hazard_.store(s,std::memory_order_seq_cst);hook(1);
        if(current_.load(std::memory_order_seq_cst)!=s){hazard_.store(vacant,std::memory_order_seq_cst);return false;}
        p.owner_=this;p.slot_=s;return true;
    }
    bool beginSave()noexcept {
        if(active_)return false;
        saveTag_=(saveTag_+1u)&mask;active_=true;request_.store(pack(saveTag_,Need),std::memory_order_seq_cst);return true;
    }
    void cancelSave()noexcept {
        if(active_){request_.exchange(pack(saveTag_,Idle),std::memory_order_seq_cst);active_=false;}
    }
    template<class Hook=NoHook> Path stepSave(Snapshot& out,Hook hook={})noexcept {
        if(!active_)return Path::Pending;
        if(request_.load(std::memory_order_seq_cst)==pack(saveTag_,Ready)){
            // Only saver clears Ready; writer claims Need only. Box immutable.
            out=box_;cancelSave();return Path::Assisted;
        }
        Pin pin;if(!tryPin(pin,hook))return Path::Pending;
        out=pin.value();pin.release();cancelSave();return Path::Direct;
    }
#if defined(FOCUS_H050_TEST)
    std::uint32_t requestForTest()const noexcept{return request_.load(std::memory_order_seq_cst);}
#endif
};
} // namespace h050
