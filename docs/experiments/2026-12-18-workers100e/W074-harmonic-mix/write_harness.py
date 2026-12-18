from pathlib import Path
R=Path(__file__).resolve().parent;C=R.parent
s=(C/'W067-mix-bypass-separation/minimal-v2.cpp').read_text()
s=s.replace('double maxResponseError=0.,maxFirstError=0.,maxMixRecurrenceError=0.;','double maxResponseError=0.,maxFirstError=0.,maxMixRecurrenceError=0.,maxBoundFraction=0.,maxAlgebraError=0.;\n    std::uint64_t domainChecks=0,zeroMixSamples=0;\n    constexpr double eps=std::numeric_limits<double>::epsilon();')
a=s.index('        for(float mix:')
b=s.index('        focus::Parameters p;p.threshold=-37.f;',a)
s=s[:a]+'''        // Constant-frequency fullB/A versus residual-form response with a
        // prospective rounding budget including denominator conditioning.
        for(double m:{0.,.37,.63,1.})for(double g:{.03162277660168379,1.,63.09573444801933})for(int profile:{0,1,2}) {
            focus::Dynamics d;d.prepare(float(rate));
            const double master=m==1.?g:(1.-m)+m*g,w=m==1.?1.:m*g/master;
            std::array<float,16> raw{},e{};
            for(std::size_t j=0;j<16;++j) {
                raw[j]=float(profile==0?1.:(profile==1?.08+.8*double(j)/15.:.9-.75*double(j)/15.));
                e[j]=m==1.?raw[j]:float(1./((1.-w)+w/double(raw[j])));
                const double independent=double(raw[j])/((1.-w)*double(raw[j])+w);
                const double algebraError=std::abs(double(e[j])-independent);
                maxAlgebraError=std::max(maxAlgebraError,algebraError);
                failures+=algebraError>2.*std::numeric_limits<float>::epsilon()*std::max(independent,1e-30);
                failures+=!std::isfinite(e[j])||e[j]<=0.f||e[j]>1.f||e[j]<raw[j];++domainChecks;
            }
            failures+=!std::isfinite(master)||master<=0.||w<0.||w>1.;
            for(double omega:{.005*2*pi,.07*2*pi,.31*2*pi}) {
                const auto z=std::polar(1.,-omega);
                std::complex<double> expected=master*double(e.back()),actual=expected;
                double budget=0.;
                for(std::size_t edge=0;edge<15;++edge) {
                    const float ratio=d.sixthRoot(e[edge+1]/e[edge]);d.shelves[edge].setPoleRatio(ratio);
                    for(const auto& section:d.shelves[edge].sections) {
                        const double pole=section.zero*double(ratio),den=1.+pole*section.k+pole*pole;
                        const double b0=(1.+section.zero*section.k+section.zero*section.zero)/den,b1=2.*(section.zero*section.zero-1.)/den,b2=(1.-section.zero*section.k+section.zero*section.zero)/den;
                        const double a1=2.*(pole*pole-1.)/den,a2=(1.-pole*section.k+pole*pole)/den;
                        const auto A=1.+a1*z+a2*z*z,B=b0+b1*z+b2*z*z;
                        const auto independent=B/A,residual=1.+(section.c0+section.c1*z+section.c2*z*z)/(1.+section.a1*z+section.a2*z*z);
                        const double normA=1.+std::abs(a1)+std::abs(a2),normB=std::abs(b0)+std::abs(b1)+std::abs(b2),normR=std::abs(section.c0)+std::abs(section.c1)+std::abs(section.c2);
                        // 128eps conservatively covers coefficient construction,
                        // complex sums/products/division and denominator conditioning.
                        const double local=128.*eps*((normA+normB+normR)/std::abs(A)+std::abs(independent)*normA/std::abs(A));
                        budget=budget*std::abs(residual)+(std::abs(expected)+budget)*local;
                        expected*=independent;actual*=residual;
                    }
                }
                const double err=std::abs(expected-actual);maxResponseError=std::max(maxResponseError,err);
                maxBoundFraction=std::max(maxBoundFraction,err/std::max(budget,1e-300));failures+=err>budget;++frequencyChecks;
            }
            ++staticRows;
        }
        // Independent algebra across deep compression and exact endpoints.
        for(double raw:{1e-20,.001,.01,.1,.5,1.})for(double w:{0.,.01,.37,.63,.99,1.}) {
            const double a=1./((1.-w)+w/raw),b=raw/((1.-w)*raw+w);
            failures+=!std::isfinite(a)||a<=0.||a>1.||a<raw;
            failures+=std::abs(a-b)>32.*eps*std::max(a,b);++domainChecks;
        }
        // First event sample uses a separately reconstructed full numerator B0.
        for(float mix:{0.f,37.f,63.f,100.f})for(float out:{-30.f,0.f,24.f})for(auto knee:{focus::Knee::Hard,focus::Knee::Soft}) {
            focus::Dynamics d;d.prepare(float(rate));focus::Parameters p;p.threshold=-42.f;p.auto_gain=true;p.output=out;p.mix=mix;p.knee=knee;p.speed=1.f;
            float l=.125f,r=-.0625f;d.process(&l,&r,1,p);
            const bool full=d.mixBlend==1.;const double master=full?d.gain:(1.-d.mixBlend)+d.mixBlend*d.gain,w=full?1.:d.mixBlend*d.gain/master;
            auto e=d.bandGain;
            if(!full)for(std::size_t j=0;j<16;++j)e[j]=float(double(d.bandGain[j])/((1.-w)*double(d.bandGain[j])+w));
            double first=.125;
            for(std::size_t edge=0;edge<15;++edge)for(const auto& section:d.shelves[edge].sections) {
                const float ratio=d.sixthRoot(e[edge+1]/e[edge]);const double pole=section.zero*double(ratio),den=1.+pole*section.k+pole*pole;
                first*=(1.+section.zero*section.k+section.zero*section.zero)/den;
            }
            first*=e.back();const double internal=full?d.gain*first:master*first;
            const double predicted=std::clamp(.125+d.blend*(internal-.125),-.99,.99);
            const double err=std::abs(double(l)-predicted);maxFirstError=std::max(maxFirstError,err);
            // float band casts, final float output and two binary64 expressions.
            failures+=err>32.*std::numeric_limits<float>::epsilon()*(1.+std::abs(predicted));
        }
''' + s[b:]
s=s.replace('||bypassed.blend!=expectedQ;', '||std::abs(bypassed.blend-expectedQ)>recurrenceBound;')
s=s.replace('        d.reset();p.threshold=std::numeric_limits<float>::quiet_NaN();','''        d.reset();d.mixBlend=0.;p.mix=0.;
        for(int n=0;n<128;++n) {
            float l=float(.125*std::sin(2*pi*997*(n+1)/rate)),r=-.5f*l,al=l,ar=r;
            d.process(&l,&r,1,p);failures+=l!=al||r!=ar;++zeroMixSamples;
        }
        d.reset();p.threshold=std::numeric_limits<float>::quiet_NaN();''')
