from pathlib import Path
import ast
R=Path(__file__).resolve().parent
P=R.parent/'W067-mix-bypass-separation'
# Draft tooling only; no candidate/test outputs are produced here.
s=(P/'prepare.py').read_text().replace('W067','W070')
s=s.replace("    prior = read(C / 'W064-filter-gain-mix/PLAN-FREEZE.json')", "    prior = read(C / 'W064-filter-gain-mix/PLAN-FREEZE.json')")
a=s.index('    after = '); b=s.index('    assert new.count(before)',a)
s=s[:a]+'''    after = \'''            // Research: independent internal Mix and outer Bypass states.
            // Mix linearly morphs each physical pole ratio from unity.
            gain+=(gainTarget-gain)*controlSmoothing;
            mixBlend+=(mixTarget-mixBlend)*controlSmoothing;
            blend+=(blendTarget-blend)*(p.bypass?bypassSmoothing:controlSmoothing);
            const bool fullWet=mixBlend==1.;
            const double effectiveMaster=fullWet?gain:(1.-mixBlend)+mixBlend*gain;
            const double weight=fullWet?1.:mixBlend*gain/effectiveMaster;
            const double effectiveTop=fullWet?double(bandGain.back()):(1.-weight)+weight*double(bandGain.back());
            double wet[2]={input[0],input[1]};
            for(std::size_t edge=0;edge+1<bands;++edge) {
                const auto r=edge+1;
                const float rawRatio=sixthRoot(bandGain[r]/bandGain[edge]);
                const double effectiveRatio=fullWet?double(rawRatio):1.+weight*(double(rawRatio)-1.);
                shelves[edge].setPoleRatio(effectiveRatio);
                wet[0]=shelves[edge].process(wet[0],0);wet[1]=shelves[edge].process(wet[1],1);
            }
            wet[0]*=effectiveTop;wet[1]*=effectiveTop;
            double output[2];
            for(std::size_t c=0;c<2;++c)output[c]=fullWet?
                std::clamp(input[c]+blend*(gain*wet[c]-input[c]),-.99,.99):
                std::clamp(input[c]+blend*(effectiveMaster*wet[c]-input[c]),-.99,.99);\'''
''' +s[b:]
s=s.replace("    meta = read(C / 'W060-mix-linearity/METADATA-PREFLIGHT.json')", "    meta = read(C / 'W060-mix-linearity/METADATA-PREFLIGHT.json')\n    manual=read(C / 'W066-manual-mix-linearity/METADATA-PREFLIGHT.json')\n    acquisition=read(C / 'oracle10-manual-mix-linearity/ACQUISITION-RESULT.json')\n    for pair, record in zip(manual['pairs'], acquisition['cases']):\n        assert record['actual_process_controls'] == pair['mix100_case']['actual_exposed_core_controls']\n        assert record['input_raw_sha256'] == pair['input_raw_sha256']\n        pair['reference100']=record['reference_raw'];pair['reference100_sha256']=record['reference_raw_sha256']\n    meta['pairs'] += manual['pairs']\n    dump(R/'DIAGNOSTIC-CASES.json',meta)")
s=s.replace("'candidate.patch']]", "'candidate.patch', 'DIAGNOSTIC-CASES.json', 'NOVELTY.json']]")
s=s.replace("'W060-mix-linearity/REPORT.md', 'W060-mix-linearity/RESULT.json', 'W060-mix-linearity/METADATA-PREFLIGHT.json']]", "'W060-mix-linearity/REPORT.md', 'W060-mix-linearity/RESULT.json', 'W060-mix-linearity/METADATA-PREFLIGHT.json', 'W066-manual-mix-linearity/REPORT.md','W066-manual-mix-linearity/METADATA-PREFLIGHT.json','oracle10-manual-mix-linearity/ACQUISITION-RESULT.json','W065-weighted-log-mix/REPORT.md','W067-mix-bypass-separation/REPORT.md']]")
s=s.replace("hypothesis='W064 conflated internal Mix with outer Bypass; separate causal states so Bypass never sweeps synthesis poles.'", "hypothesis='Mix interpolates physical shelf pole ratios linearly toward unity, preserving raw compression bands, with independent internal Mix and outer Bypass.'")
s=s.replace("distinction='W064 same amplitude-band Mix class with one shared blend is rejected. This fixed topology correction alone separates internal Mix from outer Bypass. W065 log-Mix and all detector/envelope/model tuning excluded.'", "distinction='W064/W067 interpolate band amplitudes; W065 geometric band amplitudes; W069 separately mixes stage audio. W070 instead interpolates the already-computed original float SixthRoot adjacent-band pole ratio in binary64. No gain/stageaudio interpolation, tuning or alternate candidate.'")
s=s.replace("partial='master=(1-m)+m*g; e[j]=float(((1-m)+m*g*double(rawBandGain[j]))/master); original float adjacent division, approximate sixth-root and E056 shelf cascade; internalOutput=master*filteredWet*e[15]. output=clamp(input+q*(internalOutput-input),-.99,.99).'", "partial='master=(1-m)+m*g; w=m*g/master; rawRatio=existingSixthRoot(float(rawGnext/rawGprev)); effectiveRatio=1+w*(double(rawRatio)-1), binary64; pass to original E056 shelf. effectiveTop=(1-w)+w*double(rawG.back); wet*=effectiveTop; internalOutput=master*wet; output=clamp(input+q*(internalOutput-input),-.99,.99).'" )
s=s.replace("At exact m==1 use original raw float bandGain and EXACT E056 input+q*(g*originalWet-input) arithmetic.", "At exact m==1 use original float rawRatio (converted exactly to double), original raw top and EXACT E056 input+q*(g*originalWet-input) arithmetic.")
s=s.replace("At exact m0 e=1/master1.", "At exact m0 w0, effectiveRatio1, effectiveTop1 and master1; positive master and 0<=w<=1.")
s=s.replace("static amplitude/complex response", "static physical pole-ratio/domain/complex response with a priori epsilon conditioning budget")
s=s.replace("diagnostic='8 W060 raw references: 4 fixed partialMix63 probes plus4 fullMix100 identity controls;", "diagnostic='16 cached raw references: 8 fixed partialMix63 probes (4 Auto W060 +4 Manual W066) plus8 fullMix100 identity controls;")
s=s.replace("Original float roots/cascade", "Original float roots/cascade")
(R/'prepare.py').write_text(s)

