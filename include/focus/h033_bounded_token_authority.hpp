#pragma once
#include <array>
#include <atomic>
#include <cmath>
#include <cstdint>
#include <cstring>
#include <utility>

namespace h033 {
enum class Origin : unsigned { Manual, QuickMatch, RestoredQuickMatch };
// OWNED RESEARCH: ONE serialized manual writer, ONE action writer, R exclusive
// registered reader channels (the action writer also needs one), quiescent life.
// Every action/notification identity MUST retain its move-only lease. A copied
// Record is a value snapshot, NOT a durable generation/epoch/notification token.
// H033 codec-bound desktop reuse of H030. Quiescent restore added below.
// Desktop lock-free64 only; no concurrent lifecycle or MPC integration here.
template<class Codec, unsigned TagBits=32, unsigned R=4, unsigned S=4>
class BoundedTokenAuthority {
    static_assert(TagBits>=4 && TagBits<=32, "tag test width");
    static constexpr std::uint32_t ExactBit=std::uint32_t(std::uint64_t(1)<<(TagBits-1));
    static constexpr std::uint32_t ManualMax=ExactBit-1;
    static_assert(ManualMax>=R+2, "R+2 distinct nonzero manual tokens required");
    static_assert(S>0 && S<=ExactBit, "slot index must fit exact namespace");
    static_assert(std::atomic<std::uint64_t>::is_always_lock_free, "desktop lock-free64 required");
    static_assert(std::atomic<std::uint32_t>::is_always_lock_free, "lock-free32 hazards required");
    static_assert(std::atomic<bool>::is_always_lock_free, "lock-free registration required");
public:
    static constexpr unsigned Readers=R, Slots=S, TagWidth=TagBits;
    struct Record { std::uint64_t word=0; float normalized=0; double effectiveDb=0; bool exact=false; Origin origin=Origin::Manual; };
    struct Operation { unsigned manualChoices=0, hazardLoads=0, slotScans=0, publicationStores=0, cas=0; };
    class Lease {
    public:
        Lease() noexcept=default;
        ~Lease() { if(owner) owner->release(*this); }
        Lease(const Lease&)=delete;
        Lease& operator=(const Lease&)=delete;
        Lease(Lease&& other) noexcept : owner(other.owner), channel(other.channel), record(other.record) { other.owner=nullptr; }
        Lease& operator=(Lease&&)=delete;
        bool live() const noexcept { return owner!=nullptr; }
        const Record& value() const noexcept { return record; }
    private:
        friend class BoundedTokenAuthority;
        const BoundedTokenAuthority* owner=nullptr;
        unsigned channel=0;
        Record record{};
    };
    explicit BoundedTokenAuthority(const Codec& c,float initial) noexcept : codec(c) { publication.store(pack(initial,1),std::memory_order_seq_cst); }
    BoundedTokenAuthority(const BoundedTokenAuthority&)=delete;
    BoundedTokenAuthority& operator=(const BoundedTokenAuthority&)=delete;

    // Canonical normalized finite input is an adapter precondition. Snapshot R
    // hazards once; at most R+1 manual tags (including current) are excluded.
    // The first R+2 distinct cyclic candidates therefore contain a free token.
    // The final candidate needs no fallback/failure branch: it is free by count.
    // A late announcement may acquire the newly published equal word at its
    // recheck; it cannot preserve an unannounced predecessor's identity.
    void hostWrite(float n) noexcept {
        manualOp={};
        const auto current=tag(publication.load(std::memory_order_seq_cst));
        std::array<std::uint32_t,R> announced{};
        for(unsigned r=0;r<R;++r) { announced[r]=hazards[r].load(std::memory_order_seq_cst); ++manualOp.hazardLoads; }
        auto candidate=next(manualCursor);
        auto excluded=[&](std::uint32_t t) noexcept {
            if(current==t) return true;
            for(auto h:announced) if(h==t) return true;
            return false;
        };
        unsigned skipped=0;
        for(;skipped<R+1 && excluded(candidate);++skipped) candidate=next(candidate);
        manualOp.manualChoices=skipped+1;
        manualCursor=candidate;
        publication.store(pack(n,candidate),std::memory_order_seq_cst);
        manualOp.publicationStores=1;
    }
    float normalized() const noexcept { return raw(word()); }
    std::uint64_t word() const noexcept { return publication.load(std::memory_order_seq_cst); }
    const Operation& lastManual() const noexcept { return manualOp; } // manual writer or after join only
    const Operation& lastAction() const noexcept { return actionOp; } // action writer or after join only

