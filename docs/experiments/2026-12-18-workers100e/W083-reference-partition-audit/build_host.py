"""Build own partition-only capture-host extension; never executes a plugin."""
from pathlib import Path
import difflib, hashlib, json, shutil, subprocess
R=Path(__file__).resolve().parent; W=R.parent; M=W.parent
O=M/'parallel20b/01-oracle-release'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def dump(p,v):
 with Path(p).open('x') as f:f.write(json.dumps(v,indent=2,allow_nan=False)+'\n')
assert shutil.disk_usage(R).free>=4*1024**3
s=(O/'capture.cpp').read_text(); t=s
old='juce::AudioBuffer<float> audio(2,128);juce::MidiBuffer midi;'
new='''std::vector<int> partition{128};
  if(c.hasProperty("process_partition")){partition.clear();const auto* pattern=c["process_partition"].getArray();if(!pattern||pattern->isEmpty())throw std::runtime_error("Invalid process partition");for(const auto& v:*pattern){if(!v.isInt()||int(v)<1||int(v)>128)throw std::runtime_error("Partition must be integer1..128");partition.push_back(int(v));}}
  size_t partitionAt=0;int processCalls=0,minCall=128,maxCall=0;uint64_t scheduleHash=1469598103934665603ULL;
  juce::AudioBuffer<float> audio(2,128);juce::MidiBuffer midi;'''
assert t.count(old)==1;t=t.replace(old,new)
old='const int count=std::min(128,end-frame);'
new='const int count=std::min(partition[partitionAt++%partition.size()],end-frame);++processCalls;minCall=std::min(minCall,count);maxCall=std::max(maxCall,count);scheduleHash=(scheduleHash^uint64_t(count))*1099511628211ULL;'
assert t.count(old)==1;t=t.replace(old,new)
old='put(row,"events",events);rows.add(row);'
new='put(row,"events",events);juce::Array<juce::var> patternReport;for(const int v:partition)patternReport.add(v);put(row,"process_partition",patternReport);put(row,"prepare_maximum",128);put(row,"process_calls",processCalls);put(row,"minimum_process_count",minCall);put(row,"maximum_process_count",maxCall);put(row,"schedule_fnv1a64_decimal",juce::String(scheduleHash));rows.add(row);'
assert t.count(old)==1;t=t.replace(old,new)
t=t.replace('raw processBlock128;','raw selectable processBlock partition <=128, prepare maximum128;')
(R/'capture.cpp').write_text(t)
(R/'capture-partition.patch').write_text(''.join(difflib.unified_diff(s.splitlines(True),t.splitlines(True),fromfile='original/capture.cpp',tofile='partition/capture.cpp')))
b=json.loads((O/'HOST-BUILD.json').read_text()); cmd=b['compile'][:]
cmd[cmd.index('-c')+1]=str(R/'capture.cpp');cmd[cmd.index('-o')+1]=str(R/'capture.o')
cmd.insert(cmd.index('-c'),'-I'+str(O))
for path,h in b['reused_open_source_JUCE_module_objects'].items():assert sha(path)==h,path
with (R/'host-build.stdout').open('x') as out,(R/'host-build.stderr').open('x') as err:
 subprocess.run(cmd,stdout=out,stderr=err,check=True,timeout=120)
 link=b['link'][:];link[2]=str(R/'capture.o');link[link.index('-o')+1]=str(R/'capture-host')
 subprocess.run(link,stdout=out,stderr=err,check=True,timeout=120)
# Do not retain or publish preprocessed vendor SDK declarations. Only hash all,
# then retain text from our own main onwards, which has no vendor implementation.
pre=cmd[:];pre.remove('-c');ix=pre.index('-o');del pre[ix:ix+2];pre.extend(['-E','-P'])
p=subprocess.run(pre,stdout=subprocess.PIPE,stderr=subprocess.PIPE,check=True,timeout=120)
full=p.stdout.decode(); own=full[full.rindex('int main(int argc,char** argv)'):]
assert 'prepareToPlay(rate,128)' in own and 'prepareToPlay(double(c["rate"]),128)' in own
assert 'std::min(partition[partitionAt++%partition.size()],end-frame)' in own
assert 'prepareToPlay(rate,1)' not in own
(R/'PREPROCESSED-OWN-MAIN.txt').write_text(own)
dump(R/'HOST-BUILD.json',dict(complete=True,never_executed_host=True,compile=cmd,link=link,
 original_source=str(O/'capture.cpp'),original_source_sha256=sha(O/'capture.cpp'),original_binary_sha256=sha(O/'capture-host'),
 source_sha256=sha(R/'capture.cpp'),binary_sha256=sha(R/'capture-host'),
 reused_JUCE_objects=b['reused_open_source_JUCE_module_objects'],
 preprocessor=dict(command=pre,all_preprocessed_bytes=len(p.stdout),all_preprocessed_sha256=hashlib.sha256(p.stdout).hexdigest(),
  retained_own_main_sha256=sha(R/'PREPROCESSED-OWN-MAIN.txt'),vendor_source_retained=False),
 invariant_api='Both createPluginInstance,setPlayConfigDetails,prepareToPlay stay maximum128; audio allocation128. Only process-call count uses fixed selected pattern shortened at originalbounds.',
 patch_sha256=sha(R/'capture-partition.patch')))
print('HOST_BUILT_NO_LOAD',sha(R/'capture-host'))
