from pathlib import Path
import ast, hashlib, json
R=Path(__file__).resolve().parent
C=R.parent
prior=C/'W070-pole-ratio-mix'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
for name in ['prepare.py','run.py','finalize.py','minimal.cpp']:
    s=(prior/name).read_text().replace('W070','W071').replace('w070','w071')
    if name=='prepare.py':
        s=s.replace('// Mix linearly morphs each physical pole ratio from unity.','// Mix moves each numerator zero from the original pole toward its original zero.')
        s=s.replace('                const double effectiveRatio=fullWet?double(rawRatio):1.+weight*(double(rawRatio)-1.);\n                shelves[edge].setPoleRatio(effectiveRatio);','                if(fullWet)shelves[edge].setPoleRatio(rawRatio);\n                else shelves[edge].setZeroWeight(rawRatio,weight);')
        marker="    flags = ['clang++'"
        add='''    p = out / 'include/focus/live_shelf.hpp'
    shelf_old = p.read_text()
    marker = '    double process(double x,std::size_t c) noexcept {'
    section_method = """    // Research: preserve the original dynamic pole and morph numerator zero.
    void setZeroWeight(double ratio,double weight) noexcept {
        const double pole=zero*ratio,effectiveZero=pole+weight*(zero-pole);
        const double den=1.+pole*k+pole*pole;
        const double difference=effectiveZero-pole,sum=effectiveZero+pole;
        const double squareDifference=difference*sum;
        c0=(difference*k+squareDifference)/den;
        c1=2.*squareDifference/den;
        c2=(-difference*k+squareDifference)/den;
        a1=2.*(pole*pole-1.)/den;a2=(1.-pole*k+pole*pole)/den;
        identity=effectiveZero==pole;
    }
"""
    assert shelf_old.count(marker)==1
    shelf_new=shelf_old.replace(marker,section_method+marker)
    marker='    double process(double x,std::size_t channel) noexcept {'
    assert shelf_new.count(marker)==1
    shelf_new=shelf_new.replace(marker,'    void setZeroWeight(double ratio,double weight) noexcept {for(auto& section:sections)section.setZeroWeight(ratio,weight);}'+'\\n'+marker)
    p.write_text(shelf_new)
    with (R/'candidate.patch').open('a') as f:
        f.write(''.join(difflib.unified_diff(shelf_old.splitlines(True),shelf_new.splitlines(True),fromfile='a/include/focus/live_shelf.hpp',tofile='b/include/focus/live_shelf.hpp')))
'''
        assert marker in s
        s=s.replace(marker,add+marker)
        s=s.replace("'W065-weighted-log-mix/REPORT.md','W067-mix-bypass-separation/REPORT.md'","'W065-weighted-log-mix/REPORT.md','W067-mix-bypass-separation/REPORT.md','W069-per-section-mix/REPORT.md','W070-pole-ratio-mix/REPORT.md','W070-pole-ratio-mix/RESULT.json'")
        s=s.replace("hypothesis='Mix interpolates physical shelf pole ratios linearly toward unity, preserving raw compression bands, with independent internal Mix and outer Bypass.'", "hypothesis='Mix moves each numerator zero linearly from its original dynamic pole toward its original fixed zero, retaining original poles and raw compression bands, with independent internal Mix and outer Bypass.'")
        s=s.replace("distinction='W064/W067 interpolate band amplitudes; W065 geometric band amplitudes; W069 separately mixes stage audio. W071 instead interpolates the already-computed original float SixthRoot adjacent-band pole ratio in binary64. No gain/stageaudio interpolation, tuning or alternate candidate.'", "distinction='W070 moved the pole at fixed zero. W071 retains original pole p=z*rawSixthRoot(float(rawGnext/rawGprev)) and changes physical numerator zero to p+w*(z-p). W069 stage-audio blend instead linearly combines complete numerator polynomials: its quadratic-zero term differs by w*(1-w)*(z-p)^2. W064/W067 amplitude, W065 geometric bands are separate. No tuning or alternate candidate.'")
        s=s.replace("partial='master=(1-m)+m*g; w=m*g/master; rawRatio=existingSixthRoot(float(rawGnext/rawGprev)); effectiveRatio=1+w*(double(rawRatio)-1), binary64; pass to original E056 shelf. effectiveTop=(1-w)+w*double(rawG.back); wet*=effectiveTop; internalOutput=master*wet; output=clamp(input+q*(internalOutput-input),-.99,.99).'", "partial='master=(1-m)+m*g; w=m*g/master; rawRatio=existingSixthRoot(float(rawGnext/rawGprev)); p=z*double(rawRatio); zeff=p+w*(z-p) in binary64; original k=1/Q. D=(1+p*k+p*p,2*(p*p-1),1-p*k+p*p); N=(1+zeff*k+zeff*zeff,2*(zeff*zeff-1),1-zeff*k+zeff*zeff). Each SOS has high-frequency gain1. Residual c=(N-D)/D0 computed through factored difference. effTop=(1-w)+w*double(rawG.back); internal=master*effTop*cascade; output=clamp(input+q*(internal-input),-.99,.99).'")
        s=s.replace("edges='m continues during Bypass. q has no detector/filter/coefficient dependency. Finite clamped m in[0,1], positive original g give master>0; no epsilon/clamp/fallback. At exact m0 w0, effectiveRatio1, effectiveTop1 and master1; positive master and 0<=w<=1. Actual canonicalq2 isMix63, not a fullwet identity stream.'", "edges='m continues during Bypass. q has no detector/filter/coefficient dependency. Finite clamped m in[0,1], positive original g give master>0; no epsilon/clamp/fallback. At exact m0, w0, zeff=p, N=D, residualc=0, identitywire=true, effTop=master=1, retaining original poles and existing E056 unity state rules. At exact m1 call original setPoleRatio and original output arithmetic, not an algebraically equivalent recomputation. Actual q2 isMix63, not fullwet. Independent zero-weight1 coefficient checks use epsilon budget because zeff=p+1*(z-p) need not round exactly to z.'")
        s=s.replace("engineering='6rates8/44.1/48/88.2/96/192k; static physical pole-ratio/domain/complex response with a priori epsilon conditioning budget;", "engineering='6rates8/44.1/48/88.2/96/192k; 360 independent SOS zero-law rows plus144 cascade control rows/constant-frequency response with a priori128*DBLepsilon*(1+absH)*conditioning bound; firstfloat8*FLTepsilon*(1+absy), independentMix8*DBLepsilon*(n+1); exact only paired same arithmetic;")
    elif name=='minimal.cpp':
        s=s.replace('const double ratio=full?double(raw):1.+weight*(double(raw)-1.);','const double ratio=double(raw);')
        s=s.replace('failures+=mix==0.f&&ratio!=1.;','')
        s=s.replace('const double pole=s.zero*double(ratio),den=1.+pole*s.k+pole*pole;', 'const double pole=s.zero*double(ratio),den=1.+pole*s.k+pole*pole;\n                    const double zeff=full?s.zero:pole+weight*(s.zero-pole);')
        s=s.replace('(1.+s.zero*s.k+s.zero*s.zero)/den','(1.+zeff*s.k+zeff*zeff)/den').replace('2.*(s.zero*s.zero-1.)/den','2.*(zeff*zeff-1.)/den').replace('(1.-s.zero*s.k+s.zero*s.zero)/den','(1.-zeff*s.k+zeff*zeff)/den')
        s=s.replace('std::uint64_t independentSamples=0;', 'std::uint64_t independentSamples=0,zeroLawRows=0,zeroLawChecks=0;')
        marker='        for(float mix:{0.f,37.f,63.f,100.f})'
        block='''        for(double q:{.5176380902050415247,.7071067811865475244,1.9318516525781365735})
        for(double ratio:{1e-4,.4,1.,2.5,1e4}) for(double weight:{0.,.37,.63,1.}) {
            focus::live::ShelfSection s;s.prepare(997.,rate,q);s.setZeroWeight(ratio,weight);
            const double z=pi*997./rate,pole=z*ratio,zeff=pole+weight*(z-pole),den=1.+pole/q+pole*pole;
            const double b0=(1.+zeff/q+zeff*zeff)/den,b1=2.*(zeff*zeff-1.)/den,b2=(1.-zeff/q+zeff*zeff)/den;
            const double a1=2.*(pole*pole-1.)/den,a2=(1.-pole/q+pole*pole)/den;
            failures+=!std::isfinite(s.c0)||!std::isfinite(s.c1)||!std::isfinite(s.c2)||!std::isfinite(s.a1)||!std::isfinite(s.a2);
            failures+=std::abs(a2)>=1.||1.+a1+a2<=0.||1.-a1+a2<=0.;
            failures+=weight==0.&&(!s.identity||s.c0!=0.||s.c1!=0.||s.c2!=0.);
            for(double omega:{.005*2*pi,.31*2*pi,pi}) {
                const auto v=std::polar(1.,-omega);
                const auto expected=(b0+b1*v+b2*v*v)/(1.+a1*v+a2*v*v);
                const auto actual=1.+(s.c0+s.c1*v+s.c2*v*v)/(1.+s.a1*v+s.a2*v*v);
                const double conditioning=(1.+std::abs(b0)+std::abs(b1)+std::abs(b2)+std::abs(a1)+std::abs(a2))/std::abs(1.+a1*v+a2*v*v);
                const double err=std::abs(expected-actual);maxResponseError=std::max(maxResponseError,err);
                failures+=err>128.*std::numeric_limits<double>::epsilon()*(1.+std::abs(expected))*conditioning;
                if(omega==pi)failures+=std::abs(expected-std::complex<double>(1.,0.))>128.*std::numeric_limits<double>::epsilon()*conditioning;
                ++zeroLawChecks;
            }
            if(weight==0.)for(int i=0;i<4;++i){double x=.125*(i+1);failures+=s.process(x,0)!=x;}
            ++zeroLawRows;
        }
'''
        assert marker in s;s=s.replace(marker,block+marker)
        s=s.replace('<<",\\\"static_control_rows\\\":"<<staticRows', '<<",\\\"zero_law_rows\\\":"<<zeroLawRows<<",\\\"zero_law_frequency_checks\\\":"<<zeroLawChecks\n        <<",\\\"static_control_rows\\\":"<<staticRows')
    else:
        s=s.replace('REJECT_LINEAR_PHYSICAL_POLE_RATIO_MIX','REJECT_LINEAR_PHYSICAL_ZERO_LOCATION_MIX')
        s=s.replace('One private E056 dynamics.hpp correction only','Two private E056 synthesis header changes only')
        s=s.replace('linear physical pole-ratio Mix','linear physical zero-location Mix')
        s=s.replace('linearly interpolates physical shelf pole ratios with independent Mix and Bypass','retains original physical poles and linearly moves numerator zero locations with independent Mix and Bypass')
        s=s.replace('Original float adjacent-band division and SixthRoot produce rawRatio; the effective ratio is binary64 `1+w*(rawRatio-1)`. E056 shelves use that ratio and top attenuation `(1-w)+w*rawBand.back()`.', 'Original float adjacent-band division and SixthRoot produce rawRatio; original pole `p=z*rawRatio` stays fixed and numerator zero is binary64 `zeff=p+w*(z-p)` with the original Q. Numerator high-frequency gain is one. Top attenuation is `(1-w)+w*rawBand.back()`.')
        s=s.replace('pole-ratio-control rows','cascade-control rows plus 360 direct zero-law rows/1080 direct frequency checks')
        s=s.replace('Defined amplitude routing implementation tests','Defined zero-location morph implementation tests')
    (R/name).write_text(s)
    if name.endswith('.py'):ast.parse(s)