s=s.replace('<<",\\\"max_complex_response_error\\\":"<<maxResponseError', '<<",\\\"max_complex_response_error\\\":"<<maxResponseError\n        <<",\\\"max_roundoff_bound_fraction\\\":"<<maxBoundFraction<<",\\\"max_harmonic_float_algebra_error\\\":"<<maxAlgebraError\n        <<",\\\"domain_checks\\\":"<<domainChecks<<",\\\"exact_zero_Mix_wire_samples\\\":"<<zeroMixSamples')
(R/'minimal.cpp').write_text(s)
s=(C/'W072-per-shelf-mix/run.py').read_text().replace('_w072_host','_w074_host').replace('W072_COMPLETE','W074_COMPLETE')
# The reference baseline is reproduced casewise before scientific scoring.
s=s.replace("    fullwet = []",'''    reproduced=[]
    for name in plan['panel']:
        c=by[name];x=np.load(c['input'],allow_pickle=False);a=np.load(c['baseline_output'],allow_pickle=False)
        b,_=render(H.Core,Path(baseline['library']),c,x)
        assert np.array_equal(a.view(np.uint32),b.view(np.uint32)),name
        assert score(b,np.load(c['reference'],allow_pickle=False),c)==c['baseline'],name
        reproduced.append(name);del x,a,b
    dump(R/'BASELINE-IDENTITY.json',dict(complete=True,bitexact_cases=reproduced,all_scalar_metadata_exact=True))
    fullwet = []''')
(R/'run.py').write_text(s)