s=(P/'minimal-v2.cpp').read_text()
s=s.replace('d.process(&l,&r,1,p);','d.mixBlend=double(mix)*.01;\n            d.process(&l,&r,1,p);',1)
a=s.index('            std::array<float,16> e=');b=s.index('            failures+=!std::isfinite(master)',a)
s=s[:a]+'''            const double weight=full?1.:d.mixBlend*d.gain/master;
            const double top=full?double(d.bandGain.back()):(1.-weight)+weight*double(d.bandGain.back());
            failures+=!std::isfinite(weight)||weight<0.||weight>1.||!std::isfinite(top)||top<=0.||top>1.;
''' +s[b:]
s=s.replace('master*double(e.back())','master*top')
s=s.replace('            auto actual=expected;','            auto actual=expected;\n            std::array<double,3> conditioning={1.,1.,1.};')
s=s.replace('const float ratio=d.sixthRoot(e[edge+1]/e[edge]);','const float raw=d.sixthRoot(d.bandGain[edge+1]/d.bandGain[edge]);\n                const double ratio=full?double(raw):1.+weight*(double(raw)-1.);\n                failures+=!std::isfinite(ratio)||ratio<=0.;\n                failures+=mix==0.f&&ratio!=1.;')
s=s.replace('actual[f]*=1.+(s.c0+s.c1*z+s.c2*z*z)/(1.+s.a1*z+s.a2*z*z);', 'actual[f]*=1.+(s.c0+s.c1*z+s.c2*z*z)/(1.+s.a1*z+s.a2*z*z);\n                        conditioning[f]+=(1.+std::abs(b0)+std::abs(b1)+std::abs(b2)+std::abs(a1)+std::abs(a2))/std::abs(1.+a1*z+a2*z*z);')
s=s.replace('first*=e.back();','first*=top;')
s=s.replace('failures+=firstError>1e-7;', 'failures+=firstError>8.*std::numeric_limits<float>::epsilon()*(1.+std::abs(y));')
s=s.replace('failures+=err>2e-9*(1.+std::abs(expected[f]));', 'failures+=err>128.*std::numeric_limits<double>::epsilon()*conditioning[f]*(1.+std::abs(expected[f]));')
s=s.replace('failures+=!std::isfinite(e[j])||e[j]<=0.f||e[j]>1.f||d.currentBandGains()[j]!=d.bandGain[j];','failures+=!std::isfinite(d.bandGain[j])||d.bandGain[j]<=0.f||d.bandGain[j]>1.f||d.currentBandGains()[j]!=d.bandGain[j];')
(R/'minimal.cpp').write_text(s)

