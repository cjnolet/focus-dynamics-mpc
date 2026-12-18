from pathlib import Path
R=Path(__file__).resolve().parent
P=R.parent/'W030-low-frequency-time-exponent'
s=(P/'run.py').read_text()
s=s.replace("ORIGINAL='timeFactor[b]=std::max(1.f,std::sqrt(500.f/frequency[b]));'", "ORIGINAL='static constexpr float detectorScale=1.00953175f;'\nBASELINE=1.00953175")
s=s.replace('beta','scale').replace('Beta','Scale').replace('W030','W032').replace('_w030_host','_w032_host')
a=s.index('    if scale!=.5:');z=s.index("    lib=folder/'libtrial.dylib'",a)
s=s[:a]+'''    actual=float(np.float32(scale))
    literal=format(actual,'.9g')
    if '.' not in literal and 'e' not in literal:literal+='.'
    if index!=0:
        text=text.replace(ORIGINAL,'static constexpr float detectorScale='+literal+'f;')
        header.write_text(text)
'''+s[z:]
s=s.replace('if scale==.5:', 'if index==0:')
s=s.replace('scale=float(scale),objective=objective', 'scale=float(scale),actual_float_scale=float(np.float32(scale)),actual_float_bits=int(np.float32(scale).view(np.uint32)),objective=objective')
s=s.replace('dict(scale=scale,header_sha256=', 'dict(scale=scale,actual_float_scale=actual,actual_float_bits=int(np.float32(scale).view(np.uint32)),cpp_float_literal=("1.00953175f" if index==0 else literal+"f"),header_sha256=')
s=s.replace('baseline_half_exact_original_source_and_library=scale==.5','baseline_exact_original_source_and_library=index==0')
s=s.replace('evaluate(.5);evaluate(0.);evaluate(1.5)', 'evaluate(BASELINE);evaluate(.9);evaluate(1.1)')
s=s.replace('a,b=0.,1.5;', 'a,b=.9,1.1;')
s=s.replace("key=lambda r:(r['objective'],abs(r['scale']-.5),r['trial'])", "key=lambda r:(r['objective'],r['trial'])")
s=s.replace("'constexpr double selectedScale='+format(best['scale'],'.17g')+';\\n'", "'constexpr float selectedScale='+format(best['actual_float_scale'],'.9g')+'f;\\n'")
s=s.replace("selected_scale=best['scale'],pins=pins", "selected_scale=best['scale'],actual_float_scale=best['actual_float_scale'],actual_float_bits=best['actual_float_bits'],pins=pins")
# Store complete independent metadata with measured outcome.
s=s.replace("selected_scale=best['scale'],selected_trial=best['trial'],training=trained", "selected_scale=best['scale'],actual_float_scale=best['actual_float_scale'],actual_float_bits=best['actual_float_bits'],selected_trial=best['trial'],training=trained")
(R/'run.py').write_text(s)
eng=(P/'engineering.cpp').read_text().replace('selected_beta.hpp','selected_scale.hpp')
eng=eng.replace('selectedBeta==.5?std::max(1.f,std::sqrt(500.f/core.frequency[b])):std::max(1.f,float(std::pow(500.f/core.frequency[b],selectedBeta)))','std::max(1.f,std::sqrt(500.f/core.frequency[b]))')
eng=eng.replace('long long failures=0,tables=0', 'long long failures=focus::Dynamics::detectorScale!=selectedScale,tables=0')
(R/'engineering.cpp').write_text(eng)
