#pragma once
#include "desktop_output_parameter.hpp"
#include <array>
#include <cctype>
#include <cstdint>
#include <cstring>
#include <regex>
#include <sstream>
#include <locale>

namespace h038::desktopXml {
// H008 owned prototype. All stage/save/apply operations are non-real-time and
// quiescent with respect to audio, public setters and lifecycle. This codec
// does not create a production lifecycle/notification protocol.
using State = juce::AudioProcessorValueTreeState;
constexpr const char* extensionTag = "FOCUS_OUTPUT_AUTH";
constexpr std::array<const char*, 12> parameterIds = {{
    "bypass", "threshold", "auto_gain", "output", "speed", "knee", "priority",
    "tilt", "mix", "priority_freq", "priority_type", "priority_on_off" }};

template<class UInt, class Value> UInt bits(Value value) noexcept {
    static_assert(sizeof(UInt) == sizeof(Value));
    UInt result; std::memcpy(&result, &value, sizeof(result)); return result;
}
template<class UInt> juce::String hex(UInt value) {
    constexpr char digits[] = "0123456789abcdef";
    char result[sizeof(UInt) * 2 + 1]{};
    for (std::size_t i = 0; i < sizeof(UInt) * 2; ++i)
        result[i] = digits[(value >> ((sizeof(UInt) * 2 - 1 - i) * 4)) & 15];
    return result;
}
template<class UInt> bool parseHex(const juce::var& property, UInt& result) {
    if (!property.isString()) return false;
    const auto text = property.toString();
    if (text.length() != int(sizeof(UInt) * 2)) return false;
    UInt value = 0;
    for (auto c : text) {
        unsigned digit;
        if (c >= '0' && c <= '9') digit = unsigned(c - '0');
        else if (c >= 'a' && c <= 'f') digit = unsigned(c - 'a') + 10;
        else return false;
        value = UInt((value << 4) | UInt(digit));
    }
    result = value; return true;
}
inline bool number(const juce::var& property, double& result) {
    if (!(property.isString() || property.isDouble() || property.isInt() || property.isInt64())) return false;
    if (property.isString()) {
        // XML attributes are strings in actual JUCE ValueTree::fromXml.
        static const std::regex grammar(R"([+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:[eE][+-]?[0-9]+)?)");
        const auto s = property.toString().toStdString();
        if (!std::regex_match(s, grammar)) return false;
        std::istringstream input(s); input.imbue(std::locale::classic());
        input >> result;
        if (!input || input.peek() != std::char_traits<char>::eof()) return false;
    } else result = double(property);
    return std::isfinite(result);
}
struct Staged {
    juce::ValueTree ordinary;
    float normalized = 0.f;
    double effectiveDb = 0.;
    Origin origin = Origin::Manual;
    bool hadExtension = false;
};
struct Status { bool ok = false; juce::String reason; };
inline Status stage(const juce::ValueTree& input, const State& parameters, Staged& destination) {
    Staged proposed;
    if (!input.isValid() || !input.hasType("FocusDynamics")) return {false, "root"};
    const bool legacyGain=!input.hasProperty("focus_gain_range");
    if(!legacyGain && input.getProperty("focus_gain_range").toString()!="2")return {false,"gain-range-version"};
    std::array<bool, parameterIds.size()> seen{};
    juce::ValueTree outputTree, extension;
    for (const auto child : input) {
        if (child.hasType(extensionTag)) {
            if (extension.isValid()) return {false, "duplicate-extension"};
            extension = child;
            continue;
        }
        if (!child.hasType("PARAM")) {
            // APVTS's redirect walks every child, so an unknown id-bearing
            // child could otherwise alias a parameter despite its tag.
            if (child.hasProperty("id")) return {false, "unknown-id-bearing-child"};
            continue; // preserve harmless future root metadata
        }
        if (!child.getProperty("id").isString() || !child.hasProperty("value") || child.getNumChildren() != 0)
            return {false, "parameter-shape"};
        const auto id = child.getProperty("id").toString();
        std::size_t index = 0;
        while (index < parameterIds.size() && id != parameterIds[index]) ++index;
        if (index == parameterIds.size() || seen[index]) return {false, "unknown-or-duplicate-id"};
        seen[index] = true;
        double value;
        if (!number(child.getProperty("value"), value)) return {false, "parameter-number"};
        const auto* parameter = parameters.getParameter(id);
        if (!parameter) return {false, "missing-layout-id"};
        const auto& range = parameter->getNormalisableRange();
        if (value < double(range.start) || value > double(range.end)) {
            if(!(legacyGain && id=="output" && value>=-30. && value<=24.))return {false,"parameter-range"};
        }
        // Discrete bool/choice values are indices. Stepped float decimals use
        // JUCE's existing snap law; legacy valid floating decimal values remain valid.
        if (parameter->isDiscrete() && std::floor(value) != value) return {false, "parameter-discrete"};
        if (id == "output") outputTree = child;
    }
    for (bool present : seen) if (!present) return {false, "missing-id"};
    double outputValue;
    if (!number(outputTree.getProperty("value"), outputValue)) return {false, "output-number"};
    const auto* output = parameters.getParameter("output");
    proposed.normalized = output->convertTo0to1(float(outputValue));
    proposed.effectiveDb = DesktopOutputParameter::canonicalDb(output->convertFrom0to1(proposed.normalized));
    proposed.hadExtension = extension.isValid();
    bool migratedGain=false;
    if (extension.isValid()) {
        // Schema v1 is deliberately strict. Unknown extension fields reject
        // the whole state; unknown harmless ordinary metadata is retained.
        if (extension.getNumChildren() != 0 || extension.getNumProperties() != 4
            || !extension.getProperty("version").isString()
            || extension.getProperty("version").toString() != "1"
            || !extension.getProperty("origin").isString()) return {false, "extension-schema"};
        std::uint32_t rawBits; std::uint64_t exactBits;
        if (!parseHex(extension.getProperty("normalized_f32"), rawBits)
            || !parseHex(extension.getProperty("effective_f64"), exactBits)) return {false, "extension-hex"};
        float raw; double exact;
        std::memcpy(&raw, &rawBits, 4); std::memcpy(&exact, &exactBits, 8);
        if (!std::isfinite(raw) || raw < 0.f || raw > 1.f || !std::isfinite(exact)
            || exact < -60. || exact > (legacyGain?24.:12.)) return {false, "extension-range"};
        if (rawBits != bits<std::uint32_t>(proposed.normalized) || (legacyGain && outputValue>12.)) {
            if(!legacyGain || outputValue < -30. || outputValue >24.)return {false,"normalized-prefix-binding"};
            // Use the layout's established decimal-canonicalization policy,
            // rebuilt at the old bounds rather than its captured new lambdas.
            juce::NormalisableRange<float> plainOld(-30.f,24.f,.1f);
            const float snapped=float(std::round(double(plainOld.snapToLegalValue(float(outputValue)))*10.)/10.);
            if(rawBits!=bits<std::uint32_t>(plainOld.convertTo0to1(snapped)))return {false,"legacy-normalized-prefix-binding"};
            migratedGain=true;
        }
        if(migratedGain && (exact < -30. || exact > 24.))return {false,"legacy-extension-range"};
        if(!migratedGain && (exact < -60. || exact > 12.))return {false,"current-extension-range"};
        const auto origin = extension.getProperty("origin").toString();
        if (origin == "manual") proposed.origin = Origin::Manual;
        else if (origin == "quick-match") proposed.origin = Origin::QuickMatch;
        else if (origin == "restored-quick-match") proposed.origin = Origin::RestoredQuickMatch;
        else return {false, "origin"};
        if (proposed.origin == Origin::Manual) {
            const double expected=migratedGain?DesktopOutputParameter::canonicalDb(float(outputValue)):proposed.effectiveDb;
            if (exactBits != bits<std::uint64_t>(expected)) return {false, "manual-law-binding"};
        } else if(migratedGain){
            juce::NormalisableRange<float> oldRange(-30.f,24.f,.1f);
            const float oldPlain=float(std::round(double(oldRange.snapToLegalValue(float(exact)))*10.)/10.);
            if(rawBits!=bits<std::uint32_t>(oldRange.convertTo0to1(oldPlain)))return {false,"legacy-exact-normalized-binding"};
        } else if (rawBits != bits<std::uint32_t>(output->convertTo0to1(float(exact))))return {false, "exact-normalized-binding"};
        proposed.normalized = migratedGain?output->convertTo0to1(float(std::clamp(exact,-60.,12.))):raw;
        proposed.effectiveDb = migratedGain?std::clamp(exact,-60.,12.):exact;
    }
    proposed.ordinary = input.createCopy();
    auto copyExtension = proposed.ordinary.getChildWithName(extensionTag);
    if (copyExtension.isValid()) proposed.ordinary.removeChild(copyExtension, nullptr);
    proposed.ordinary.setProperty("focus_gain_range","2",nullptr);
    proposed.ordinary.getChildWithProperty("id","output").setProperty("value",output->convertFrom0to1(proposed.normalized),nullptr);
    destination = std::move(proposed); // only write staged destination on success
    return {true, "ok"};
}
inline Status save(State& state, const DesktopOutputParameter& output, juce::ValueTree& destination) {
    DesktopOutputParameter::Record record;
    if (!output.tryValueSnapshot(2,record)) return {false,"snapshot-conflict"};
    auto tree = state.copyState();
    tree.setProperty("focus_gain_range","2",nullptr);
    for (int i = tree.getNumChildren(); --i >= 0;)
        if (tree.getChild(i).hasType(extensionTag)) tree.removeChild(i, nullptr);
    // APVTS's float cache can lag an audio commit. Save associated prefix from
    // the same coherent record as the exact extension, not that cache.
    tree.getChildWithProperty("id", "output").setProperty(
        "value", output.convertFrom0to1(record.normalized), nullptr);
    juce::ValueTree extension(extensionTag);
    extension.setProperty("version", "1", nullptr);
    extension.setProperty("normalized_f32", hex(bits<std::uint32_t>(record.normalized)), nullptr);
    extension.setProperty("effective_f64", hex(bits<std::uint64_t>(record.effectiveDb)), nullptr);
    const char* origin = record.origin == Origin::Manual ? "manual"
        : record.origin == Origin::QuickMatch ? "quick-match" : "restored-quick-match";
    extension.setProperty("origin", origin, nullptr);
    tree.appendChild(extension, nullptr);
    destination=std::move(tree);
    return {true,"ok"};
}
} // namespace h038::desktopXml
