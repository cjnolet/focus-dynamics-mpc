from pathlib import Path
import sys
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent.parent))
from common import *
R=Path(__file__).resolve().parent;O=R.parent/'oracle01-bypass'
training=read(R/'oracle-r048000/RESULT.json');engineering=read(R/'ENGINEERING-RESULT.json')
rows=[]
for name,loc in training['rows'].items():
    q=read(loc['path']);rows.append(dict(name=name,baseline=q['baseline']['records'][0],candidate=q['candidate']['records'][0],strict_losses=len(q['checks']['strict_losses']),material_regressions=len(q['checks']['material_regressions']),candidate_hash=q['output_raw_sha256']))
payload=read(O/'reference/capture-plan.json')
c=next(c for c in payload['cases'] if c['rate']==48000 and c['program']=='output-history')
raw=O/'reference'/(c['name']+'-reference.f32');y=np.fromfile(raw,np.float32).reshape(-1,2)
samples=[]
for j in [3,4,5]:
    a,z=c['bounds'][j:j+2]
    offsets=sorted(set([-1,0,1,2,10,48,100,240,480,960,1920,z-a-1]))
    for offset in offsets:
        n=a+offset
        if n>=0 and n<z:
            l=float(y[n,0]);r=float(y[n,1]);samples.append(dict(segment=j,offset=offset,frame=n,left=l,right=r,left_binary32_hex=f'{int(y[n,0].view(np.uint32)):08x}',right_binary32_hex=f'{int(y[n,1].view(np.uint32)):08x}',input_left=1/64,input_right=-1/64,exact_binary64_y_over_x=l*64.,exact_binary64_side_transfer_minus_one=l*64.-1.,reference_mid=(l+r)*.5))
dump(R/'SEGMENT05-SOURCE-INDEPENDENT-DESCRIPTORS.json',dict(complete=True,rate=48000,reference_sha256=sha(raw),source='Raw reference sample bits and exact dyadic input1/64 only; no gain/time/phase fit or model inversion',bounds=c['bounds'],controls=c['actual_exposed_core_controls'],samples=samples,reserved96k_not_read=True))
proposal=dict(complete=True,executed=False,new_reference_budget=10,cached_validation_budget=1,owner='root_only',input='Exact nonzero SIDE DC1/64; MID0; Threshold0/Hard/Manual/Output6/Mix63; no extra resets,priming,FIFO,alignment or gainfit',
    hypotheses=[dict(id='H1',law='Finalgain freezes immediately throughoutBypass; resumes from same state onleave.',distinction='Reference during visible enterfade retains gain even afterOutput step.'),dict(id='H2',law='Gain20ms continues duringBypass until bypassprocessing becomes inactive/tiny; freezes only aftercompletion.',distinction='Visible fade reflects Output change; leave gain varies with duration until an inactivity cutoff.'),dict(id='H3',law='Bypass stores gain snapshot atenter, permits hidden gainclock tocontinue, then restores snapshot onleave.',distinction='Visible fade followsOutput step but leave shows edge gain discontinuity back tostored value.'),dict(id='H4',law='Gain alwayscontinues with no restore.',distinction='Visible fade and leave follow one uninterrupted20ms law; oldallsetter behavior must then arise from setter/gating semantics.')],
    duration_programs=dict(rates=[48000,96000],durations_seconds=[.010,.040,.120,.400],count=8,events='Output6 settled active0-.300s; enterBypass at round(.300sr)+7; changeOutput to-15 at entry+round(.001sr)+1; leave at entry+round(duration*sr)+3; continue active.500s. Send onlychangedcontrols afterinitialcompletecontrols. Shortblocks onlyoriginaleventbounds.'),
    setter_control_programs=dict(count=2,rates=[48000,96000],definition='Replay oracle01-bypass output-history EXACT input/bounds but set onlyactualchangedparameters afterinitialcompletecontrols; compare toexistingall12setter captures. This directly tests whether same-value setter callbacks restart/freeze internalstates.'),
    descriptors='Retain all full and originalwindow waveforms in metrics; sparse raw scalar transfer immediatelybefore/aftereveryevent and1,5,10,20,40ms offsets. Never infer hiddengain wheneffectiveblend is nearzero. Existing20ms Mixsquare hypothesis remains a seen mechanism, notacceptedproduction.',
    future_acceptance='Freeze any newcandidate on these mechanisms before new independentfreshprograms. All96k in W007 remainuntouched and canserveasreserved for aseparate properlyregistered successor; do notretroactivelycount W007candidateaspassed.')
