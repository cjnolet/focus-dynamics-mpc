#pragma once
#include <cmath>
#include <cstddef>
#include <cstdint>
#include <cstring>
#include <string_view>
#include "quick_match_state.hpp"

namespace focus {
// G018 STUDY: call only from serialized, quiescent state ingress. Validation
// never writes parameters/custom state. Unknown IDs and duplicate records keep
// the SDK's ordinary ignore/last-write semantics.
struct StateIngress {
    static constexpr std::size_t maxBytes = 1024 * 1024;
    static constexpr std::uint32_t maxRecords = 4096;
    struct Result { std::uint32_t version=0, records=0, extraBytes=0; };
    template<class Plugin>
    static bool validate(const std::uint8_t* data, std::size_t bytes,
                         const Plugin& plugin, Result& result) noexcept {
        if (!data || bytes < 16 || bytes > maxBytes || std::memcmp(data,"MPCP",4)) return false;
        std::size_t pos=4;
        auto need=[&](std::size_t n) { return n <= bytes-pos; };
        auto u32=[&](std::uint32_t& value) {
            if (!need(4)) return false;
            value=0;
            for (int j=0;j<4;++j) value|=std::uint32_t(data[pos++])<<(8*j);
            return true;
        };
        auto f32=[&](float& value) {
            std::uint32_t bits=0;
            if (!u32(bits)) return false;
            std::memcpy(&value,&bits,4);
            return std::isfinite(value);
        };
        Result parsed;
        if (!u32(parsed.version) || (parsed.version!=1 && parsed.version!=2) ||
            !u32(parsed.records) || parsed.records>maxRecords) return false;
        float output=plugin.getNormalised(0);
        for (std::uint32_t k=0;k<parsed.records;++k) {
            if (!need(1)) return false;
            const std::size_t idBytes=data[pos++];
            if (!need(idBytes)) return false;
            const std::string_view id(reinterpret_cast<const char*>(data+pos),idBytes);
            pos+=idBytes;
            float plain=0.f, norm=-1.f;
            if (!f32(plain) || (parsed.version==2 && !f32(norm))) return false;
            // Output's prospective value must exactly follow the unchanged SDK
            // range-migration rule, including duplicate last-write behavior.
            if (id==plugin.param(0).id) {
                const auto& parameter=plugin.param(0);
                if (norm>=0.f && norm<=1.f &&
                    std::fabs(parameter.toPlain(norm)-plain)<=1e-4f*(1.f+std::fabs(plain))) output=norm;
                else output=parameter.toNormalised(plain);
            }
        }
        if (!u32(parsed.extraBytes) || parsed.extraBytes!=bytes-pos) return false;
        if (parsed.extraBytes) {
            if (parsed.version!=2) return false;
            QuickMatchState::Value value;
            if (!QuickMatchState::decode(data+pos,parsed.extraBytes,value) ||
                !QuickMatchState::sameNormalized(value.normalized,output) ||
                !QuickMatchState::sameNormalized(plugin.param(0).toNormalised(float(value.exactDb)),value.normalized)) return false;
        }
        result=parsed;
        return true;
    }
};
}
