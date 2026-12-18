from pathlib import Path
import ast,datetime,hashlib,json
R=Path(__file__).resolve().parent
B=R.parent
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
for name in ['freeze.py','run.py']:ast.parse((R/name).read_text())
paths=[R/'freeze.py',R/'run.py',R/'reducer.cpp',B/'CHARTER.md',B/'W042-qm-control-history-limits/run.py',B/'W042-qm-control-history-limits/meter.cpp',B/'W046-qm-always-bank-history/PLAN-FREEZE.json',B/'W046-qm-always-bank-history/NUMERICAL-DIAGNOSTIC.json']
plan=dict(worker='W049',created_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),
    hypothesis='The absolute1e-12 raw-vs-block-closedform check is stricter than binary64 forward accuracy for late high-level DC at96k; independent deterministic rate/power/N bounds accept correct reducers while rejecting actual coefficient/index defects.',
    status='NUMERICAL_VALIDATOR_STUDY_NOT_DSP_ACCEPTANCE',
    no_old_result_or_gate_changes=True,no_model_edits=True,
    rates=[8000,11025,16000,22050,32000,44100,48000,88200,96000,176400,192000],
    block_sizes=[37,128,512],families=['dc88','dc99','step88','impulse'],
    checkpoints='Sorted unique1,2,37,127,128,129,floor(.3*rate),rate,5*rate,7*rate,9*rate,11*rate. Blocks additionally split only at exact checkpoints and defined power changes.',
    inputs='Exact binary64 squares of binary32 .88/.99; step88 is0untilfloor(rate/2), dc88 until2*rate, dc88/4 afterward; impulse ispower1 atframe0 then0. Reducer arithmetic only; no DSP/audio files.',
    reference='Decimal90 exact recurrence with exact binary64 alpha and power, evaluated per constant segment by p+(state-p)*(1-alpha)^n; recomputed independently per checkpoint from0.',
    derivation={
        'unit_roundoff':'u=2^-53; gamma(k)=k*u/(1-k*u); normal round-to-nearest operations, no FMA or underflow in tested nonzero values.',
        'raw_local':'For0<=p,s<=S, local subtract/multiply/add error <=d*S, d=u+(1+u)*gamma(2)*a. This follows |p-s|<=S and |(1-a)s+a*p|<=S.',
        'raw_invariant':'c=d/a<1; S=P/(1-c) proves0<=s<=S by s_next<=(1-a)S+aP+dS=S. Absolute state error <=c*S*(1-(1-a)^N), conservatively capped by c*S.',
        'closed_coefficient_certificate':'Certify all np.power(q,k), Python q**k and computed a*np.power(q,k), k0..512, relative error<=8u against Decimal90. q=fl(1-a) must exactly equal1-Decimal(a). Certificate failure is setup failure; no adaptive bound.',
        'closed_local':'Nonnegative weighted dot ofn inputs plus previous state; exact coefficient sum1; coefficient <=8u, atmost2n+3 arithmetic roundings. Conservative D_n=gamma(2n+16). Computed block result <=(1+D_n)*((1-a)^n*s+(1-(1-a)^n)*P).',
        'closed_invariant':'For each n=1..maxblock, qn=(1-a)^n; require (1+D_n)*qn<1. S_closed=max_n((1+D_n)*(1-qn)*P/(1-(1+D_n)*qn)). At each actual block: E_next<=qn*E_prev+D_n*max(S_closed,P). Compare independently to Decimal90 plus1e-70 absolute guard.',
        'raw_vs_closed':'Triangle bound raw_bound+closed_bound; no fixed absolute cutoff and no dependence on observed mismatches.',
        'alpha_evaluation':'Independently certify |a-(1-exp(-1/(Decimal(rate)*Decimal(.300))))|<=4u. This is separate coefficient physical-time quantization, not counted as mismatch between reducers using identical a. FiniteN physical ideal difference <=N*|delta_a|*P.',
    },
    negative_controls='On dc88 atN=floor(.3*rate), compare raw using a*(1+1e-7), raw missing one update, raw adding one update to original exact-alpha reference. Each must exceed the unchanged computed numerical bound in all11rates. No negative-control magnitude retuning.',
    gates=['Every coefficient certificate passes','All132 procedural streams and all checkpoints within independently derived raw/closed/triangle bounds','All33 deliberately wrong coefficient/index controls detected','Saved W046 input-DC mismatches consistent with exact-alpha bound; retain all16 original validator flags and original developmentfalse'],
    limitations=['No new DSP/audio/native387/fresh IDX acceptance','No old1e-12 gate waived or rewritten','Requires new root qualification epoch if used instead of fixed cutoff','Bounds concern arithmetic power reducer, not matching semantics or output waveform'],
    new_reference_calls=0,audio_arrays_saved=0,pins={str(p):sha(p) for p in paths})
with (R/'PLAN-FREEZE.json').open('x') as f:f.write(json.dumps(plan,indent=2,allow_nan=False)+'\n')
print('W049 frozen',sha(R/'PLAN-FREEZE.json'))
