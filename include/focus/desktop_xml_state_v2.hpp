#pragma once
#include "desktop_xml_state.hpp"
#include <vector>

namespace h038::desktopXml {
// The actual JUCE parser accepts incomplete/mismatched closing tags. Before
// invoking it, validate the structural envelope of the XML subset emitted by
// ValueTree::createXml: optional XML declaration, elements, quoted attributes,
// whitespace and self-closing children. DTD/comments/CDATA/text are outside
// this owned state schema. No external entity/source is resolved by this pass.
inline Status parseXml(const juce::String& input, juce::ValueTree& destination) {
    const auto text = input.trim().toStdString();
    if (text.size() > 65536) return {false, "xml-size"};
    std::size_t at = 0;
    if (text.compare(0, 5, "<?xml") == 0) {
        const auto end = text.find("?>", 5);
        if (end == std::string::npos) return {false, "xml-declaration"};
        at = end + 2;
    }
    std::vector<std::string> stack;
    bool sawRoot = false, finishedRoot = false;
    const auto nameChar = [](char c) {
        return (c >= 'a' && c <= 'z') || (c >= 'A' && c <= 'Z')
            || (c >= '0' && c <= '9') || c == '_' || c == '-' || c == ':' || c == '.';
    };
    while (at < text.size()) {
        if (std::isspace(static_cast<unsigned char>(text[at]))) { ++at; continue; }
        if (finishedRoot || text[at] != '<') return {false, "xml-outside-or-text"};
        ++at;
        bool closing = at < text.size() && text[at] == '/';
        if (closing) ++at;
        const auto start = at;
        while (at < text.size() && nameChar(text[at])) ++at;
        if (at == start) return {false, "xml-tag"};
        const auto name = text.substr(start, at - start);
        if (closing) {
            while (at < text.size() && std::isspace(static_cast<unsigned char>(text[at]))) ++at;
            if (at == text.size() || text[at++] != '>' || stack.empty() || stack.back() != name)
                return {false, "xml-close"};
            stack.pop_back();
            if (stack.empty()) finishedRoot = true;
            continue;
        }
        if (stack.empty()) {
            if (sawRoot || name != "FocusDynamics") return {false, "xml-root"};
            sawRoot = true;
        }
        char quote = 0;
        bool ended = false, selfClosing = false;
        for (; at < text.size(); ++at) {
            const char c = text[at];
            if (quote) { if (c == quote) quote = 0; continue; }
            if (c == '\'' || c == '"') { quote = c; continue; }
            if (c == '<') return {false, "xml-open-in-tag"};
            if (c == '>') {
                selfClosing = at > 0 && text[at - 1] == '/';
                ++at; ended = true; break;
            }
        }
        if (!ended || quote) return {false, "xml-open-tag"};
        if (!selfClosing) {
            if (stack.size() >= 16) return {false, "xml-depth"};
            stack.push_back(name);
        } else if (stack.empty()) finishedRoot = true;
    }
    if (!sawRoot || !finishedRoot || !stack.empty()) return {false, "xml-incomplete"};
    juce::XmlDocument document(input);
    auto xml = document.getDocumentElement();
    if (!xml || document.getLastParseError().isNotEmpty()) return {false, "xml-juce"};
    auto parsed = juce::ValueTree::fromXml(*xml);
    if (!parsed.isValid()) return {false, "xml-tree"};
    destination = std::move(parsed);
    return {true, "ok"};
}
} // namespace h038::desktopXml
