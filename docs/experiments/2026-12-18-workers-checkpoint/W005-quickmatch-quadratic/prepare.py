from pathlib import Path
import sys
sys.dont_write_bytecode=True
import ast,datetime,decimal,difflib,hashlib,json,shutil,subprocess
import numpy as np

R=Path(__file__).resolve().parent;B=R.parent;M=B.parent
S=Path('PRIVATE-WORKTREES/idx-workers100e/focus-dynamics-mpc')
OLD=M/'parallel20/17-quickmatch-covariance'
DATA=M/'parallel20b/quickmatch-independent-review/CASES.json'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
read=lambda p:json.loads(Path(p).read_text())
def dump(n,v):
    with (R/n).open('x') as f:f.write(json.dumps(v,indent=2,allow_nan=False)+'\n')

BODY='''        // Fixed300ms quadratic functional prototype, evaluated at current blend.
        const double m=blend;
        if(!(m>0.) || !std::isfinite(m) || !(inputPower>1e-12) ||
           !(wetPower>1e-12) || !std::isfinite(dryWetPower))return;
        const double dry=1.-m;
        const double A=m*m*wetPower;
        const double B=2.*m*dry*dryWetPower;
        const double C=(dry*dry-1.)*inputPower;
        const double discriminant=B*B-4.*A*C;
        if(!(A>0.) || !(discriminant>=0.) || !std::isfinite(discriminant))return;
        const double q=-.5*(B+std::copysign(std::sqrt(discriminant),B));
        const double a=B>=0.?(q!=0.?C/q:0.):q/A;
        if(!(a>0.) || !std::isfinite(a))return;
        const float threshold=quantizeThresholdDb(finite(p.threshold,0.f));
        const float makeup=p.auto_gain?std::max(0.f,p.knee==Knee::Hard?
            (-threshold-14.4f)/3.05f:(-threshold-2.4f)/4.14f):0.f;
        const double output=20.*std::log10(a)-double(makeup);
        if(std::isfinite(output))p.output=float(std::clamp(output,-30.,24.));'''

def candidate(original):
    changes={
      'inputPower=outputPower=0.;gain=blend=1.;':'inputPower=outputPower=wetPower=dryWetPower=0.;gain=blend=1.;',
      '''        if(inputPower>1e-12 && outputPower>1e-12)
            p.output=std::clamp(p.output+10.f*log10Approx(float(inputPower/outputPower)),-30.f,24.f);''':BODY,
      '            if((clock++&63u)==63u)':'''            wetPower+=meterSmoothing*(.5*(wet[0]*wet[0]+wet[1]*wet[1])-wetPower);
            dryWetPower+=meterSmoothing*(.5*(input[0]*wet[0]+input[1]*wet[1])-dryWetPower);
            if((clock++&63u)==63u)''',
      '    double thresholdDrive=1.,thresholdAmplitude=1.,kneeValue=1.;':'    double wetPower=0.,dryWetPower=0.;\n    double thresholdDrive=1.,thresholdAmplitude=1.,kneeValue=1.;'
    }
    text=original
    for old,new in changes.items():
        assert text.count(old)==1,old;text=text.replace(old,new)
    assert 'if(p.bypass || std::clamp(finite(p.mix,100.f),0.f,100.f)<=0.f)return;' in text
    return text

def fixtures():
    decimal.getcontext().prec=80;D=decimal.Decimal
    lines=[];maximum_identity=0.
    for pd in [1e-5,.01,1.]:
        for ratio in [.01,1.,100.]:
            pw=pd*ratio
            for rho in [-1.,-.7,0.,.7,1.]:
                cross=float(rho*np.sqrt(pd*pw))
                for m in [1e-6,.01,.35,.63,1.]:
                    P,W,X,b=map(D.from_float,[pd,pw,cross,m]);a=b*b*W;bb=2*b*(1-b)*X;c=((1-b)**2-1)*P
                    root=(-bb+(bb*bb-4*a*c).sqrt())/(2*a)
                    identity=(a*root*root+bb*root+c)/P
                    maximum_identity=max(maximum_identity,float(abs(identity)))
                    for hard,automatic,threshold in [(0,0,-24.),(1,1,-24.),(0,1,-48.)]:
                        t=np.float32(threshold)
                        makeup=np.float32(0.) if not automatic else max(np.float32(0.),np.float32(np.float32(-t-np.float32(14.4 if hard else 2.4))/np.float32(3.05 if hard else 4.14)))
                        value=20*root.log10()-D.from_float(float(makeup));value=max(D(-30),min(D(24),value))
                        expected=float(np.float32(float(value)))
                        lines.append(' '.join(map(repr,[pd,pw,cross,m,threshold,hard,automatic,expected])))
    p=R/'decimal-fixtures.txt';p.write_text('\n'.join(lines)+'\n')
    return dict(rows=len(lines),maximum_quadratic_relative_identity=maximum_identity,precision_digits=80,sha256=sha(p))

