#pragma once
#include <atomic>
#include <cmath>
#include <cstdint>
#include <cstring>
#include <vector>

namespace focus {
// Private G013 feasibility prototype. State calls must be quiescent and ordered.
// 32-bit atomic publication avoids requiring lock-free 64-bit atomics on ARM32.
// This does not make the SDK's parameter store/callback transaction atomic.
class QuickMatchState {
public:
    struct Value {float normalized=0;double exactDb=0;};
    static bool sameNormalized(float a,float b) noexcept {return std::memcmp(&a,&b,4)==0;}
    void clear() noexcept {valid.store(false,std::memory_order_release);}
    void publish(Value v) noexcept {
        sequence.fetch_add(1,std::memory_order_acq_rel);
        valid.store(false,std::memory_order_relaxed);
        std::uint32_t n;std::uint64_t d;std::memcpy(&n,&v.normalized,4);std::memcpy(&d,&v.exactDb,8);
        normalized.store(n,std::memory_order_relaxed);low.store(std::uint32_t(d),std::memory_order_relaxed);high.store(std::uint32_t(d>>32),std::memory_order_relaxed);
        valid.store(true,std::memory_order_release);sequence.fetch_add(1,std::memory_order_release);
    }
    bool read(Value& v) const noexcept {
        for(int attempt=0;attempt<4;++attempt) {
            const auto before=sequence.load(std::memory_order_acquire);
            if((before&1u)||!valid.load(std::memory_order_acquire))return false;
            const auto n=normalized.load(std::memory_order_relaxed);
            const std::uint64_t d=std::uint64_t(low.load(std::memory_order_relaxed))|(std::uint64_t(high.load(std::memory_order_relaxed))<<32);
            std::memcpy(&v.normalized,&n,4);std::memcpy(&v.exactDb,&d,8);
            if(sequence.load(std::memory_order_acquire)==before && valid.load(std::memory_order_acquire))return true;
        }
        return false;
    }
    static void encode(Value v,std::vector<std::uint8_t>& out) {
        out.clear();out.insert(out.end(),{'F','Q','M','O'});
        auto u32=[&](std::uint32_t n){for(int i=0;i<4;++i)out.push_back(std::uint8_t(n>>(i*8)));};
        std::uint32_t n;std::uint64_t d;std::memcpy(&n,&v.normalized,4);std::memcpy(&d,&v.exactDb,8);
        u32(1);u32(32);u32(1);u32(n);u32(std::uint32_t(d));u32(std::uint32_t(d>>32));u32(0);
    }
    static bool decode(const std::uint8_t* data,std::size_t size,Value& v,bool allowLegacyGain=false) noexcept {
        if(!data || size!=32 || std::memcmp(data,"FQMO",4))return false;
        auto u32=[&](int at){std::uint32_t n=0;for(int j=0;j<4;++j)n|=std::uint32_t(data[at+j])<<(8*j);return n;};
        if(u32(4)!=1 || u32(8)!=32 || u32(12)!=1 || u32(28)!=0)return false;
        const auto n=u32(16);const std::uint64_t d=std::uint64_t(u32(20))|(std::uint64_t(u32(24))<<32);
        std::memcpy(&v.normalized,&n,4);std::memcpy(&v.exactDb,&d,8);
        return std::isfinite(v.normalized)&&v.normalized>=0.f&&v.normalized<=1.f&&std::isfinite(v.exactDb)&&
            (allowLegacyGain?(v.exactDb>=-30.&&v.exactDb<=24.):(v.exactDb>=-60.&&v.exactDb<=12.));
    }
private:
    static_assert(std::atomic<std::uint32_t>::is_always_lock_free,"requires lockfree32 atomics");
    std::atomic<std::uint32_t> sequence{0},normalized{0},low{0},high{0};
    std::atomic<bool> valid{false};
};
}
