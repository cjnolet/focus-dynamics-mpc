#!/usr/bin/env python3
"""Owned fail-closed private overlay; no SDK/build/plugin is modified or run."""
import argparse
import os
import difflib
import hashlib
import importlib.util
import sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
H100 = Path(os.environ['FOCUS_I100_BASE_SOURCE']).resolve()
MACRO = 'FOCUS_I090_PRIVATE_HYPOTHESIS_DIRECT_PERFORM_EDIT'
GUARD = '#if defined(' + MACRO + ') && ' + MACRO
BASE_SHA = '5aa6111cd6b3e5cb2e88951815523688115bb0924bc8a4f959c76c5533f0736e'
PROCESSOR_SHA = '6442bc5c8cd598307eb521a95686bfba0cac75d71234e287f0f713d7d012cd9e'

def sha(data): return hashlib.sha256(data).hexdigest()
def base_module():
    path = HERE / 'base_exact_wrapper.py'
    if sha(path.read_bytes()) != BASE_SHA: raise ValueError('immutable H100 generator drift')
    spec = importlib.util.spec_from_file_location('i090_immutable_h100', path)
    module = importlib.util.module_from_spec(spec); spec.loader.exec_module(module)
    return module

def block(active, default='', nl='\n'):
    return nl.join([GUARD, active, '#else', default, '#endif'])

def replace_once(text, before, after):
    if text.count(before) != 1: raise ValueError('unreviewed source anchor: ' + before[:90])
    return text.replace(before, after)

def reconstruct_default(text):
    # Only strip our exact guard. Preserve ALL original nested preprocessor text.
    lines=text.splitlines(keepends=True); output=[]; stack=[]
    for line in lines:
        token=line.rstrip('\r\n')
        if token==GUARD: stack.append(False);continue
        if stack and token=='#else': stack[-1]=True;continue
        if stack and token=='#endif': stack.pop();continue
        if all(stack): output.append(line)
    if stack: raise ValueError('unterminated owned guard')
    # block() adds a separator newline around an empty default. Remove only
    # explicit default-empty marker, not arbitrary blank source lines.
    return ''.join(output).replace('// I090_EMPTY_DEFAULT\n','').replace('// I090_EMPTY_DEFAULT\r\n','')

def addition(text, anchor, active, nl='\n'):
    return replace_once(text,anchor,block(active,'// I090_EMPTY_DEFAULT',nl)+nl+anchor)

def wrapper_overlay(text):
    nl='\r\n' if '\r\n' in text else '\n'
    text=addition(text,'namespace juce'+nl+'{','#include "i090_private_feedback.hpp"',nl)
    anchor='    void processParameterChanges (Vst::IParameterChanges& paramChanges)'
    active='''    // Owned PRIVATE_HYPOTHESIS: whole original batch first, normal queue order second.
    bool i090ProcessOriginalInput (Vst::IParameterChanges* changes, int frames)
    {
        auto* provider = dynamic_cast<i090::Provider*> (pluginInstance);
        if (provider == nullptr) return false;
        const auto original = i090::captureOriginalBatch (changes, frames, [this] (Vst::ParamID id) {
            return dynamic_cast<RangedAudioParameter*> (comPluginInstance->getParamForVSTParamID (id));
        });
        provider->i090CaptureOriginalInput (original);
        if (! original.valid) return false; // original baseline path; no private emission
        // Nothing above invokes a parameter setter. All source facts are immutable.
        for (unsigned n = 0; n < original.count; ++n)
            if (original.points[n].selected)
                if (auto* parameter = comPluginInstance->getParamForVSTParamID (original.points[n].id))
                    setValueAndNotifyIfChanged (*parameter, (float) original.points[n].originalNormalized);
        // Uses ordinary H100 publication/output consumption BEFORE requested().
        provider->i090FreezeCurrentDelivery();
        // A strong actual controller lives across every reentrant cache/host call.
        // No controller/provider pointer is retained by the Processor.
        const VSTComSmartPtr<JuceVST3EditController> controller { juceVST3EditController.get(), IncrementRef::yes };
        i090::ActualControllerAccess access;
        if (controller != nullptr)
        {
            access.context = controller.get();
            access.frequencyId = comPluginInstance->getVSTParamIDForIndex (9);
            access.set = [] (void* p, Vst::ParamID id, double value) {
                return static_cast<Vst::EditController*> (static_cast<JuceVST3EditController*> (p))->setParamNormalized (id, value);
            };
            access.get = [] (void* p, Vst::ParamID id) {
                return static_cast<Vst::EditController*> (static_cast<JuceVST3EditController*> (p))->getParamNormalized (id);
            };
        }
        provider->i090DispatchPrivate (access);
        return true;
    }
'''.replace('\n',nl)
    text=addition(text,anchor,active,nl)
    anchor='        if (data.inputParameterChanges != nullptr)'+nl+'            processParameterChanges (*data.inputParameterChanges);'
    active=('        if (! i090ProcessOriginalInput (data.inputParameterChanges, data.numSamples))'+nl+
            '        {'+nl+anchor+nl+'        }')
    return replace_once(text,anchor,block(active,anchor,nl))

def generate(source,destination,experimental_private_feedback=False):
    source,destination=Path(source).resolve(),Path(destination).resolve()
    if source==destination or source.parent==destination.parent: raise ValueError('output must be outside JUCE source directory')
    base_module().generate(source,destination)
    if experimental_private_feedback:
        try: destination.write_bytes(wrapper_overlay(destination.read_bytes().decode()).encode())
        except BaseException: destination.unlink(missing_ok=True);raise