    // Registration is bounded and can fail. A live output is left unchanged.
    // No retry: a changed publication leaves output unchanged and unregistered.
    bool acquire(unsigned channel,Lease& out) const noexcept {
        return acquireImpl(channel,out,[]() noexcept {});
    }
    void release(Lease& lease) const noexcept {
        if(lease.owner!=this) return;
        hazards[lease.channel].store(0,std::memory_order_seq_cst);
        claimed[lease.channel].store(false,std::memory_order_seq_cst);
        lease.owner=nullptr;
    }
    bool isCurrent(const Lease& lease) const noexcept {
        return lease.owner==this && publication.load(std::memory_order_seq_cst)==lease.record.word;
    }
    // Exactly one attempt. Live lease remains held through CAS. On success it
    // retargets to the committed exact slot before another action may start.
    // Caller may move this lease into a bounded deferred-notification queue.
    bool tryAction(Lease& expected,float n,double db,Record& out) noexcept {
        return actionImpl(expected,n,db,out,[]() noexcept {});
    }
    float exactNorm(double db) const noexcept { return codec.exactNorm(db); }
    double manualDb(float n) const noexcept { return codec.manualDb(n); }
    bool coherent(const Record& r) const noexcept {
        if(bits(r.normalized)!=std::uint32_t(r.word)) return false;
        const auto t=tag(r.word);
        if(r.exact) return (t&ExactBit) && (t&~ExactBit)<S && std::isfinite(r.effectiveDb) &&
            r.effectiveDb>=-30. && r.effectiveDb<=24. && r.origin!=Origin::Manual && bits(exactNorm(r.effectiveDb))==bits(r.normalized);
        return t>0 && t<=ManualMax && r.origin==Origin::Manual && r.effectiveDb==manualDb(r.normalized);
    }
    // QUIESCENT ONLY: caller has stopped every writer/acquisition/callback and
    // drained all leased work. The claimed scan detects retained leases only;
    // it is not a concurrent lifecycle barrier. Invalid input leaves all state
    // unchanged. No Record/token is accepted as recall authority.
    bool tryRestoreQuiescent(float n,double db,Origin incoming,Record& out) noexcept {
        if (!std::isfinite(n)||n<0.f||n>1.f||!std::isfinite(db)||db< -30.||db>24.||
            bits(codec.canonicalNorm(n))!=bits(n)) return false;
        if(incoming!=Origin::Manual && incoming!=Origin::QuickMatch && incoming!=Origin::RestoredQuickMatch) return false;
        if(incoming==Origin::Manual) {
            if(doubleBits(db)!=doubleBits(manualDb(n))) return false;
        } else if(bits(n)!=bits(exactNorm(db))) return false;
        for(unsigned r=0;r<R;++r) if(claimed[r].load(std::memory_order_seq_cst)) return false;
        if(incoming==Origin::Manual) {
            hostWrite(n); const auto w=word();out={w,n,db,false,Origin::Manual};
        } else {
            const Record restored{pack(n,ExactBit),n,db,true,Origin::RestoredQuickMatch};
            slots[0]=restored;publication.store(restored.word,std::memory_order_seq_cst);out=restored;
        }
        return true;
    }
    static std::uint32_t token(std::uint64_t w) noexcept { return tag(w); }
#ifdef H033_TEST
    template<class Hook> bool testAcquire(unsigned c,Lease& out,Hook h) const noexcept { return acquireImpl(c,out,h); }
    template<class Hook> bool testAction(Lease& e,float n,double db,Record& out,Hook h) noexcept { return actionImpl(e,n,db,out,h); }
    static constexpr std::uint32_t testManualMax=ManualMax;
#endif
private:
    template<class Hook> bool acquireImpl(unsigned c,Lease& out,Hook beforeAnnounce) const noexcept {
        if(c>=R || out.owner) return false;
        bool free=false;
        if(!claimed[c].compare_exchange_strong(free,true,std::memory_order_seq_cst,std::memory_order_seq_cst)) return false;
        const auto a=publication.load(std::memory_order_seq_cst);
        beforeAnnounce(); // empty in the measured component API; test-only seam
        const auto t=tag(a);
        hazards[c].store(t,std::memory_order_seq_cst);
        if(publication.load(std::memory_order_seq_cst)!=a) {
            hazards[c].store(0,std::memory_order_seq_cst);
            claimed[c].store(false,std::memory_order_seq_cst);
            return false;
        }
        Record record;
        if(t&ExactBit) record=slots[t&~ExactBit];
        else record={a,raw(a),manualDb(raw(a)),false};
        out.channel=c;out.record=record;out.owner=this;
        return true;
    }
    template<class Hook> bool actionImpl(Lease& expected,float n,double db,Record& out,Hook beforeCas) noexcept {
        actionOp={};
        if(expected.owner!=this || !std::isfinite(db) || db< -30. || db>24. ||
           !std::isfinite(n) || n<0.f || n>1.f || bits(n)!=bits(exactNorm(db))) return false;
        const auto current=publication.load(std::memory_order_seq_cst);
        if(current!=expected.record.word) return false;
        std::array<std::uint32_t,R> announced{};
        for(unsigned r=0;r<R;++r) { announced[r]=hazards[r].load(std::memory_order_seq_cst); ++actionOp.hazardLoads; }
        for(unsigned s=0;s<S;++s) {
            ++actionOp.slotScans;
            const auto t=ExactBit|s;
            bool unavailable=tag(current)==t;
            for(auto h:announced) if(h==t) unavailable=true;
            if(unavailable) continue;
            const Record staged{pack(n,t),n,db,true,Origin::QuickMatch};
            slots[s]=staged;
            beforeCas(); // empty in public API; no callback dispatch in component
            auto old=expected.record.word;
            ++actionOp.cas;
            if(!publication.compare_exchange_strong(old,staged.word,std::memory_order_seq_cst,std::memory_order_seq_cst)) return false;
            // Single action-writer class forbids another action until this call
            // returns; manual writer never reads/reuses exact payload storage.
            hazards[expected.channel].store(t,std::memory_order_seq_cst);
            expected.record=staged;
            out=staged;
            return true;
        }
        return false;
    }
    static std::uint64_t doubleBits(double x) noexcept { std::uint64_t b;std::memcpy(&b,&x,8);return b; }
    static std::uint32_t bits(float n) noexcept { std::uint32_t b;std::memcpy(&b,&n,4);return b; }
    static float raw(std::uint64_t w) noexcept { const auto b=std::uint32_t(w);float n;std::memcpy(&n,&b,4);return n; }
    static std::uint32_t tag(std::uint64_t w) noexcept { return std::uint32_t(w>>32); }
    static std::uint64_t pack(float n,std::uint32_t t) noexcept { return (std::uint64_t(t)<<32)|bits(n); }
    static std::uint32_t next(std::uint32_t t) noexcept { return t==ManualMax?1:t+1; }
    const Codec& codec;
    std::atomic<std::uint64_t> publication{};
    mutable std::array<std::atomic<std::uint32_t>,R> hazards{};
    mutable std::array<std::atomic<bool>,R> claimed{};
    std::array<Record,S> slots{};
    std::uint32_t manualCursor=1;
    Operation manualOp{},actionOp{};
};
}