def main():
    assert not (R/'PLAN-FREEZE.json').exists()
    assert shutil.disk_usage(R).free>=4*1024**3
    for p in [Path(__file__).resolve(),R/'run.py']:ast.parse(p.read_text())
    assert subprocess.check_output(['git','rev-parse','HEAD'],cwd=S,text=True).strip()=='24b2344c79671a05df915f083f3846def5ed91bc'
    old_shelf=subprocess.check_output(['git','show','f0ac24a314236fbfe69d992ad6544436c0d41a47:include/focus/live_shelf.hpp'],cwd=S,text=True)
    base=(S/'include/focus/dynamics.hpp').read_text();quad=candidate(base);models={};build=[]
    (R/'candidate.patch').write_text(''.join(difflib.unified_diff(base.splitlines(True),quad.splitlines(True),fromfile='a/include/focus/dynamics.hpp',tofile='b/include/focus/dynamics.hpp')))
    for key,repaired,covariance in [('A0B0_f0_ratio',False,False),('A0B1_f0_covariance',False,True),('A1B0_E056_ratio',True,False),('A1B1_E056_covariance',True,True)]:
        root=R/key;root.mkdir();shutil.copytree(S/'include',root/'include')
        if not repaired:(root/'include/focus/live_shelf.hpp').write_text(old_shelf)
        if covariance:(root/'include/focus/dynamics.hpp').write_text(quad)
        lib=root/'library.dylib';argv=['clang++','-std=c++17','-O3','-dynamiclib','-DQM_COVARIANCE='+str(int(covariance)),
             '-isysroot','SDKROOT','-isystem','SDKROOT/usr/include/c++/v1',
             '-I'+str(root/'include'),str(R/'host.cpp'),'-o',str(lib)]
        p=subprocess.run(argv,capture_output=True,text=True);(root/'compile.stdout').write_text(p.stdout);(root/'compile.stderr').write_text(p.stderr)
        build.append(dict(model=key,argv=argv,returncode=p.returncode));assert p.returncode==0,p.stderr
        models[key]=dict(source=str(root),library=str(lib),library_sha256=sha(lib),repaired=repaired,covariance=covariance,
                         dynamics_sha256=sha(root/'include/focus/dynamics.hpp'),shelf_sha256=sha(root/'include/focus/live_shelf.hpp'))
    fixture=fixtures()
    engineering=[]
    for sanitize in [False,True]:
        name='engineering-sanitized' if sanitize else 'engineering'
        argv=['clang++','-std=c++17','-O1' if sanitize else '-O3',
              '-isysroot','SDKROOT','-isystem','SDKROOT/usr/include/c++/v1',
              '-I'+str(R/'A1B1_E056_covariance/include'),str(R/'engineering.cpp'),'-o',str(R/name)]
        if sanitize:argv+=['-fsanitize=address,undefined','-fno-omit-frame-pointer']
        p=subprocess.run(argv,capture_output=True,text=True);(R/(name+'-compile.stdout')).write_text(p.stdout);(R/(name+'-compile.stderr')).write_text(p.stderr)
        engineering.append(dict(name=name,argv=argv,returncode=p.returncode));assert p.returncode==0,p.stderr
    dump('BUILD.json',dict(complete=True,models=models,commands=build,engineering=engineering,decimal_fixture=fixture))
    baseline=read(B/'BASELINE.json')
    dump('NONCLICK-PLAN.json',dict(
         out=str(R/'nonclick248'),library=models['A1B1_E056_covariance']['library'],
         panel=baseline['default_panel'],target_cases=baseline['default_panel'],
         target=dict(min_absolute_rms_fraction=0.,min_relative_rms_fraction=0.),
         diagnostic_full248=True,
         purpose='Button-unused engineering gate: all248 raw output hashes must equal accepted E056 baseline. No model improvement claim.',
         pins={models['A1B1_E056_covariance']['library']:models['A1B1_E056_covariance']['library_sha256']}))
    cases=read(DATA)['cases'];assert len(cases)==40
    pins={str(p):sha(p) for p in [Path(__file__).resolve(),R/'run.py',R/'host.cpp',R/'engineering.cpp',R/'engineering',R/'engineering-sanitized',R/'decimal-fixtures.txt',R/'BUILD.json',R/'candidate.patch',R/'NONCLICK-PLAN.json',DATA,
            OLD/'REPORT.md',OLD/'quickmatch-covariance.patch',M/'parallel20b/quickmatch-independent-review/FRESH-PLAN-FREEZE.json',M/'parallel20c/17-qm-target-blend/REPORT.md',B/'BASELINE.json',B/'SCORER.py',B/'common.py']}
    for c in cases:assert sha(c['input'])==c['input_sha256'];pins[c['input']]=c['input_sha256']
    for model in models.values():
        pins[model['library']]=model['library_sha256']
        for p in (Path(model['source'])/'include').rglob('*.hpp'):pins[str(p)]=sha(p)
    dump('PLAN-FREEZE.json',dict(complete=True,worker='W005',created_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),
         hypothesis='The E056 unity repair changes the effect of the fixed300ms covariance QuickMatch solver enough to meet the complete reachable stationary one/three-click target while preserving current-main guards and nonclick audio.',
         counted_unit='One new2x2 state-repair-by-fixed-solver interaction experiment, not a recount of old covariance code or cases.',
         factors=dict(A='0 originalf0 shelf state;1 acceptedE056',B='0 currentguarded overallpower ratio;1 same300ms quadraticcurrentblend solver'),
         old_results_retained='Originalcovariancequiet48ktone-noise−.241dB misses and prior nonperiodicboxcar failures remain rejected; no reusedoldarmiscounted as anewexperiment.',
         source_commit='24b2344c79671a05df915f083f3846def5ed91bc',models=models,cases=cases,
         candidate_equation='A=m²Pwet,B=2m(1-m)Cross,C=((1-m)²-1)Pdry; stablepositivequadraticroota; Output=clamp(20log10(a)-exactexistingfloatAutoGainmakeup,-30,24). m=currentblend, same300msEMA. No targetMix/window fallback after outcomes.',
         moment_equations='Unscaledwetpower anddry/wet crosspower update afteraudio with existing300msmeter coefficient; originalinput/outputpowerupdates unchanged. Reset bothnewscalars; noallocation/FIFO.',
         protocol='Freshcorepercase/arm; originalfull11sinputs; raw128 shortenedonlyclick/controlbounds; click5,7,9s. Score[6,7),[8,9),[10,11)s stereoRMSwithallclipped samples. Noaudiooutputsretained. Eightnonstationarydiagnosticsreportedseparately; nofuturecontentpredictionclaim.',
         feasibility='Before ANYclickreplays, currentE056baseline is rendered atconstantOutput−30/+24 for all40programs. Primarycase is endpoint-bracketed when BOTHfirst/third futurewindows bracket0dB inclusively. Sufficientcontinuitycriterion only, notproofunbracketedcasesunreachable. Everycase remainsreported; unbracketed nevercountaspass.',
         primary_gates=['Allindependentlybracketedstationarycaseswithin0.1dBafterBOTHoneandthreeclicks','Atleastonebracketedstationarycase;32stationary+8diagnosticcoverage',
             'No loss of any currentE056 first/third-click stationary0.1dBpass','Mix35 first-click meanabsoluteerror at least50percent lowerthan currentE056',
             'No currentE056 stationarycase first/third absoluteerror increase>0.02dB','Noincreasein currentE056 first/third futurewindow clippedchannelcount',
             'OnlyOutputmutates,finitelegalOutput,zeroAPIlatency; pairednonclick prefixesuint32exact',
             'E056+covariance button-unused all248 outputhashesbitexact toacceptedcurrentbaseline; no sourcepromotionwithoutrootfresh/native387validation'],
         interaction='For each fixedcase/click error measure e: (e(A1B1)-e(A1B0))-(e(A0B1)-e(A0B0)); signed and absolute-error contrasts retained. Noaggregateoverride.',
         engineering=dict(decimal=fixture,normal_sanitized=True,guards=7,partition_rate_pairs=3,no_process_click_allocations=True),
         no_installed_IDX_button_or_audibility_claim=True,no_new_Waves_or_device_calls=True,pins=pins))
    print('W005_FROZEN',sha(R/'PLAN-FREEZE.json'),flush=True)
if __name__=='__main__':main()
