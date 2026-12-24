#include "../plugin/processor.cpp"
#include <cstdio>
#include <stdexcept>

static void require(bool ok,const char* why){if(!ok)throw std::runtime_error(why);}
static void loadTree(Processor& p,const juce::ValueTree& tree){
    auto xml=tree.createXml();juce::MemoryBlock bytes;
    juce::AudioProcessor::copyXmlToBinary(*xml,bytes);
    p.setStateInformation(bytes.getData(),int(bytes.getSize()));
}
int main(){try{
    juce::ScopedJuceInitialiser_GUI init;
    unsigned cases=0;
    for(bool exact:{false,true})for(float db:{-30.f,-18.1f,0.f,6.f,12.f,24.f}){
        Processor p;auto* output=p.parameters().getParameter("output");
        require(output->getNormalisableRange().start==-60 && output->getNormalisableRange().end==12,"desktop Output bounds");
        require(std::abs(output->convertFrom0to1(output->getDefaultValue()))<1e-5,"desktop 0 dB default");
        auto tree=p.parameters().copyState();tree.removeProperty("focus_gain_range",nullptr);
        tree.getChildWithProperty("id","output").setProperty("value",db,nullptr);
        juce::NormalisableRange<float> old(-30,24,.1f);
        const float snapped=float(std::round(double(old.snapToLegalValue(db))*10.)/10.);
        const float raw=old.convertTo0to1(snapped);
        const double effective=exact?double(db):h038::DesktopOutputParameter::canonicalDb(db);
        juce::ValueTree extension(h038::desktopXml::extensionTag);
        extension.setProperty("version","1",nullptr);
        extension.setProperty("normalized_f32",h038::desktopXml::hex(h038::desktopXml::bits<std::uint32_t>(raw)),nullptr);
        extension.setProperty("effective_f64",h038::desktopXml::hex(h038::desktopXml::bits<std::uint64_t>(effective)),nullptr);
        extension.setProperty("origin",exact?"quick-match":"manual",nullptr);
        tree.appendChild(extension,nullptr);loadTree(p,tree);
        require(p.stateAccepted(),"legacy desktop state rejected");
        require(std::abs(p.outputRecord().effectiveDb-std::clamp(effective,-60.,12.))<1e-10,"legacy desktop dB migration");
        juce::MemoryBlock saved;p.getStateInformation(saved);Processor q;
        q.setStateInformation(saved.getData(),int(saved.getSize()));
        require(q.stateAccepted() && q.outputRecord().effectiveDb==p.outputRecord().effectiveDb,"new desktop state roundtrip");++cases;
    }
    for(float db:{-60.f,-48.f,0.f,12.f}){
        Processor p;auto* output=p.parameters().getParameter("output");output->setValue(output->convertTo0to1(db));
        juce::MemoryBlock saved;p.getStateInformation(saved);Processor q;q.setStateInformation(saved.getData(),int(saved.getSize()));
        require(q.stateAccepted() && std::abs(q.outputRecord().effectiveDb-db)<1e-5,"new desktop endpoint recall");++cases;
    }
    for(const char* marker:{"2","3"}){
        Processor p;const auto before=p.outputRecord();auto tree=p.parameters().copyState();
        tree.setProperty("focus_gain_range",marker,nullptr);
        if(juce::String(marker)=="2")tree.getChildWithProperty("id","output").setProperty("value",24,nullptr);
        loadTree(p,tree);require(!p.stateAccepted(),"new out-of-range or unknown-version state must reject");
        require(p.outputRecord().effectiveDb==before.effectiveDb && p.outputRecord().normalized==before.normalized,"invalid state must not change gain");++cases;
    }
    for(bool upper:{false,true}){Processor p;auto tree=p.parameters().copyState();tree.getChildWithProperty("id","output").setProperty("value",upper?12:-30,nullptr);
     juce::ValueTree ext(h038::desktopXml::extensionTag);ext.setProperty("version","1",nullptr);ext.setProperty("origin","quick-match",nullptr);
     ext.setProperty("normalized_f32",h038::desktopXml::hex(h038::desktopXml::bits<std::uint32_t>(upper?1.f:0.f)),nullptr);
     ext.setProperty("effective_f64",h038::desktopXml::hex(h038::desktopXml::bits<std::uint64_t>(upper?24.:-40.)),nullptr);tree.appendChild(ext,nullptr);
     loadTree(p,tree);require(!p.stateAccepted() && p.outputRecord().effectiveDb==0.,"invalid unmarked exact gain must reject before mutation");++cases;}
    std::printf("{\"desktop_gain_state_cases\":%u,\"range\":[-60,12],\"default_db\":0,\"passed\":true}\n",cases);
    return 0;
}catch(const std::exception& e){std::fprintf(stderr,"%s\n",e.what());return 1;}}
