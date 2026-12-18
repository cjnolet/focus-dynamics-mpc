"""Independent standard-library scalar/source audit. No DSP helper import/audio."""
from pathlib import Path
import sys
sys.dont_write_bytecode = True
import ast, datetime, hashlib, json, math, struct

R = Path(__file__).resolve().parent
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
read = lambda p: json.loads(Path(p).read_text())
f32 = lambda x: struct.unpack('f', struct.pack('f', x))[0]

def dump(name, value):
    with (R/name).open('x') as f:
        f.write(json.dumps(value, indent=2, allow_nan=False)+'\n')

def main():
    ast.parse(Path(__file__).read_text())
    plan, result = read(R/'PLAN-FREEZE.json'), read(R/'RESULT.json')
    checks, commands = [], []
    def check(name, value):
        checks.append(dict(check=name, passed=bool(value)))
        assert value, name
    for path, expected in plan['pins'].items():
        check('pin:'+path, sha(path) == expected)
    correction = read(R/'PREFLIGHT-PROSE-CORRECTION.json')
    check('correctionpreoutputs', correction['before_any_scientific_processing'] and correction['original_plan_sha256'] == sha(R/'PLAN-FREEZE.json'))
    original = Path(plan['models']['W026_33']['source'])/'include/focus/dynamics.hpp'
    candidate = R/'candidate/include/focus/dynamics.hpp'
    reverse = candidate.read_text()
    for old, new in [('virtualNodes=65', 'virtualNodes=33'), ('double(j)/64.', 'double(j)/32.'),
        ('double(j+1)/64.', 'double(j+1)/32.'), ('(analytic+30.)*64./54.', '(analytic+30.)*32./54.'),
        ('std::size_t(63)', 'std::size_t(31)')]:
        reverse = reverse.replace(old, new)
    check('only6dimensionalsubstitutions', reverse == original.read_text())
    for path in sorted((R/'candidate/include').rglob('*.hpp')):
        other = Path(plan['models']['W026_33']['source'])/'include'/path.relative_to(R/'candidate/include')
        check('non-dynamics:'+path.name, path.name == 'dynamics.hpp' or sha(path) == sha(other))
    rows = [read(path) for path in sorted((R/'cases').glob('*.json'))]
    expected = result['coverage']['kink_cases']+result['coverage']['strong_cases']+result['coverage']['known_cases']
    check('exactrowcoverage', len(rows) == expected)
    check('newmodelcountONE', result['new_model_count'] == plan['new_model_count'] == 1)
    check('originalfuturefailureunchanged', result['original_W026_future_rejection']['verdict'] == 'REJECT_FIXED_COUNTERFACTUAL_BANK' and len(result['original_W026_future_rejection']['stationary_failures']) == 4)
    max_rms = max_recent = max_command = max_identity = 0.
    recent_streams = compared = 0
    authority = {name:{str(j):0 for j in range(5)} for name in plan['models']}
    for row in rows:
        check(row['id']+':preclick', row['paired_preclick_bitexact'])
        for name, model in row['models'].items():
            nodes = plan['models'][name]['nodes']
            stream = model['stream']
            check(row['id']+name+':clipbounds', 0 <= stream['fullstream_clipped_ge_0p99'] <= stream['fullstream_clipped_ge_0p989999'] <= stream['fullstream_channel_samples'])
            for j, window in enumerate([stream['warm_window']]+stream['future_windows']):
                expected_db = 10*math.log10(window['output_sum_squares']/window['input_sum_squares'])
                delta = abs(expected_db-window['output_minus_input_db'])
                max_rms = max(max_rms, delta)
                check(row['id']+name+f':futureRMS{j}', delta <= 2e-14 and window['within_0p1_db'] == (abs(expected_db) <= .1))
                check(row['id']+name+f':windowclips{j}', 0 <= window['clipped_ge_0p99'] <= window['clipped_ge_0p989999'] <= window['channel_samples'])
            for action in stream['clicks']:
                values, stats, bank = action['controls_before'], action['statistics_before'], action['bank_before']
                pd, pw, cross, blend = stats['Pdry'], stats['Pwet'], stats['Cross'], stats['blend']
                dry = 1-blend
                A, bb, C = blend*blend*pw, 2*blend*dry*cross, (dry*dry-1)*pd
                disc = bb*bb-4*A*C
                q = -.5*(bb+math.copysign(math.sqrt(disc), bb))
                amp = ((C/q if q else 0.) if math.copysign(1., bb) > 0 else q/A)
                threshold = values[1]
                if values[5] == 0:
                    makeup = max(0., f32(f32(f32(-threshold)-f32(14.4))/f32(3.05)))
                else:
                    makeup = max(0., f32(f32(f32(-threshold)-f32(2.4))/f32(4.14)))
                if not values[2]:
                    makeup = 0.
                analytic = max(-30., min(24., 20*math.log10(amp)-makeup))
                lo = min(nodes-2, max(0, math.floor((analytic+30)*(nodes-1)/54)))
                powers, loss = bank['clipped_power'], bank['clip_loss']
                check(row['id']+name+':bankdimensions'+str(action['click']), len(powers) == len(loss) == nodes)
                epsilon = 1e-6*max(pd, 1e-30)
                choice, selected, bracket = 1, analytic, None
                if not (loss[lo] <= epsilon and loss[lo+1] <= epsilon):
                    for j in range(nodes-1):
                        if powers[j] <= pd <= powers[j+1] and powers[j+1] > powers[j]:
                            fraction = (pd-powers[j])/(powers[j+1]-powers[j])
                            low, high = [10**((-30+54*k/(nodes-1))/20) for k in [j, j+1]]
                            selected, choice, bracket = max(-30., min(24., 20*math.log10(low+fraction*(high-low)))), 2, j
                            break
                    else:
                        lower = abs(powers[0]-pd) <= abs(powers[-1]-pd)
                        selected, choice = (-30., 3) if lower else (24., 4)
                command_error = abs(f32(selected)-action['controls_after'][3])
                max_command = max(max_command, command_error)
                check(row['id']+name+':branch'+str(action['click']), choice == bank['authority'])
                check(row['id']+name+':command'+str(action['click']), command_error <= 2e-6)
                authority[name][str(choice)] += 1
                commands.append(dict(case=row['id'], model=name, click=action['click'],
                    analytic_gain=amp, analytic_output_db=analytic,
                    adjacent_analytic_nodes=[lo, lo+1], adjacent_analytic_nodes_db=[-30+54*k/(nodes-1) for k in [lo, lo+1]],
                    adjacent_clip_loss=[loss[lo], loss[lo+1]], loss_cutoff=epsilon,
                    authority=choice, first_upward_bracket=bracket,
                    independently_selected_db=selected, stored_float32_db=action['controls_after'][3]))
            for past in model['exact_past']:
                ema = past['exact_past_EMA']
                e = 10*math.log10(ema['raw_output_power']/ema['input_power'])
                max_recent = max(max_recent, abs(e-ema['raw_output_minus_input_db']))
                check(row['id']+name+':recent'+str(past['click']), e == ema['raw_output_minus_input_db'] and ema['within_0p1_db'] == (abs(e) <= .1))
                future = past['original_future_window']
                pi, po = future['input_sum_squares']/future['channel_samples'], future['output_sum_squares']/future['channel_samples']
                identity = 10*math.log10(po/ema['raw_output_power'])-10*math.log10(pi/ema['input_power'])
                identity_error = abs(identity-past['future_minus_recent_db'])
                max_identity = max(max_identity, identity_error)
                check(row['id']+name+':future-recentidentity'+str(past['click']), identity_error <= 4e-14)
                check(row['id']+name+':pastbitparity'+str(past['click']), past['raw_output_uint32_parity'] and past['API_latency_samples'] == 0)
                recent_streams += 1
                compared += past['compared_channel_samples']
    check('recentstreamcoverage', recent_streams == result['coverage']['exact_past_fresh_CAPI_streams'])
    check('bitparitycoverage', compared == result['coverage']['raw_output_compared_channel_samples'])
    if result['conditional']['run']:
        check('conditionalall248hashes', read(R/'NONCLICK-RESULT.json')['all248_bitexact'])
        check('conditionalengineering', all(v['all_pass'] and v['returncode'] == 0 for v in read(R/'ENGINEERING-RESULT.json').values()))
    else:
        check('conditionalcorrectlyskipped', not (R/'nonclick248').exists() and not (R/'ENGINEERING-RESULT.json').exists())
    check('noownedmedia', not any(path.suffix.lower() in ['.npy', '.f64', '.f32', '.wav', '.aif', '.aiff', '.flac', '.mp3'] for path in R.rglob('*') if path.is_file()))
    dump('INDEPENDENT-SCALAR-AUDIT.json', dict(complete=True, all_pass=True,
        created_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(), checks=len(checks), details=checks,
        maximum_future_RMS_reduction_delta_db=max_rms, maximum_recent_reduction_delta_db=max_recent,
        maximum_command_float32_delta_db=max_command, maximum_future_recent_identity_delta_db=max_identity,
        authority_counts=authority, button_command_scalar_derivations=commands,
        independent_standard_library=True, DSP_helpers_imported=False, audio_decoded_or_rendered=False, raw_file_bytes_hashed=True))
    print('AUDIT_PASS', len(checks), flush=True)

if __name__ == '__main__':
    main()