s=(P/'run.py').read_text().replace('W067','W070').replace('_w067_host','_w070_host')
s=s.replace("meta = read(C / 'W060-mix-linearity/METADATA-PREFLIGHT.json')", "meta = read(R / 'DIAGNOSTIC-CASES.json')")
s=s.replace("R / 'W060-DIAGNOSTIC.json'", "R / 'MIX16-DIAGNOSTIC.json'")
(R/'run.py').write_text(s)
s=(P/'finalize.py').read_text().replace('W067','W070')
s=s.replace("R / 'W060-DIAGNOSTIC.json'", "R / 'MIX16-DIAGNOSTIC.json'")
s=s.replace('REJECT_SEPARATE_MIX_BYPASS_AMPLITUDE_TOPOLOGY','REJECT_LINEAR_PHYSICAL_POLE_RATIO_MIX')
s=s.replace('separate internal Mix and outer Bypass', 'linear physical pole-ratio Mix')
s=s.replace('separates W064 amplitude-band Mix from the outer Bypass crossfade','linearly interpolates physical shelf pole ratios with independent Mix and Bypass')
s=s.replace('and each effective float band is `((1-m)+m*g*rawBand)/master`. The original float adjacent ratios, approximate sixth root and E056 shelves synthesize these bands.', 'and `w=m*g/master`. Original float adjacent-band division and SixthRoot produce rawRatio; the effective ratio is binary64 `1+w*(rawRatio-1)`. E056 shelves use that ratio and top attenuation `(1-w)+w*rawBand.back()`. Raw bands are unchanged.')
s=s.replace('amplitude-control rows','pole-ratio-control rows')
s=s.replace('four partial-Mix63 probes and four Mix100 identity controls','eight partial-Mix63 probes (four Auto and four Manual) and eight Mix100 identity controls')
s=s.replace('All four Mix100 controls','All eight Mix100 controls')
s=s.replace('fullmix100_all4_bitexact','fullmix100_all8_bitexact')
s=s.replace('W060_diagnostic=', 'Mix16_diagnostic=').replace("result['W060_diagnostic']", "result['Mix16_diagnostic']")
s=s.replace('| W060 Mix63 |', '| Auto/Manual Mix63 |')
s=s.replace('The separately frozen W060 diagnostic', 'The separately frozen Auto/Manual diagnostic')
# The final pin writer is invoked separately after finalization stdout closes.
start=s.index('    files = sorted(p for p in R.rglob')
end=s.index("\nif __name__ == '__main__':", start)
s=s[:start]+s[end:]
(R/'finalize.py').write_text(s)
for p in R.glob('*.py'):ast.parse(p.read_text())
