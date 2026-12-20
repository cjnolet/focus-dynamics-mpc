#pragma once
#include <atomic>
#include <algorithm>
#include <cmath>
#include <cstdint>
#include <cstring>

namespace focus {
// G027 STUDY: G016's SC atomic fixed slots, post-claim recheck and hazards.
// Exactly two writers (audio and serialized control); four hazard indices may
// be shared by readers. SC post-validation rejects slot reuse during a copy.
// Concurrent lifecycle/process and token wrap are outside the contract.
class CommittedOutput {
public:
    enum class Origin : std::uint32_t { Manual=0, QuickMatch=1, RestoredQuickMatch=2 };
    struct Record {
        float normalized=0.f;
        double effectiveDb=0.;
        std::uint32_t hostWriteEpoch=0,token=0,resetEpoch=0;
        Origin origin=Origin::Manual;
        bool exactOrigin()const noexcept{return origin!=Origin::Manual;}
    };
    struct Reservation {int slot=-1;explicit operator bool()const noexcept{return slot>=0;}};
    static constexpr unsigned slotCount=8,readerCount=5;
    static std::uint32_t bits(float n)noexcept{std::uint32_t b;std::memcpy(&b,&n,4);return b;}
    // Exact F030 .1dB binary64 cached target. Input is the SDK's plain float,
    // but the effective value MUST be this canonical target, never that float.
    static double canonicalDb(float n)noexcept {
        const double x=double(n),whole=std::floor(x);
        return whole+.1*std::floor((x-whole)*10.+.5);
    }
    bool tryRead(unsigned reader,Record& out)const noexcept {
        const auto t=active.load(),index=t&7u;
        hazards[reader].store(index+1u);
        if(active.load()!=t){hazards[reader].store(0);return false;}
        const auto& s=slots[index];const auto n=s.normalized.load();
        const auto d=std::uint64_t(s.low.load())|(std::uint64_t(s.high.load())<<32);
        out.resetEpoch=s.reset.load();out.hostWriteEpoch=s.host.load();out.origin=Origin(s.origin.load());out.token=t;
        std::memcpy(&out.normalized,&n,4);std::memcpy(&out.effectiveDb,&d,8);
        if(active.load()!=t){hazards[reader].store(0);return false;}
        hazards[reader].store(0);return true;
    }
    // Non-real-time reader. Audio instead tries once and retains
    // its last coherent committed image on conflict; its CAS then fails stale.
    Record read(unsigned reader)const noexcept {Record r;while(!tryRead(reader,r)){}return r;}
    Reservation reserve()noexcept {
        for(unsigned index=0;index<slotCount;++index) {
            if(protectedSlot(index))continue;
            std::uint32_t zero=0;
            if(slots[index].claimed.compare_exchange_strong(zero,1)) {
                if(!protectedSlot(index))return {int(index)};
                slots[index].claimed.store(0);
            }
        }
        return {};
    }
    void discard(Reservation r)noexcept{if(r)slots[r.slot].claimed.store(0);}
    // Every field is prepared BEFORE the sole CAS publication. Failed CAS
    // publishes nothing. Success includes origin even if a host save follows.
    bool commit(Reservation r,const Record& expected,Record value,Record& committed)noexcept {
        if(!r)return false;
        auto& s=slots[r.slot];std::uint64_t d;std::memcpy(&d,&value.effectiveDb,8);
        s.normalized.store(bits(value.normalized));s.low.store(std::uint32_t(d));s.high.store(std::uint32_t(d>>32));
        s.reset.store(value.resetEpoch);s.host.store(value.hostWriteEpoch);s.origin.store(std::uint32_t(value.origin));
        const auto next=((serial.fetch_add(1)+1u)<<3)|std::uint32_t(r.slot);
        auto old=expected.token;const bool ok=active.compare_exchange_strong(old,next);
        discard(r);if(ok){value.token=next;committed=value;}return ok;
    }
    bool quickMatch(const Record& expected,float normalized,double effectiveDb,Record& committed)noexcept {
        if(expected.resetEpoch==0xffffffffu)return false;
        Record next=expected;++next.resetEpoch;next.normalized=normalized;next.effectiveDb=effectiveDb;next.origin=Origin::QuickMatch;
        return commit(reserve(),expected,next,committed);
    }
    // One serialized external writer. Even identical n clears origin/increments
    // HostWriteEpoch. The control retry loop has no real-time latency claim.
    Record hostWrite(float n,float sdkPlain)noexcept {
        for(;;){auto previous=read(1);auto next=previous;next.normalized=n;
            next.effectiveDb=canonicalDb(sdkPlain);next.origin=Origin::Manual;++next.hostWriteEpoch;
            Record committed;if(commit(reserve(),previous,next,committed))return committed;}
    }
    // Successful empty-extra partial restore clears exact origin without
    // inventing an external write. Quiescent lifecycle only (G018 policy).
    bool restoreManual(const Record& expected,float sdkPlain,Record& committed)noexcept {
        auto next=expected;next.effectiveDb=canonicalDb(sdkPlain);next.origin=Origin::Manual;
        return commit(reserve(),expected,next,committed);
    }
    // Lifecycle only, nonconcurrent with process/control. State load callbacks
    // have already committed manual prefix; invalid/missing optional data leaves it manual.
    bool restoreExact(const Record& expected,double db,Record& committed)noexcept {
        auto next=expected;next.effectiveDb=db;next.origin=Origin::RestoredQuickMatch;
        return commit(reserve(),expected,next,committed);
    }
#if defined(FOCUS_G027_TEST)
    void testHazard(unsigned reader,unsigned slot)noexcept{hazards[reader].store(slot+1);}
    void clearTestHazard(unsigned reader)noexcept{hazards[reader].store(0);}
#endif
private:
    bool protectedSlot(unsigned index)const noexcept {
        if((active.load()&7u)==index)return true;
        for(const auto& h:hazards)if(h.load()==index+1u)return true;
        return false;
    }
    static_assert(std::atomic<std::uint32_t>::is_always_lock_free,"G027 needs lock-free32 atomics");
    struct Slot {std::atomic<std::uint32_t> claimed{0},normalized{0},low{0},high{0},host{0},origin{0},reset{0};};
    Slot slots[slotCount];std::atomic<std::uint32_t> active{0},serial{0};
    mutable std::atomic<std::uint32_t> hazards[readerCount]{{0},{0},{0},{0},{0}};
};
}
