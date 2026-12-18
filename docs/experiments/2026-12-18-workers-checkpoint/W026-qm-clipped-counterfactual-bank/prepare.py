from pathlib import Path
import sys
sys.dont_write_bytecode=True
import ast,datetime,difflib,hashlib,json,shutil,subprocess
R=Path(__file__).resolve().parent
B=R.parent
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
read=lambda p:json.loads(Path(p).read_text())
def dump(n,v):
 with (R/n).open('x') as f:f.write(json.dumps(v,indent=2,allow_nan=False)+'\n')
def main():
 assert not (R/'PLAN-FREEZE.json').exists()
 assert shutil.disk_usage(R).free>=4*1024**3
 for n in ['prepare.py','run.py']:ast.parse((R/n).read_text())
 oldplan=read(B/'W008-quickmatch-signbit/PLAN-FREEZE.json')
 source=Path(oldplan['models']['A1B1_E056_covariance']['source'])
 shutil.copytree(source/'include',R/'candidate/include')
 old=(source/'include/focus/dynamics.hpp').read_text();new=old
 new=new.replace('inputPower=outputPower=wetPower=dryWetPower=0.;gain=blend=1.;','inputPower=outputPower=wetPower=dryWetPower=0.;gain=blend=1.;\n        virtualGain.fill(1.);virtualPower.fill(0.);virtualClipLoss.fill(0.);\n        virtualGainTarget.fill(1.);virtualMakeup=std::numeric_limits<float>::quiet_NaN();')
 before='if(std::isfinite(output))p.output=float(std::clamp(output,-30.,24.));'
 after='if(std::isfinite(output))p.output=float(counterfactualOutput(std::clamp(output,-30.,24.)));'
 assert new.count(before)==1;new=new.replace(before,after)
 before='const double gainTarget=amplitudeFromDb(p.output+makeup);'
 after='''const double gainTarget=amplitudeFromDb(p.output+makeup);
        if(makeup!=virtualMakeup) {
            for(std::size_t j=0;j<virtualNodes;++j)
                virtualGainTarget[j]=amplitudeFromDb(float(-30.+54.*double(j)/32.)+makeup);
            virtualMakeup=makeup;
        }'''
 assert new.count(before)==1;new=new.replace(before,after)
 before='left[i]=float(output[0]);right[i]=float(output[1]);'
 after='''left[i]=float(output[0]);right[i]=float(output[1]);
            for(std::size_t j=0;j<virtualNodes;++j) {
                virtualGain[j]+=(virtualGainTarget[j]-virtualGain[j])*controlSmoothing;
                const double pre0=input[0]+blend*(virtualGain[j]*wet[0]-input[0]);
                const double pre1=input[1]+blend*(virtualGain[j]*wet[1]-input[1]);
                const double post0=std::clamp(pre0,-.99,.99),post1=std::clamp(pre1,-.99,.99);
                const double power=.5*(post0*post0+post1*post1);
                const double loss=.5*(std::max(0.,pre0*pre0-post0*post0)+std::max(0.,pre1*pre1-post1*post1));
                virtualPower[j]+=meterSmoothing*(power-virtualPower[j]);
                virtualClipLoss[j]+=meterSmoothing*(loss-virtualClipLoss[j]);
            }'''
 assert new.count(before)==1;new=new.replace(before,after)
 before='    static constexpr float detectorScale=1.00953175f;'
 after='''    static constexpr std::size_t virtualNodes=33;
    // W026 fixed global clipped-power counterfactual bank; no retained audio.
    // Authority:1 exact analytic,2 first upward bracket,3 low endpoint,4 high endpoint.
    double counterfactualOutput(double analytic,int* authority=nullptr) const noexcept {
        const double at=(analytic+30.)*32./54.;
        const auto lo=std::min(std::size_t(31),std::size_t(std::max(0.,std::floor(at))));
        const double epsilon=1e-6*std::max(inputPower,1e-30);
        if(virtualClipLoss[lo]<=epsilon && virtualClipLoss[lo+1]<=epsilon) {
            if(authority)*authority=1;return analytic;
        }
        for(std::size_t j=0;j+1<virtualNodes;++j) {
            const double lower=virtualPower[j],upper=virtualPower[j+1];
            if(lower<=inputPower && inputPower<=upper && upper>lower) {
                const double fraction=(inputPower-lower)/(upper-lower);
                const double lowGain=std::pow(10.,(-30.+54.*double(j)/32.)/20.);
                const double highGain=std::pow(10.,(-30.+54.*double(j+1)/32.)/20.);
                const double manual=lowGain+fraction*(highGain-lowGain);
                if(authority)*authority=2;
                return std::clamp(20.*std::log10(manual),-30.,24.);
            }
        }
        const bool lower=std::abs(virtualPower.front()-inputPower)<=std::abs(virtualPower.back()-inputPower);
        if(authority)*authority=lower?3:4;
        return lower?-30.:24.;
    }
    std::array<double,virtualNodes> virtualGain{},virtualGainTarget{},virtualPower{},virtualClipLoss{};
    float virtualMakeup=std::numeric_limits<float>::quiet_NaN();
    static constexpr float detectorScale=1.00953175f;'''
 assert new.count(before)==1;new=new.replace(before,after)
 (R/'candidate/include/focus/dynamics.hpp').write_text(new)
 base=Path(oldplan['models']['A1B0_E056_ratio']['source'])
 (R/'candidate.patch').write_text(''.join(difflib.unified_diff((base/'include/focus/dynamics.hpp').read_text().splitlines(True),new.splitlines(True),fromfile='a/include/focus/dynamics.hpp',tofile='b/include/focus/dynamics.hpp')))
 (R/'bank-only.patch').write_text(''.join(difflib.unified_diff(old.splitlines(True),new.splitlines(True),fromfile='a/include/focus/dynamics.hpp',tofile='b/include/focus/dynamics.hpp')))
 host=(B/'W008-quickmatch-signbit/host.cpp').read_text()
 host+='''\nextern "C" void review_bank(void* p,double* out) {
 const auto& d=static_cast<ReviewHost*>(p)->core;
 for(std::size_t j=0;j<33;++j){out[j]=d.virtualGain[j];out[33+j]=d.virtualPower[j];out[66+j]=d.virtualClipLoss[j];out[99+j]=d.virtualGainTarget[j];}
}
extern "C" int review_authority(void* p) {
 auto& h=*static_cast<ReviewHost*>(p);auto& d=h.core;const auto& p0=h.parameters;
 if(p0.bypass || p0.mix<=0 || !(d.blend>0.) || !std::isfinite(d.blend) || !(d.inputPower>1e-12) || !(d.wetPower>1e-12) || !std::isfinite(d.dryWetPower))return 0;
 const double m=d.blend,dry=1.-m,A=m*m*d.wetPower,B=2.*m*dry*d.dryWetPower,C=(dry*dry-1.)*d.inputPower,disc=B*B-4.*A*C;
 if(!(A>0.) || !(disc>=0.) || !std::isfinite(disc))return 0;
 const double q=-.5*(B+std::copysign(std::sqrt(disc),B));const double a=!std::signbit(B)?(q!=0.?C/q:0.):q/A;
 if(!(a>0.) || !std::isfinite(a))return 0;
 const float threshold=focus::quantizeThresholdDb(p0.threshold);const float makeup=p0.auto_gain?std::max(0.f,p0.knee==focus::Knee::Hard?(-threshold-14.4f)/3.05f:(-threshold-2.4f)/4.14f):0.f;
 int authority=0;d.counterfactualOutput(std::clamp(20.*std::log10(a)-double(makeup),-30.,24.),&authority);return authority;
}
'''
 (R/'host.cpp').write_text(host)
 shutil.copytree(source/'include',R/'oracle/include')
 observer=(source/'include/focus/dynamics.hpp').read_text().replace('output[c]=std::clamp(input[c]+blend*(gain*wet[c]-input[c]),-.99,.99);','output[c]=input[c]+blend*(gain*wet[c]-input[c]);')
 assert observer!=(source/'include/focus/dynamics.hpp').read_text()
 (R/'oracle/include/focus/dynamics.hpp').write_text(observer)
 oracle='#define focus oracle_focus\n'+'\n'.join('#define '+n+' oracle_'+n for n in ['review_create','review_free','review_set','review_process','review_click','review_latency','review_controls','review_statistics','focus_core_new','focus_core_free','focus_core_latency','focus_core_reset','focus_core_process'])+'\n'+(B/'W008-quickmatch-signbit/host.cpp').read_text()
 (R/'oracle.cpp').write_text(oracle)
 baseline='#define focus e056_focus\n'+'\n'.join('#define '+n+' e056_'+n for n in ['review_create','review_free','review_set','review_process','review_click','review_latency','review_controls','review_statistics','focus_core_new','focus_core_free','focus_core_latency','focus_core_reset','focus_core_process'])+'\n'+(B/'W005-quickmatch-quadratic/host.cpp').read_text()
 (R/'baseline.cpp').write_text(baseline)
 shutil.copyfile(B/'W023-quickmatch-limiting-witness/scope.cpp',R/'scope.cpp')
 shutil.copyfile(B/'W008-quickmatch-signbit/decimal-fixtures.txt',R/'decimal-fixtures.txt')
 shutil.copyfile(B/'W020-quickmatch-independent-acceptance/cases.hpp',R/'cases.hpp')
 flags=['clang++','-std=c++17','-isysroot','SDKROOT','-isystem','SDKROOT/usr/include/c++/v1']
 commands=[('library',flags+['-O3','-dynamiclib','-DQM_COVARIANCE=1','-I'+str(R/'candidate/include'),str(R/'host.cpp'),'-o',str(R/'candidate/library.dylib')]),('scope',flags+['-O3','-dynamiclib',str(R/'scope.cpp'),'-o',str(R/'scope.dylib')])]
 for san in [False,True]:
  name='engineering-sanitized' if san else 'engineering'
  opts=['-O1','-fsanitize=address,undefined','-fno-omit-frame-pointer'] if san else ['-O3']
  obj=R/(name+'-oracle.o')
  commands.append((name+'-oracle',flags+opts+['-DQM_COVARIANCE=1','-I'+str(R/'oracle/include'),'-c',str(R/'oracle.cpp'),'-o',str(obj)]))
  baseobj=R/(name+'-baseline.o')
  commands.append((name+'-baseline',flags+opts+['-DQM_COVARIANCE=0','-I'+str(base/'include'),'-c',str(R/'baseline.cpp'),'-o',str(baseobj)]))
  commands.append((name,flags+opts+['-I'+str(R/'candidate/include'),str(R/'engineering.cpp'),str(obj),str(baseobj),'-o',str(R/name)]))
 commands.append(('w020-conditional',flags+['-O3','-I'+str(R/'candidate/include'),str(R/'w020-conditional.cpp'),'-o',str(R/'w020-conditional')]))
 builds=[]
 for name,argv in commands:
  p=subprocess.run(argv,capture_output=True,text=True);(R/(name+'-compile.stdout')).write_text(p.stdout);(R/(name+'-compile.stderr')).write_text(p.stderr)
  builds.append(dict(name=name,argv=argv,returncode=p.returncode));assert p.returncode==0,p.stderr
 dump('BUILD.json',dict(complete=True,commands=builds))
 models={'E056_ratio':oldplan['models']['A1B0_E056_ratio'],'W008_analytic':oldplan['models']['A1B1_E056_covariance'],'W026_bank':dict(source=str(R/'candidate'),library=str(R/'candidate/library.dylib'),library_sha256=sha(R/'candidate/library.dylib'))}
 paths=[R/n for n in ['prepare.py','run.py','engineering.cpp','engineering','engineering-sanitized','host.cpp','oracle.cpp','baseline.cpp','scope.cpp','scope.dylib','decimal-fixtures.txt','candidate.patch','bank-only.patch','BUILD.json','cases.hpp','w020-conditional.cpp','w020-conditional']]
 for d in ['W008-quickmatch-signbit','W023-quickmatch-limiting-witness']:
  paths += [B/d/n for n in ['PLAN-FREEZE.json','RESULT.json','FEASIBILITY.json','REPORT.md']]
 paths += [B/'W008-quickmatch-signbit/FUNCTIONAL-RESULT.json',B/'W023-quickmatch-limiting-witness/run.py',B/'W005-quickmatch-quadratic/run.py',B/'CHARTER.md',B/'BASELINE.json',B/'SCORER.py',B/'common.py',B/'W020-quickmatch-independent-acceptance/PLAN-FREEZE.json',B/'W020-quickmatch-independent-acceptance/fresh_acceptance.cpp',B.parent/'parallel20c/18-qm-clipped-objective/REPORT.md']
 paths+=list((R/'oracle/include').rglob('*.hpp'))
 for m in models.values():
  paths.append(Path(m['library']));paths+=list((Path(m['source'])/'include').rglob('*.hpp'))
 for c in oldplan['cases']:
  assert sha(c['input'])==c['input_sha256'];paths.append(Path(c['input']))
 baseline=read(B/'BASELINE.json')
 dump('NONCLICK-PLAN.json',dict(out=str(R/'nonclick248'),library=models['W026_bank']['library'],panel=baseline['default_panel'],target_cases=baseline['default_panel'],target=dict(min_absolute_rms_fraction=0.,min_relative_rms_fraction=0.),diagnostic_full248=True,pins={models['W026_bank']['library']:models['W026_bank']['library_sha256']}))
 paths.append(R/'NONCLICK-PLAN.json')
 dump('PLAN-FREEZE.json',dict(complete=True,worker='W026',created_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),before_any_audio_processing=True,source_commit='24b2344c79671a05df915f083f3846def5ed91bc',models=models,
 equations=dict(analytic='Exact W008 moments, guards, signbit quadratic and float makeup; analytic clamped manualdB retained exactly if adjacent-node clippingloss each <=1e-6*max(inputPower,1e-30).',grid='33 fixed G_j=-30+54*j/32dB; manual interpolation gains pow(10,G_j/20). Virtual gain reset1 and use same20ms smoother toward exact existing amplitudeFromDb(float(G_j)+currentfloatmakeup), targets cached on makeup change.',power='virtual pre=dry+currentblend*(gain_j*wet-dry); post=clamp(pre,+/-.99); stereoPower_j EMA300ms mean(post²);clipLoss_j EMA300ms mean(max(0,pre²-post²)). No float output rounding in moments, matching existing core outputPower.',selection='Find FIRST j ascending with P_j<=inputPower<=P_j+1 AND P_j+1>P_j. fraction=(inputPower-P_j)/(P_j+1-P_j); manual gain linearly interpolated then20log10 and clamp[-30,24]. If none pick endpoint with smaller abs power error, tie lower. Adjacent analytic interval floor((clamped analytic+30)*32/54), clamped0..31.'),
 novelty='Unlike prior clipped-objective18: no dry/wet/audio history, no scans/bisection at click; fixed four33-double arrays and cached float makeup. Unlike W008: clipping-aware counterfactual output statistics. One fixed model only.',
 initial_cases=dict(strong=read(B/'W023-quickmatch-limiting-witness/PLAN-FREEZE.json')['cases'],known40=oldplan['cases']),
 protocol='Reuse pinned independent endpoint authority and E056/W008 scalar baselines. Generate/read ONE case at a time; fresh core/raw128 exact original bounds; clicks5/7/9; future pooledstereo RMS[6,7),[8,9),[10,11), clipping retained. Known8 diagnostics retained separately. FZ scoped process/click; no resets/priming/fitting/extraFIFO.',
 gates=['Complete8strong+40known including8diagnostics even if scientificfailure; all independently bracketed stationary first+third within0.1dB','No E056 or W008 stationary first/third pass loss; no knownquiet stationary first/third abs-error degradation>0.02dB versusW008; full clippingcounts retained','OnlyOutput/legalfinitecontrols/audio; API0; exact pairedpreclick; normal+ASanUBSan independent counterfactual constantOutputoracle(absEMA<=1e-7), PSD/guards/675Decimal/blocks/reset/noalloc','Conditional all248unused button exactE056 plus W02032new ONLY if initialfunctional+engineering gates pass. No retuning grid or interpolation.'],
 engineering='Independent33 W008 constantOutput oracle streams at48k for0.5s with common threshold/AG/mix events; oracle independently emits float preclip output; independently clamp then EMA power/loss agrees bankdouble power within1e-7 and losswithin1e-7*(1+loss). PSD Cauchybound relative1e-10; seven guards+675Decimal fixtures; 3rate/3partition reset hashes; noalloc; one-run repeated5trial microbenchmarkvsE056 report median/range andsizeof. CPUunmeasured onMPC.',
 conditional_W020='Use original fresh_acceptance.cpp proceduralGenerator equations/cases unchanged; coreonly, not wrapper acceptance.',pins={str(p.resolve()):sha(p) for p in paths},new_reference_calls=0,no_Git_device_production_UI_edits=True,audio_corpus_saved=False))
 print('W026_FROZEN',sha(R/'PLAN-FREEZE.json'),flush=True)
if __name__=='__main__':main()
