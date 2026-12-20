#pragma once
#include <array>
#include <atomic>
#include <cstdint>
#include <type_traits>
#include "dynamics.hpp"
namespace focus {
// H017 protocol specialized for ONE audio writer and ONE serialized control
// reader. Constructors/reset/destruction quiescent; pins never outlive owner.
class TrimPublication {
public:
    struct Snapshot {double trim=0.;Parameters processed{};std::uint32_t valid=0,blockEpoch=0;};
private:
    static constexpr std::uint32_t vacant=0xffffffffu;
    static_assert(std::atomic<std::uint32_t>::is_always_lock_free,"32-bit atomics required");
    static_assert(std::is_trivially_copyable<Snapshot>::value,"fixed coherent image");
    std::array<Snapshot,3> slots_{};
    std::atomic<std::uint32_t> current_{0},hazard_{vacant};
public:
    class Pin {
        friend class TrimPublication;TrimPublication* owner_=nullptr;std::uint32_t slot_=0;
    public:
        Pin()=default;Pin(const Pin&)=delete;Pin& operator=(const Pin&)=delete;
        ~Pin(){if(owner_)owner_->hazard_.store(vacant,std::memory_order_seq_cst);}
        const Snapshot& value()const noexcept{return owner_->slots_[slot_];}
    };
    void reset() noexcept {for(auto& s:slots_)s={};hazard_.store(vacant);current_.store(0);}
    bool tryPin(Pin& out) noexcept {
        if(out.owner_ || hazard_.load(std::memory_order_seq_cst)!=vacant)return false;
        const auto s=current_.load(std::memory_order_seq_cst);
        hazard_.store(s,std::memory_order_seq_cst);
        if(current_.load(std::memory_order_seq_cst)!=s){hazard_.store(vacant,std::memory_order_seq_cst);return false;}
        out.owner_=this;out.slot_=s;return true;
    }
    void publish(const Snapshot& value) noexcept {
        const auto current=current_.load(std::memory_order_seq_cst);
        const auto protectedSlot=hazard_.load(std::memory_order_seq_cst);
        for(std::uint32_t s=0;s<3;++s)if(s!=current && s!=protectedSlot){
            slots_[s]=value;current_.store(s,std::memory_order_seq_cst);return;
        }
    }
};
}
