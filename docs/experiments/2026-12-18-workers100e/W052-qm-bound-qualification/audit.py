"""Standard-library scalar/source audit, independent of frozen result reducers."""
from pathlib import Path
import datetime,hashlib,json,math

R=Path(__file__).resolve().parent;B=R.parent
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
read=lambda p:json.loads(Path(p).read_text())
def dump(p,v):
    with p.open('x') as f:f.write(json.dumps(v,indent=2,allow_nan=False)+'\n')

def main():
    result=read(R/'RESULT.json');plan=read(R/'PLAN-FREEZE.json')
    checks=0
    def check(ok):
        nonlocal checks
        checks+=1
        assert ok,checks
    for p,h in plan['pins'].items():check(sha(p)==h)
    endpoints=[json.loads(s) for s in (R/'new32-endpoints.stdout').read_text().splitlines()]
    native=[json.loads(s) for s in (R/'new32-native.stdout').read_text().splitlines()]
    check(len(native)==len(endpoints)==32)
    recent=[];future=[];channel_samples=0
    for row,e in zip(native,endpoints):
        check(row['id']==e['id']);channel_samples+=row['native_core_samples']
        check(row['native_core_mismatches']==0 and row['native_core_max_error']==0 and row['metadata_verified'] and row['latency']==0)
        check(row['actual_controls']==e['actual_controls'] and row['actual_input_gain']==e['actual_input_gain'])
        for j,a in enumerate(row['clicks']):
            check(a['selected_output']==a['expected_output'] and a['only_output_changed'] and a['button_reset_zero'] and a['callbacks_exact'])
            p=a['past'];reachable=e['low'][j]['output_power']<=p['input_power']<=e['high'][j]['output_power']
            er=10*math.log10(p['output_power']/p['input_power'])
            check(abs(er-p['error_db'])<1e-11)
            recent.append((row['id'],j+1,er,reachable))
            f=a['future'];ef=10*math.log10(f['output_sum']/f['input_sum'])
            check(abs(ef-f['error_db'])<1e-10)
            check(0<=f['clipped_ge_0p99']<=f['clipped_ge_0p989999']<=f['samples'])
            future.append((row['id'],j+1,ef))
    computed32=dict(all_reachable_firstthird_recent=all(not z[3] or abs(z[2])<=.1 for z in recent if z[1] in [1,3]),
        all96_reachable_recent=all(not z[3] or abs(z[2])<=.1 for z in recent))
    for k,v in computed32.items():check(result['native32'][k]==v)
    saved=read(R/'NEW32-RESULT.json');check(channel_samples==saved['total_compared_channel_samples'])
    check(max(abs(z[2]) for z in recent)==saved['max_recent_abs_db'])
    n=read(R/'NONCLICK-RESULT.json');check(len(n['checks'])==248 and all(z['bitexact'] for z in n['checks']))
    primary=read(R/'nonclick248/RESULT.json');check(primary['full248_evaluated'] and not primary['strict_losses'] and not primary['material_regressions'] and not primary['clipping_count_increases'])
    history=[];W031losses=[];E056pastloss=[];E056futureloss=[]
    for path in sorted((B/'W046-qm-always-bank-history/cases').glob('*.json')):
        obj=read(path)
        if obj['group']!='history8':continue
        for j,p in enumerate(obj['candidate']['past']):
            m=p['meter'];err=10*math.log10(m['output_ema']/m['input_ema'])
            check(abs(err-m['output_minus_input_db'])<1e-10)
            history.append(dict(case=obj['id'],click=j+1,past_db=err))
            check(abs(err)<=.1)
            old=obj['E056']['past'][j]['meter']
            if abs(old['output_minus_input_db'])<=.1 and abs(err)>.1:E056pastloss.append((obj['id'],j+1))
            if j in [0,2]:
                f=obj['candidate']['stream']['future_windows'][j]
                oldf=obj['E056']['stream']['future_windows'][j]
                if abs(oldf['output_minus_input_db'])<=.1 and abs(f['output_minus_input_db'])>.1:E056futureloss.append((obj['id'],j+1))
                prior=obj['W031']['stream']['future_windows'][j]
                if abs(prior['output_minus_input_db'])<=.1 and abs(f['output_minus_input_db'])>.1:W031losses.append(dict(case=obj['id'],click=j+1,candidate_db=f['output_minus_input_db'],baseline_db=prior['output_minus_input_db']))
    check(len(history)==24 and not E056pastloss and not E056futureloss)
    check(len(W031losses)==2 and W031losses==result['original_W031_future_losses'])
    check(len(result['original_history8_future_failures'])==8)
    extra=result['conditional75']
    if extra['run']:
        n=read(R/'native75.stdout');actions=[a for c in n['cases'] for a in c['clicks']]
        check(n['case_count']==75 and len(actions)==225)
        check(all(c['native_core_audio_exact'] and c['mismatched_channel_samples']==0 and c['maximum_absolute_error']==0 for c in n['cases']))
        check(all(a['output_control_parity'] and a['only_output_changed'] and a['button_reset_zero'] and a['requested_guard_preserved_output'] and a['output_notification_gate'] and a['reset_notification_exact_zero'] for a in actions))
        check(all(c['persistent_state_recall'] and c['state_load_reset_audio_exact'] and c['resume_reset_audio_exact'] and c['latency_zero'] for c in n['cases']))
    check(sha(R/'source/include/focus/dynamics.hpp')=='b251bfd60661a45092b06a14e023cc822e6fa1cc53b8f983bf8d5d45b1abbc33')
    check(read(B/'W046-qm-always-bank-history/RESULT.json')['development_eligible'] is False)
    check(result['original_W046_failed_numerical_gate_preserved'] and result['all16_original_flags_retained'])
    dump(R/'INDEPENDENT-SCALAR-AUDIT.json',dict(complete=True,all_pass=True,checks=checks,
        recent32_total=len(recent),firstthird_passes=sum(not z[3] or abs(z[2])<=.1 for z in recent if z[1] in [1,3]),
        all96_recent_passes=sum(not z[3] or abs(z[2])<=.1 for z in recent),future96_passes=sum(abs(z[2])<=.1 for z in future),
        native32_channel_samples=channel_samples,history24=history,history_E056_past_losses=E056pastloss,history_E056_firstthird_future_losses=E056futureloss,
        W031_firstfuture_pass_losses_retained=W031losses,all8_history_firstfuture_fails_retained=True,
        no_candidate_rerender=True,no_audio_decoded=True,no_FOCUS_or_author_helper_import=True,
        source_and_original_outcome_pins_unchanged=True))
    print('Independent scalar audit PASS',checks)

if __name__=='__main__':main()