reports=['W060-mix-linearity/REPORT.md','W066-manual-mix-linearity/REPORT.md','W064-filter-gain-mix/REPORT-v2.md','W065-weighted-log-mix/REPORT.md','W067-mix-bypass-separation/REPORT.md','W069-per-section-mix/REPORT.md','W070-pole-ratio-mix/REPORT.md']
terms=['zero-location','zero location','effectivezero','zeff','pole+weight*(zero-pole)','numerator zero','stage-audio','per-sos']
hits=[];files=[]
for parent in [C,C.parent/'parallel20d',C.parent/'parallel20c']:
    for p in parent.rglob('*REPORT*.md'):
        if any(x in p.parts for x in ['source','candidate','build','docs','SDK']):continue
        if p.is_relative_to(R):continue
        files.append(p);ss=p.read_text().lower();ts=[t for t in terms if t in ss]
        if ts:hits.append(dict(path=str(p),sha256=sha(p),terms=ts))
(R/'NOVELTY.json').write_text(json.dumps(dict(complete=True,searched_report_files=len(files),terms=terms,hits=hits,reviewed_reports={str(C/p):sha(C/p) for p in reports},distinction='W070 interpolates original pole at fixed numerator zero; W071 interpolates numerator zero at fixed original pole. W069 interpolates complete SOS numerator polynomials via audio blend: its quadratic zero term differs from W071 by w*(1-w)*(z-p)^2. W064/W067 amplitude bands and W065 geometric band profile are separate. This scoped report scan is not semantic global uniqueness proof.'),indent=2,allow_nan=False)+'\n')