def processor_source():
    raw=(H100/'plugin/processor.cpp').read_bytes()
    if sha(raw)!=PROCESSOR_SHA: raise ValueError('immutable H100 Processor drift')
    text=raw.decode();text=addition(text,'namespace h040 {','#include "i090_private_feedback.hpp"')
    before='class Processor final : public juce::AudioProcessor {'
    text=replace_once(text,before,block('class Processor final : public juce::AudioProcessor, public juce::VST3ClientExtensions, public i090::Provider {',before))
    anchor=' const juce::String getName()const override{return "FOCUS Dynamics";}'
    methods=''' juce::VST3ClientExtensions* getVST3ClientExtensions()override{return this;}
 void setIComponentHandler(Steinberg::FUnknown* handler)override{i090Handlers.replaceUnknown(handler);}
 void i090CaptureOriginalInput(const i090::InputBatch& batch)noexcept override{i090Image.capture(batch);}
 void i090FreezeCurrentDelivery()noexcept override{
  i090Current=i090ConsumeOrdinaryDelivery();i090CurrentReady=true;
  i090Image.makeSourceNotices();
 }
 void i090DispatchPrivate(const i090::ActualControllerAccess& controller)noexcept override{
  if(!i090Image.supported())return;
  auto* frequency=state.getParameter("priority_freq");
  for(unsigned n=0;n<i090Image.noticeCount();++n){
   const auto notice=i090Image.notice(n); // copy; host reentrancy never aliases source model
   i090LastDelivery=i090::dispatchPrivateHypothesisDirectPerformEdit(i090Handlers,controller,*frequency,notice.intent,notice.history,true);
  }
 }
'''
    text=addition(text,anchor,methods)
    anchor='  for(unsigned i=0;i<12;++i)values[i]=state.getRawParameterValue(ids[i]);output=static_cast<h038::DesktopOutputParameter*>(state.getParameter("output"));audioOutput=output->controlRecord();history[0]=static_cast<h057::HistoryParameter*>(state.getParameter("priority"));history[1]=static_cast<h057::HistoryParameter*>(state.getParameter("tilt"));history[2]=static_cast<h057::HistoryParameter*>(state.getParameter("mix"));'
    text=replace_once(text,anchor,anchor+'\n'+block('  std::array<juce::RangedAudioParameter*,12> parameters{};for(unsigned i=0;i<12;++i)parameters[i]=state.getParameter(ids[i]);i090Image.initialise(parameters);','// I090_EMPTY_DEFAULT'))
    start=text.index('  h038::DesktopOutputParameter::Record observed;if(output->tryAudio(observed))audioOutput=observed;')
    end=text.index('p.bypass=p.bypass||forceBypass;auto image=p;',start)
    ordinary=text[start:end]
    suffix='p.bypass=p.bypass||forceBypass;auto image=p;'
    active='  auto p=i090CurrentReady?i090Current:i090ConsumeOrdinaryDelivery();i090CurrentReady=false;\n  '+suffix
    text=text[:start]+block(active,ordinary+suffix)+text[end+len(suffix):]
    # Consume unchanged special records/history before requested; freeze all p.
    helper=''' focus::Parameters i090ConsumeOrdinaryDelivery(){
'''+ordinary+'''  if(i090Image.supported())i090Image.overlayFrequency(p);
  return p;
 }
 i090::HandlerSlot i090Handlers;i090::IncomingImage i090Image;
 focus::Parameters i090Current{};bool i090CurrentReady=false;
 i090::Delivery i090LastDelivery{};
'''
    text=addition(text,' void initializeLifecycle(){audioHistory=historyGroup.controlSnapshot();',helper)
    return text

def materialise_owned_sources():
    dest=HERE/'candidate';(dest/'plugin').mkdir(parents=True,exist_ok=True);(dest/'tools').mkdir(exist_ok=True)
    (dest/'plugin/processor.cpp').write_text(processor_source())
    # This PRIVATE local patch deliberately imports an absolute pinned source.
    (dest/'tools/prepare_exact_vst3_wrapper.py').write_text('''#!/usr/bin/env python3
import argparse,sys
from pathlib import Path
sys.dont_write_bytecode=True
sys.path.insert(0,I090_PINNED_DIRECTORY)
from prepare_private_integration import generate
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--source',required=True);p.add_argument('--destination',required=True);p.add_argument('--experimental-private-feedback',action='store_true');a=p.parse_args();generate(a.source,a.destination,a.experimental_private_feedback)
'''.replace('I090_PINNED_DIRECTORY',repr(str(HERE))))
    patch=[]
    for path in ['plugin/processor.cpp','tools/prepare_exact_vst3_wrapper.py']:
        patch.extend(difflib.unified_diff((H100/path).read_text().splitlines(True),(dest/path).read_text().splitlines(True),fromfile='a/'+path,tofile='b/'+path))
    (HERE/'default-off-private-feedback-integration.patch').write_text(''.join(patch))
    return dest

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--materialise-owned-sources',action='store_true')
    parser.add_argument('--source');parser.add_argument('--destination');parser.add_argument('--experimental-private-feedback',action='store_true');args=parser.parse_args()
    if args.materialise_owned_sources: materialise_owned_sources()
    else: generate(args.source,args.destination,args.experimental_private_feedback)