dump(R/'NEXT-GAIN-CLOCK-ORACLE-PROPOSAL.json',proposal)
result=dict(complete=True,worker='W007',verdict='REJECT_TRAINING_MATERIAL_REGRESSIONS',source_promoted=False,production_acceptance=False,source_candidate= str(R/'candidate.patch'),candidate_freeze_sha256=sha(R/'CANDIDATE-FREEZE.json'),
    tested_hypothesis='20ms Mixstate squared whileBypass, ordinary Mixstate whileactive, finalgain frozen forentireBypass.',
    primary90percent_improvement_pass=training['target90percent'],means=training['means'],strict_losses=training['strict_losses'],material_regressions=training['material_regressions'],clip_count_increases=training['clip_count_increases'],engineering=engineering,
    coverage=dict(training_oracle_streams=5,reserved_oracle_streams=0,new_reference_calls=0,reference_mid_exactzero=True,oracle_named_records_includingfull=sum(len(read(q['path'])['candidate']['records']) for q in training['rows'].values()),candidate_block_partitions_perstream=[1,37,128],engineering_tests=6,currentmain19=0,currentmain248=0,actualnative387=0),
    training_rows=rows,candidate_audio_arrays_saved=0,parameter_calibration=0,delays_or_fifo_added=0,
    conclusion='Substantialmechanism progress butgainfreeze is incomplete: sixmaterialaliases in ONErapidOutput-historyleave segment05. No96k/default19/248extension, fallback orpromotion. SquaredMix law explains constant/Mixhistorytraining examples; this doesnotuniquelyproveplugininternalstructure orallsetterindependence.',
    host_delivery='Staticcapturehost sendsall12parameters eachsegment, includingunchangedvalues. No-op alreadyBypassedsegments aredry, butchanged-onlyoracle isneeded; no workerpluginload authorized.',
    next_proposal=str(R/'NEXT-GAIN-CLOCK-ORACLE-PROPOSAL.json'))
dump(R/'RESULT.json',result)
text='''# W007: Bypass Mix product and gain clock

Rejected for promotion. One globally defined causal candidate reduced the five48k mechanism programs' mean absolute RMS error by91.91% and relative RMS error by93.05%, but caused six material named-window regressions in one rapid Output-history leave segment. No strict record was lost and no unexpected clipping count increased. Aggregate improvement does not override that failure.

The exact candidate uses the ordinary20ms Mix state m targeting zero whileBypassed and requestedMix whileactive. It uses m² as the effective audio blend whileBypassed and m whileactive. Final linear gain is held whileBypassed. No state, fitted constant, audio delay, FIFO or allocation was added. The square produces the observed10ms settled fade because squaring a20ms exponential doubles its decay rate. It also explains why enteringBypass at partialMix p immediately gives p², and why rapid reversals differ from a single10ms blend state.

| Program,48k | Baseline RR | Candidate RR |
| --- | ---: | ---: |
'''
for q in rows:text+=f"| {q['name'].split('r048000-')[1]} | {q['baseline']['relative_rms']:.9g} | {q['candidate']['relative_rms']:.9g} |\n"
text+='''
The four constant/Mix-history examples become very close. The Output-history example reveals that freezing gain throughoutBypass is incomplete. Segment05 follows a shortBypass and a priorOutput edit; its complete-segment RR grows .005414→.030596, with five additional aliases reporting the same physical failure. The gate stopped the experiment before96k reference samples were loaded. The reserved rate remains untouched. No after-failure fallback or reduced candidate was tested.

All three existing core/control/stability tests pass normally and under ASan+UBSan. All five candidate streams are bit-exact under1/37/128 frame partitions, report zero latency and remain finite. These engineering results do not cure the scientific rejection. Current-main19/248, native387, ARM, UI/state, new independent reference, listening and hardware coverage were not run.

PLAN-FREEZE.json preceded all trajectory inspection. diagnose.py and TRAINING-TRAJECTORY.json contain only48k scalar trajectories and fixed exponential-recurrence diagnostics; no gain/time/phase fitting occurred. CANDIDATE-FREEZE.json preceded candidate waveform evaluation. Scalar per-program/full/named metrics and output hashes are in oracle-r048000. Original input/reference media remain read-only and no candidate audio arrays were saved. All frozen source remains in this lane; production and Git were untouched.

The public host resends all12 controls at each event. AlreadyBypassed no-op segments are exactdry, but this alone does not exclude same-value setter effects on hidden clocks. NEXT-GAIN-CLOCK-ORACLE-PROPOSAL.json requests ten root-only streams: eight rate/duration probes and two changed-only reproductions of the existingOutput-history programs. They distinguish immediatefreeze, continue-until-inactive, enter-snapshot/leave-restore and continuouslyrunning gain clocks. SEGMENT05-SOURCE-INDEPENDENT-DESCRIPTORS.json supplies exact raw floatbits and y/x scalars without model inversion. The proposal is unexecuted and grants no plugin-load authority.
'''
(R/'REPORT.md').write_text(text)
pins={str(p.relative_to(R)):sha(p) for p in sorted(R.rglob('*')) if p.is_file() and p.name!='FINAL-PINS.json'}
dump(R/'FINAL-PINS.json',dict(complete=True,all_writers_closed=True,files=pins))
print('SEALED',sha(R/'FINAL-PINS.json'))
