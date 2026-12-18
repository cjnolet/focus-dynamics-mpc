"""Independent standard-library scalar audit; no DSP/helper imports or audio IO."""
from pathlib import Path
import datetime
import hashlib
import json
import math
import struct

R = Path(__file__).resolve().parent


def read(path):
    return json.loads(Path(path).read_text())


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def f32(value):
    return struct.unpack('f', struct.pack('f', value))[0]


def dump(path, value):
    with Path(path).open('x') as handle:
        handle.write(json.dumps(value, indent=2, allow_nan=False)+'\n')


def freeze():
    paths = [Path(__file__), R/'PLAN-FREEZE.json', R/'RESULT.json',
             R/'SYNTHETIC-RESULT.json', R/'TEMPORARY-CLEANUP.json',
             R/'audit.py', R/'audit.stderr', R/'SCALAR-AUDIT-PLAN.json',
             R/'SCALAR-AUDIT-SETUP-CORRECTION.json']
    paths += sorted((R/'cases').glob('*.json'))
    dump(R/'SCALAR-AUDIT-PLAN-v2.json', dict(complete=True, before_scalar_audit_outputs=True,
        created_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),
        reporting_only=True, audio_or_model_processing=False, changes_to_frozen_gates=0,
        purpose='Independently reconstruct frozen metrics and display an algebraically identical split of future-minus-recent residual.',
        identity='F-E = 10log10(Pout_future/Pout_recentEMA) - 10log10(Pin_future/Pin_recentEMA). All powers are already frozen; this is not an additional fit/model or a new acceptance gate.',
        future_clipping_energy='If original counts at.989999 and.99 agree and outputpeak=float32(.99), every counted sample equals the float32clipceiling, so count*float32(.99)^2. Otherwise report lower/upper bounds, never assume.',
        checks='Plan/data pins, all24 legal exactcommands/controls, dB/power identities, bank reconstruction, recent/future passcounts, clippingenergies, syntheticfsum, cleanup and scope.',
        pins={str(path.resolve()): sha(path) for path in paths}))


