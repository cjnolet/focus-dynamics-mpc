"""Independent scalar-only audit: stdlib, no DSP/helper imports or audio decoding."""
from pathlib import Path
import hashlib
import json
import math
import struct

R = Path(__file__).resolve().parent
read = lambda p: json.loads(Path(p).read_text())
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
checks = 0

def require(value, context):
    global checks
    checks += 1
    assert value, context

def close(a, b, tolerance=1e-11):
    return abs(a-b) <= tolerance

def f32(value):
    return struct.unpack('f', struct.pack('f', value))[0]

def meter(value):
    error = 10.*math.log10(value['output_ema']/value['input_ema'])
    require(close(error, value['output_minus_input_db']), 'EMA dB')
    require((abs(error) <= .1) == value['within_0p1_db'], 'EMA pass')
    require(value['clipped_ge_0p99'] <= value['clipped_ge_0p989999'] <= value['channel_samples'], 'EMA clips')

def stream(value):
    meter(value['meter'])
    require(value['API_latencies'] == [0] and value['all_FP_scopes_restored'], 'API/FP')
    require(value['all_CAPI_review_bitexact'], 'API bitparity')
    for v in value['future_windows']:
        e = 10.*math.log10(v['output_sum_squares']/v['input_sum_squares'])
        require(close(e, v['output_minus_input_db']), 'future dB')
        require((abs(e) <= .1) == v['within_0p1_db'], 'future pass')
        require(v['clipped_ge_0p99'] <= v['clipped_ge_0p989999'] <= v['channel_samples'], 'future clips')
    for v in value['checkpoints']:
        meter(v['meter'])

def main():
    ap = read(R/'SCALAR-AUDIT-FREEZE.json')
    for p, h in ap['pins'].items():
        require(sha(p) == h, p)
    plan = read(R/'PLAN-FREEZE.json')
    for p, h in plan['pins'].items():
        require(sha(p) == h, p)
    source = Path(plan['model']['source'])/'include/focus/dynamics.hpp'
    w31 = R.parent/'W031-qm-dense-bank-boundary/candidate/include/focus/dynamics.hpp'
    baseline = w31.read_text()
    removed = '''        const double at=(analytic+30.)*64./54.;
        const auto lo=std::min(std::size_t(63),std::size_t(std::max(0.,std::floor(at))));
        const double epsilon=1e-6*std::max(inputPower,1e-30);
        if(virtualClipLoss[lo]<=epsilon && virtualClipLoss[lo+1]<=epsilon) {
            if(authority)*authority=1;return analytic;
        }
'''
    expected = baseline.replace(removed, '').replace(
        '// Authority:1 exact analytic,2 first upward bracket,3 low endpoint,4 high endpoint.',
        '// Authority:2 first upward bracket,3 low endpoint,4 high endpoint; analytic is never selected.')
    require(source.read_text() == expected, 'one exact source deletion/comment')
    for p in w31.parent.glob('*.hpp'):
        if p.name != 'dynamics.hpp':
            require(sha(p) == sha(source.parent/p.name), 'unchanged other header')
    rows = [read(p) for p in sorted((R/'cases').glob('*.json'))]
    counts = {g:sum(r['group'] == g for r in rows) for g in plan['cases']}
    require(counts == dict(history8=8, kink16=16, strong8=8, known40=40), 'complete panels')
    ncommands = npast = samples = 0
    validation_failures = []
    past_failures, e056_past_losses, e056_future_losses, w31_future_losses = [], [], [], []
    for row in rows:
        s = row['candidate']['stream']
        stream(s)
        for i, value in enumerate([s]+row['candidate']['past']):
            if value['meter']['closed_form_max_power_difference'] > 1e-12:
                validation_failures.append(dict(case=row['id'], stream=i,
                    absolute_error=value['meter']['closed_form_max_power_difference']))
        require(row['paired_preclick_bitexact'], 'preclick exact')
        for action in s['clicks']:
            ncommands += 1
            powers = action['bank_before']['clipped_power']
            target = action['statistics_before']['Pdry']
            j = next((k for k in range(64) if powers[k] <= target <= powers[k+1] and powers[k+1] > powers[k]), None)
            if j is None:
                low = abs(powers[0]-target) <= abs(powers[-1]-target)
                command, authority = (-30., 3) if low else (24., 4)
            else:
                fraction = (target-powers[j])/(powers[j+1]-powers[j])
                a, z = [10.**((-30.+54.*k/64.)/20.) for k in [j, j+1]]
                command, authority = 20.*math.log10(a+fraction*(z-a)), 2
            require(f32(command) == action['controls_after'][3], 'independent bank command')
            require(authority == action['bank_before']['authority'], 'bank authority')
            require(authority != 1, 'never analytic')
            require(action['only_Output_changed'] and action['return_matches_stored'] and action['selected_output_finite_legal'], 'mutation legality')
        for j, past in enumerate(row['candidate']['past']):
            npast += 1
            samples += past['parity_channel_samples']
            stream(past)
            require(past['constant_output_db'] == s['clicks'][j]['controls_after'][3], 'constant actual selected Output')
            require(past['stop_frame'] == s['clicks'][j]['frame'], 'exact stop')
            error = past['meter']['output_minus_input_db']
            if abs(error) > .1:
                past_failures.append([row['id'], j+1, error])
            if row['group'] == 'history8' and row['E056']['past'][j]['meter']['within_0p1_db'] and abs(error) > .1:
                e056_past_losses.append([row['id'], j+1, error])
        if row['group'] == 'history8':
            for j in [0, 2]:
                new = s['future_windows'][j]
                if row['E056']['stream']['future_windows'][j]['within_0p1_db'] and not new['within_0p1_db']:
                    e056_future_losses.append([row['id'], j+1])
                if row['W031']['stream']['future_windows'][j]['within_0p1_db'] and not new['within_0p1_db']:
                    w31_future_losses.append([row['id'], j+1])
    result = read(R/'RESULT.json')
    require(ncommands == 216, '216 commands')
    require(npast == 96 and samples == 88704000, '96 past streams/independent parity samples')
    require(not past_failures and not e056_past_losses and not e056_future_losses, 'past/no E056loss')
    require(len(w31_future_losses) == 2, 'retain two W031 future losses')
    require(result['engineering']['compared_channel_samples'] == samples, 'reported parity samples')
    require(result['true_acceptance'] is False and result['source_promotion'] is False, 'no worker acceptance')
    require(len(validation_failures) == 16, 'retain16 frozen closedform validator flags')
    require(not result['engineering']['all_raw_closedform_power_errors_le1e12'], 'retain failedengineeringgate')
    require(not result['development_eligible'] and not result['conditional']['run'], 'no failedgate waiver')
    output = dict(all_pass=True, checks=checks, scalar_only=True, DSP_or_runner_imports=0,
        audio_decodes_or_renders=0, commands=ncommands, actual_past_streams=npast,
        compared_CAPI_review_channel_samples=samples, fixed_past_failures=past_failures,
        E056_past_pass_losses=e056_past_losses, E056_future_first_third_pass_losses=e056_future_losses,
        W031_future_first_third_pass_losses=w31_future_losses,
        frozen_closedform_validation_failures=validation_failures,
        no_gate_waiver_and_conditional_not_run=True,
        source_scope_exact=True, all_source_and_scientific_pins_unchanged=True)
    with (R/'INDEPENDENT-SCALAR-AUDIT.json').open('x') as f:
        f.write(json.dumps(output, indent=2, allow_nan=False)+'\n')
    print(json.dumps(output, allow_nan=False))

if __name__ == '__main__':
    main()
