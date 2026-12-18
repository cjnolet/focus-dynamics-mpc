from pathlib import Path
import sys
sys.dont_write_bytecode = True
import ast, datetime, difflib, hashlib, json, shutil, subprocess
R=Path(__file__).resolve().parent
C=R.parent
SOURCE=Path('PRIVATE-WORKTREES/idx-workers100e/focus-dynamics-mpc')
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
read=lambda p:json.loads(Path(p).read_text())
def dump(p,v):
    with Path(p).open('x') as f:f.write(json.dumps(v,indent=2,allow_nan=False)+'\n')
def command(name,argv):
    p=subprocess.run(argv,text=True,capture_output=True,timeout=1800)
    (R/(name+'.stdout')).write_text(p.stdout)
    (R/(name+'.stderr')).write_text(p.stderr)
    assert p.returncode==0,(name,p.stderr)
    return p.stdout

def main():
    assert not (R/'PLAN-FREEZE.json').exists()
    assert shutil.disk_usage(R).free>=4*1024**3
    baseline=read(C/'BASELINE.json')
    for p,h in baseline['source_pins'].items():assert sha(p)==h,p
    dest=R/'candidate'
    (dest/'include/focus').mkdir(parents=True)
    for p in sorted((SOURCE/'include/focus').glob('*.hpp')):shutil.copyfile(p,dest/'include/focus'/p.name)
    original=(SOURCE/'include/focus/dynamics.hpp').read_text()
    source=original
    changes=[
      ('        controlSmoothing=1.-std::exp(-1./(double(sr)*.020));','        controlSmoothing=1.-std::exp(-1./(double(sr)*.020));\n        rawPriorityStep=1800./double(sr);'),
      ('        energy={};reduction={};bandGain.fill(1.f);curveAmplitude.fill(1.f);','        energy={};reduction={};bandGain.fill(1.f);curveAmplitude.fill(1.f);\n        rawPriorityCurrent.fill(0.);rawPriorityTarget.fill(0.f);rawTilt.fill(0.f);\n        curveEndpoint.fill(1.f);rawTiltEnergy=0.f;rawPriorityRamping=false;'),
      ('            updateCurve(p);curvePriority=p.priority;curveTilt=p.tilt;curveFrequency=p.priority_freq;', '''            const bool snap=!curveValid || p.priority_type!=curveType || p.priority_on_off!=curveEnabled;
            updateCurve(p);
            rawPriorityRamping=false;
            for(std::size_t b=0;b<bands;++b) {
                if(snap)rawPriorityCurrent[b]=double(rawPriorityTarget[b]);
                rawPriorityRamping=rawPriorityRamping || rawPriorityCurrent[b]!=double(rawPriorityTarget[b]);
            }
            curvePriority=p.priority;curveTilt=p.tilt;curveFrequency=p.priority_freq;'''),
      ('            for(std::size_t b=0;b<bands;++b) {\n                const double instantaneous=', '            if(rawPriorityRamping)advancePriorityCurve();\n            for(std::size_t b=0;b<bands;++b) {\n                const double instantaneous='),
      ('                curve[b]=shape+tiltCurve;', '                rawPriorityTarget[b]=shape;rawTilt[b]=tiltCurve;\n                curve[b]=shape+tiltCurve;'),
      ('            normalize=(22.235610575870407f)*log10Approx(combinedEnergy/std::max(tiltReferenceEnergy,1e-15f))', '            rawTiltEnergy=tiltEnergy;\n            normalize=(22.235610575870407f)*log10Approx(combinedEnergy/std::max(tiltReferenceEnergy,1e-15f))'),
      ('            normalize=20.f*log10Approx(combinedEnergy/std::max(tiltReferenceEnergy,1e-15f))', '            rawTiltEnergy=tiltEnergy;\n            normalize=20.f*log10Approx(combinedEnergy/std::max(tiltReferenceEnergy,1e-15f))'),
      ('        for(std::size_t b=0;b<bands;++b)curveAmplitude[b]=amplitudeFromDb(curve[b]-normalize);', '        for(std::size_t b=0;b<bands;++b)curveEndpoint[b]=curveAmplitude[b]=amplitudeFromDb(curve[b]-normalize);'),
      ('    double controlSmoothing=0.,bypassSmoothing=0.,meterSmoothing=0.;','    double controlSmoothing=0.,bypassSmoothing=0.,meterSmoothing=0.,rawPriorityStep=0.;\n    bool rawPriorityRamping=false;float rawTiltEnergy=0.f;\n    std::array<double,bands> rawPriorityCurrent{};\n    std::array<float,bands> rawPriorityTarget{},rawTilt{},curveEndpoint{};')]
    for old,new in changes:
        expected=2 if old=='                curve[b]=shape+tiltCurve;' else 1
        assert source.count(old)==expected,old
        source=source.replace(old,new)
    marker='    float sr=48000.f,desiredSpeed=-1.f;'
    assert source.count(marker)==1
    advance='''    // Raw Priority transport precedes instantaneous Tilt and original normalization.
    // All additions and normalization use the original float domain/order.
    void advancePriorityCurve() noexcept {
        rawPriorityRamping=false;
        for(std::size_t b=0;b<bands;++b) {
            const double target=double(rawPriorityTarget[b]);
            const double delta=target-rawPriorityCurrent[b];
            if(std::abs(delta)<=rawPriorityStep)rawPriorityCurrent[b]=target;
            else rawPriorityCurrent[b]+=std::copysign(rawPriorityStep,delta);
            rawPriorityRamping=rawPriorityRamping || rawPriorityCurrent[b]!=target;
        }
        if(!rawPriorityRamping) {curveAmplitude=curveEndpoint;return;}
        std::array<float,bands> curve{};
        float normalize=0.f,combinedEnergy=0.f,tiltReferenceEnergy=0.f;
        if(curveType==PriorityType::Bell) {
            for(std::size_t b=0;b<bands;++b) {
                curve[b]=float(rawPriorityCurrent[b])+rawTilt[b];
                combinedEnergy+=power10(curve[b]/(22.235610575870407f));
                tiltReferenceEnergy+=power10(rawTilt[b]/(22.235610575870407f));
            }
            normalize=(22.235610575870407f)*log10Approx(combinedEnergy/std::max(tiltReferenceEnergy,1e-15f)) + (0.45191603584026113f)*10.f*log10Approx(rawTiltEnergy/float(bands));
        } else {
            for(std::size_t b=0;b<bands;++b) {
                curve[b]=float(rawPriorityCurrent[b])+rawTilt[b];
                combinedEnergy+=power10(curve[b]/20.f);
                tiltReferenceEnergy+=power10(rawTilt[b]/20.f);
            }
            normalize=20.f*log10Approx(combinedEnergy/std::max(tiltReferenceEnergy,1e-15f)) + (0.45191603584026113f)*10.f*log10Approx(rawTiltEnergy/float(bands));
        }
        for(std::size_t b=0;b<bands;++b)curveAmplitude[b]=amplitudeFromDb(curve[b]-normalize);
    }

'''
    source=source.replace(marker,advance+marker)
    (dest/'include/focus/dynamics.hpp').write_text(source)
    (R/'candidate.patch').write_text(''.join(difflib.unified_diff(original.splitlines(True),source.splitlines(True),fromfile='a/include/focus/dynamics.hpp',tofile='b/include/focus/dynamics.hpp')))
    wrapper=(SOURCE/'tools/core_stream.cpp').read_text()
    for name in ['new','free','latency','reset','process']:
        fn='focus_core_'+name
        marker=({'new':'void* ','latency':'int '}.get(name,'void '))+fn+'('
        assert wrapper.count(marker)==1
        wrapper=wrapper.replace(marker,'__attribute__((visibility("default"))) '+marker)
    (R/'core_stream.cpp').write_text(wrapper)
    exports=['_focus_core_'+n for n in ['new','free','latency','reset','process']]
    (R/'exports.txt').write_text('\n'.join(exports)+'\n')
    flags=['/usr/bin/clang++','-std=c++17','-O3','-isysroot','SDKROOT','-isystem','SDKROOT/usr/include/c++/v1','-I'+str(dest/'include')]
    library=flags+['-fvisibility=hidden','-fvisibility-inlines-hidden','-dynamiclib',str(R/'core_stream.cpp'),'-Wl,-exported_symbols_list,'+str(R/'exports.txt'),'-o',str(R/'libcandidate.dylib')]
    minimal=flags+[str(R/'minimal.cpp'),'-o',str(R/'minimal')]
    command('compile-library',library);command('compile-minimal',minimal)
    nm=command('nm',['/usr/bin/nm','-gU',str(R/'libcandidate.dylib')])
    assert sorted(l.split()[-1] for l in nm.splitlines() if l.strip())==sorted(exports)
    pattern=r'(raw.?priority|priority.{0,45}(normaliz|transport|slew)|tilt.{0,40}(instant|independen))'
    search=['rg','-n','-i',pattern,str(C),'--glob','*.py','--glob','*.md','--glob','!**/candidate*/**','--glob','!**/source*/**','--glob','!**/build/**']
    p=subprocess.run(search,text=True,capture_output=True);assert p.returncode in [0,1]
    hits=[s for s in p.stdout.splitlines() if str(R) not in s]
    (R/'NOVELTY-SEARCH.txt').write_text('\n'.join(hits)+'\n')
    reviewed=[C/n/'REPORT.md' for n in ['W073-priority-curve-smoothing','W076-discrete-curve-snap','W077-curve-db-slew','W078-curve-amplitude-slew','W080-constrained-amplitude-slew','W081-constrained-db-slew']]
    dump(R/'NOVELTY.json',dict(complete=True,reviewed=[str(p) for p in reviewed],search_argv=search,search_matches=len(hits),distinct='W073/77/78/80/81 transport already normalized combined Priority+Tilt. W076 only snaps discrete events with same normalized two-pole transport. W084 instead bounds raw Priority dB BEFORE adding instantaneous Tilt and recomputing original globally coupled float normalization. Global fixed physical rate, no case/event-ID exception.',free_parameters=0,alternatives=0,prior_results_already_seen=True))
    prior=read(C/'W073-priority-curve-smoothing/PLAN-FREEZE.json');panel=prior['panel'];targets=prior['target_cases']
    by={c['name']:c for c in baseline['cases']}
    assert len(panel)==24 and len(targets)==3 and set(panel)<=set(by)
    paths=[p for p in R.rglob('*') if p.is_file()]+reviewed+[C/'BASELINE.json',C/'common.py',C/'SCORER.py',Path(baseline['library']),C/'CHARTER.md',C/'DISPATCH-NOTES.md',SOURCE/'tools/core_stream.cpp']
    for name in panel:
        for key in ['input','reference','baseline_output']:
            p=Path(by[name][key]);assert sha(p)==by[name][key+'_sha256'];paths.append(p)
    for name in ['prepare.py','run.py','finalize.py']:ast.parse((R/name).read_text())
    json.dumps(dict(ok=True,none=None),allow_nan=False)
    dump(R/'PLAN-FREEZE.json',dict(complete=True,worker='W084',experiment_count=1,created_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),baseline_commit=baseline['main_commit'],
      hypothesis='Priority and Tilt may travel in physically separate controller paths: bounded raw Priority shape transport before instantaneous Tilt plus original global normalization preserves Tilt timing while dezippering Priority.',
      equations=dict(target='Unchanged original float Bell/shelf shape U_b(P,f,type,on), saved BEFORE Tilt addition. Raw Tilt V_b(T) and original tiltEnergy are cached at original curve events. Original endpoint curveAmplitude calculation/order/constants untouched and saved as endpoint.',
      reset='rawCurrent double=0, rawTarget float=0, rawTilt float=0, endpoint/activeAmp float=1, ramp=false, curveValid=false. Empty calls inert. First nonempty event or type/enable change snaps rawCurrent=double(rawTarget); original exact endpoint active.',
      sample='Only while rawPriorityRamping, before per-band audio law, delta=double(rawTarget)-rawCurrent; rawCurrent += sign(delta)*min(abs(delta),1800/double(sr)), exact target on arrival. Any unfinished band: shape=float(rawCurrent), curve=shape+current rawTilt, original combinedEnergy, tiltReferenceEnergy and normalize in original float order/constants; amplitudeFromDb(curve-normalize). All settled: exact original float endpoint. Continuous P/f edits retarget current state; Tilt alone never lags; discrete type/enable snaps globally.',
      domain='Transport is RAW Priority dB per processing band BEFORE Tilt addition/global normalization; normalization remains original float Bell22.235610575870407 or shelf20 with original tiltEnergy term. No slew on normalized curve, Tilt, normalization offset or final amplitude.',
      caching='Raw target, endpoint, Tilt and tiltEnergy recomputed only original curve-cache event. Per-sample raw/normalization work only while ramp active. No new queue, FIFO, control stage, event sampling cadence or audio delay.',free_parameters=0,global_rate_db_per_second=1800.,alternatives=0),
      library=str(R/'libcandidate.dylib'),out=str(R/'science'),panel=panel,target_cases=targets,target=prior['target'],gates=prior['gates'],diagnostic_full248=False,
      engineering=dict(rates=[8000,44100,48000,88200,96000,192000],requirements='Raw target/first/discrete/reset/empty/domain/rate/closed form; exact settled original endpoint; normalization float arithmetic/order; API0 and impulse first signal17; static and continuous Tilt-only exact identity E056; variable blocks and reset identity.',numeric_budget='Independent long-double not used. C++ STEP oracle1800/rate within2e-16; signed move abs error<=5e-13. Closed form start+sign*min(distance,n*1800/rate) scaled error<=2e-10 for8192 binary64 adds. Exactness reserved to float endpoint/raw target/original operation normalization/static/Tilt-only/block/reset. No waveform tolerance alteration.'),
      conditional_extension='Same W07324 panel/3primary >=1% ABS/RR with nonincreasing peak; unchanged strict/material/clip/panel+nested means. Full248 only if all qualify; root handles fresh/native387/ARM/state/UI. No extended builds after reject.',
      processing='Fresh core/stream; original raw128 shortened only original control bounds; no fits/alignment/reset/priming/resampling/clipped omission; casewise buffer discard.',budget=dict(max_jobs=2,min_free_bytes=4*1024**3),permissions=dict(reference_calls=0,git_mutations=0,production_edits=0,device_actions=0,audio_arrays_saved=0),builds=[library,minimal],pins={str(p):sha(p) for p in paths}))
    print('FROZEN',sha(R/'PLAN-FREEZE.json'),flush=True)
if __name__=='__main__':main()