def main():
    plan = read(R/'PLAN-FREEZE.json')
    audit_plan = read(R/'SCALAR-AUDIT-PLAN-v2.json')
    result = read(R/'RESULT.json')
    checks = []

    def check(name, condition):
        checks.append(dict(check=name, pass_value=bool(condition)))
        assert condition, name

    def close(name, a, b, tolerance=1e-12):
        check(name, abs(a-b) <= tolerance)

    for path, value in (plan['pins'] | audit_plan['pins']).items():
        check('pin:'+path, sha(path) == value)
    all_records, splits = [], []
    check('casefiles8', len(list((R/'cases').glob('*.json'))) == 8)
    ceiling = f32(.99)
    for case in plan['cases']:
        row = read(R/'cases'/(case['id']+'.json'))
        check(case['id']+':input', row['input'] == case['original_input'])
        check(case['id']+':cleanup', row['temporary_audio_cleaned'])
        check(case['id']+':3clicks', len(row['clicks']) == 3)
        for action, measured in zip(case['clicks'], row['clicks']):
            label = case['id']+':click'+str(action['click'])
            check(label+':command', measured['selected_output_db'] == f32(action['selected_output_db']))
            controls = [f32(value) for value in case['controls']]
            controls[3] = f32(action['selected_output_db'])
            check(label+':allcontrols', measured['controls_constant_from_frame0'] == controls)
            check(label+':frame', measured['frame'] == action['frame'])
            check(label+':noclick', measured['QuickMatch_calls'] == 0)
            ema = measured['exact_past_EMA']
            pi, po = ema['input_power'], ema['raw_output_power']
            e = 10*math.log10(po/pi)
            close(label+':recentdb', e, ema['raw_output_minus_input_db'])
            check(label+':recentgate', ema['within_0p1_db'] == (abs(e) <= .1))
            check(label+':recentpass', abs(e) <= .1)
            close(label+':inputoriginal', pi, action['original_statistics']['Pdry'],
                  1e-12+1e-12*abs(pi))
            core = ema['core_unrounded_statistics']
            close(label+':inputcore', pi, core['Pdry'], 1e-12+1e-12*abs(pi))
            close(label+':coredb', 10*math.log10(core['Poutput']/core['Pdry']),
                  ema['core_unrounded_output_minus_input_db'])
            close(label+':outputrounding', abs(po-core['Poutput']), ema['raw_vs_unrounded_output_power_error'])
            check(label+':roundinggate', abs(po-core['Poutput']) <= 1e-7)
            powers = action['original_bank']['clipped_power']
            target = action['original_statistics']['Pdry']
            j = next(j for j in range(32) if powers[j] <= target <= powers[j+1] and powers[j] < powers[j+1])
            a, z = math.pow(10, (-30+54*j/32)/20), math.pow(10, (-30+54*(j+1)/32)/20)
            fraction = (math.pow(10, measured['selected_output_db']/20)-a)/(z-a)
            predicted = powers[j]+fraction*(powers[j+1]-powers[j])
            bp = measured['bank_prediction']
            check(label+':bracket', bp['bracket_indices'] == [j, j+1])
            close(label+':fraction', fraction, bp['selected_gain_fraction'])
            close(label+':bankpower', predicted, bp['predicted_power'])
            close(label+':bankdb', 10*math.log10(predicted/target), bp['predicted_minus_input_db'])
            close(label+':interpolation', e-bp['predicted_minus_input_db'], measured['recent_minus_bank_predicted_db'])
            future = measured['original_future_window']
            check(label+':frozenfuture', future == action['original_future_window'])
            f = 10*math.log10(future['output_sum_squares']/future['input_sum_squares'])
            close(label+':futuredb', f, future['output_minus_input_db'])
            check(label+':futuregate', future['within_0p1_db'] == (abs(f) <= .1))
            close(label+':residual', f-e, measured['future_minus_recent_db'])
            check(label+':samples', future['channel_samples'] == 2*case['rate'])
            inf = measured['input_future1s']
            close(label+':futureinput', inf['sum_squares'], future['input_sum_squares'],
                  1e-9+1e-12*future['input_sum_squares'])
            input_shift = 10*math.log10((future['input_sum_squares']/future['channel_samples'])/pi)
            output_shift = 10*math.log10((future['output_sum_squares']/future['channel_samples'])/po)
            close(label+':inputshift', input_shift, measured['input_future_power_minus_recent_EMA_db'])
            close(label+':splitidentity', output_shift-input_shift, f-e)
            cema, ecema = ema['output_clip_fraction_EMA'], ema['clipped_output_energy_EMA']
            check(label+':EMAclipbounds', cema*(.989999**2)-1e-12 <= ecema <= cema*(ceiling**2)+1e-12)
            check(label+':EMAclipshare', 0 <= ecema <= po)
            prefix = measured['prefix_clipping']
            nclip = prefix['clipped_ge_0p989999']
            # A sum over up to864000 frames needs a count-scaled rounding bound.
            # Each squared float32 is exact in binary64; one prefix sum addition/frame.
            steps = action['frame']
            gamma = (steps*2.**-52)/(1.-steps*2.**-52)
            rounding_bound = gamma*nclip*ceiling**2+1e-12
            check(label+':prefixclipbounds', nclip*(.989999**2)-rounding_bound <= prefix['clipped_output_energy'] <= nclip*ceiling**2+rounding_bound)
            check(label+':prefixcounts', prefix['channel_samples'] == 2*action['frame'] == measured['compared_channel_samples'])
            check(label+':inputburstenergy', prefix['input_abs_ge1_energy'] >= prefix['input_abs_ge1_count'])
            check(label+':burstfractions', all(0 <= value <= 1 for value in [
                ema['input_abs_ge1_fraction_EMA'], ema['input_abs_ge1_energy_share_EMA'],
                inf['abs_ge1_fraction'], inf['abs_ge1_energy_fraction']]))
            check(label+':APIparity', measured['raw_output_uint32_parity'])
            check(label+':FP', measured['FP_restored'] and all(before == after and during == (before | 1<<24)
                for before, during, after in measured['FP_states']))
            check(label+':scope', measured['API_latency_samples'] == 0 and measured['all_audio_finite'] and not measured['audio_retained'])
            count = future['clipped_ge_0p989999']
            exact_ceiling = count == future['clipped_ge_0p99'] and future['output_peak'] == ceiling
            eclow, echigh = count*.989999**2, count*ceiling**2
            if exact_ceiling:
                eclow = echigh
            splits.append(dict(case=case['id'], click=action['click'], recent_db=e, future_db=f,
                future_minus_recent_db=f-e, input_power_shift_db=input_shift,
                output_power_shift_db=output_shift,
                original_future_miss=abs(f) > .1,
                input_burst_fraction_recent_EMA=ema['input_abs_ge1_fraction_EMA'],
                input_burst_fraction_future=inf['abs_ge1_fraction'],
                input_burst_energy_share_recent_EMA=ema['input_abs_ge1_energy_share_EMA'],
                input_burst_energy_share_future=inf['abs_ge1_energy_fraction'],
                output_clip_fraction_recent_EMA=cema,
                output_clip_fraction_future=count/future['channel_samples'],
                output_clip_energy_share_recent_EMA=ecema/po,
                output_clip_energy_future_lower=eclow, output_clip_energy_future_upper=echigh,
                output_clip_energy_future_is_exact_from_ceiling_counts=exact_ceiling,
                output_clip_energy_share_future_lower=eclow/future['output_sum_squares'],
                output_clip_energy_share_future_upper=echigh/future['output_sum_squares']))
            all_records.append(measured)
    check('records24', len(all_records) == 24)
    check('samples24192000', sum(row['compared_channel_samples'] for row in all_records) == 24192000)
    for item in result['per_click_summary']:
        panel = [r for r in all_records if r['click'] == item['click']]
        check('pass8:'+str(item['click']), item['recent_within_0p1_db'] == 8)
        close('max:'+str(item['click']), item['recent_max_abs_db'], max(abs(row['exact_past_EMA']['raw_output_minus_input_db']) for row in panel))
        close('mean:'+str(item['click']), item['recent_mean_abs_db'], math.fsum(abs(row['exact_past_EMA']['raw_output_minus_input_db']) for row in panel)/8)
        check('futurecount:'+str(item['click']), item['original_future_within_0p1_db'] == sum(row['original_future_window']['within_0p1_db'] for row in panel))
    syn = read(R/'SYNTHETIC-RESULT.json')
    alpha = 1-math.exp(-1/(48000*.3))
    fixture = [[4.]*5+[.25]*7, [ceiling*ceiling]*5+[.25]*7, [ceiling*ceiling]*5+[0.]*7]
    synthetic_errors = []
    for index, power in enumerate(fixture):
        value = math.fsum(alpha*math.pow(1-alpha, 11-n)*p for n, p in enumerate(power))
        close('syntheticfsum'+str(index), value, syn['independent_meter'][index], 5e-15)
        synthetic_errors.append(abs(value-syn['independent_meter'][index]))
    check('known10clips', syn['counts'] == [24, 10, 10])
    close('knownclipenergy', syn['clipped_output_energy_observed'], 10*ceiling*ceiling, 5e-15)
    check('resultgates', all(result['gates'].values()))
    check('nospuriousacceptance', not result['development_eligible'] and not result['true_acceptance'])
    check('cleanup8', read(R/'TEMPORARY-CLEANUP.json')['all_removed'])
    dump(R/'FUTURE-RECENT-SPLIT.json', dict(complete=True, reporting_only=True,
        identity=audit_plan['identity'], rows=splits,
        all_original_future_failures_retained=True,
        does_not_change_W026_rejection=True, no_future_guarantee=True))
    dump(R/'INDEPENDENT-SCALAR-AUDIT.json', dict(complete=True, all_pass=True,
        created_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),
        checks=len(checks), details=checks, no_audio_processed=True,
        no_DSP_or_frozen_runner_import=True, max_synthetic_fsum_error=max(synthetic_errors),
        future_split_identity_max_absolute_error=max(abs(r['future_minus_recent_db']-(r['output_power_shift_db']-r['input_power_shift_db'])) for r in splits)))


if __name__ == '__main__':
    import sys
    if sys.argv[1:] == ['--freeze']:
        freeze()
    else:
        assert not sys.argv[1:]
        main()
