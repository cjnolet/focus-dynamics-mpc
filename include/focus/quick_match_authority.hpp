#pragma once
#include <atomic>
#include <cstdint>

// Owned G004 prototype. These generations detect ordered host writes, including
// same-value writes. They do NOT make the SDK's store-then-callback atomic.
namespace focus {
class QuickMatchAuthority {
public:
    struct Ticket {
        std::uint32_t output=0,request=0,requestOutput=0;
        bool pending=false;
    };
    class OwnedWrite {
    public:
        explicit OwnedWrite(const void* owner) noexcept : previous(ownedOwner) {ownedOwner=owner;}
        ~OwnedWrite() {ownedOwner=previous;}
        OwnedWrite(const OwnedWrite&)=delete;
        OwnedWrite& operator=(const OwnedWrite&)=delete;
    private:
        const void* previous;
    };
    static bool isOwned(const void* owner) noexcept {return ownedOwner==owner;}
    void outputWritten() noexcept {output.fetch_add(1,std::memory_order_acq_rel);}
    void buttonWritten(bool down) noexcept {
        requestOutput.store(output.load(std::memory_order_acquire),std::memory_order_relaxed);
        pending.store(down,std::memory_order_relaxed);
        request.fetch_add(1,std::memory_order_release);
    }
    Ticket ticket() const noexcept {
        // Single-callback completion / ordinary ordered-call class only.
        Ticket t;t.request=request.load(std::memory_order_acquire);
        t.output=output.load(std::memory_order_acquire);
        t.requestOutput=requestOutput.load(std::memory_order_relaxed);
        t.pending=pending.load(std::memory_order_relaxed);return t;
    }
    bool canConsume(Ticket t) const noexcept {
        return t.pending && t.requestOutput==t.output && stillCurrent(t);
    }
    bool stillCurrent(Ticket t) const noexcept {
        return t.output==output.load(std::memory_order_acquire) &&
               t.request==request.load(std::memory_order_acquire);
    }
    bool sameRequest(Ticket t) const noexcept {return t.request==request.load(std::memory_order_acquire);}
    void consumed(Ticket t) noexcept {
        if(sameRequest(t))pending.store(false,std::memory_order_relaxed);
    }
    void cancelRequests() noexcept {pending.store(false,std::memory_order_relaxed);request.fetch_add(1,std::memory_order_release);}
    void reset() noexcept {
        outputWritten();pending.store(false,std::memory_order_relaxed);
        request.fetch_add(1,std::memory_order_release);
    }
    std::uint32_t outputGeneration() const noexcept {return output.load(std::memory_order_acquire);}
private:
    static inline thread_local const void* ownedOwner=nullptr;
    static_assert(std::atomic<std::uint32_t>::is_always_lock_free,"Authority generations require lock-free32bit atomics");
    std::atomic<std::uint32_t> output{0},request{0},requestOutput{0};
    std::atomic<bool> pending{false};
};
}
