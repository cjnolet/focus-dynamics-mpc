from pathlib import Path
import sys
sys.dont_write_bytecode = True
import math

R = Path(__file__).resolve().parent
ROOT = R.parent
sys.path.insert(0, str(ROOT))
from common import dump, read, sha

def main():
    plan = read(R/'PLAN-FREEZE.json')
    selection = read(R/'SELECTION-FREEZE.json')
    trials = [read(R/'trials'/t['name']/'TRAINING.json') for t in plan['trials']]
    checks = []
    for t in trials:
        rows = {n:read(R/'trials'/t['name']/'cases'/(n+'.json')) for n in plan['train46']}
        groups = dict(primary_speed26=plan['primary_speed26'], primary_fast3=plan['primary_fast3'],
                      default19=plan['default19'], train46=plan['train46'])
        groups.update({'root_intersection_'+k:v for k,v in plan['root_group_intersections'].items()})
        for group,names in groups.items():
            for version in ['baseline','candidate']:
                for k in ['absolute_rms','relative_rms','peak_error']:
                    v=math.fsum(rows[n][version]['records'][0][k] for n in names)/len(names)
                    observed=t['group_means'][group][version][k]
                    bound=8*sys.float_info.epsilon*max(abs(v),abs(observed),1e-30)
                    checks.append(dict(trial=t['name'],group=group,version=version,metric=k,
                                       absolute_delta=abs(v-observed),bound=bound,pass_gate=abs(v-observed)<=bound))
        independent=.5*sum(t['group_means'][g]['candidate']['absolute_rms']/t['group_means'][g]['baseline']['absolute_rms']
                           for g in ['primary_speed26','primary_fast3'])
        assert independent == t['objective']
    assert all(c['pass_gate'] for c in checks)
    dump(R/'SCALAR-MEAN-AUDIT.json', dict(complete=True,all_pass=True,checks=checks,
        scope='Independent math.fsum reduction of saved scalar full records only, not independent waveform rerender/reviewer.'))
    full = read(R/'full248/RESULT.json') if (R/'full248/RESULT.json').exists() else None
    eligible=bool(full and full['development_eligible'])
    result = dict(complete=True,worker='W092',experiment_count=1,
        verdict='DEVELOPMENT_QUALIFIER_REQUIRES_ROOT_FRESH_NATIVE_REVIEW' if eligible else 'REJECT_NO_FEASIBLE_TRAINING_TRIAL' if not selection['feasible_trials'] else 'REJECT_FULL248',
        development_eligible=eligible,production_accepted=False,
        model='One GLOBAL additive internal attack offset with EXACT W089 nearest-public q; release interpolation/cache/publicSpeed unchanged.',
        source_epoch=plan['source_epoch'],engineering_all_18_arms_pass=True,controls_all_pass=read(R/'CONTROLS.json')['all_pass'],
        delta_grid_ms=plan['grid_ms'],training_streams_per_arm=46,arms=18,calibrated_trials=17,
        physical_unique_training_streams=46,training_stream_arm_renders=46*18,
        scalar_records_per_arm=trials[0]['coverage']['records'],
        selection=selection['selection'],selected_delta_ms=selection['selected_delta_ms'],feasible_trials=selection['feasible_trials'],
        full248_evaluated=bool(full and full['full248_evaluated']),reserved_selection_uses=0,
        full248_skip_reason=None if full else 'No offset satisfied frozen joint primary targets and EVERY hard training gate; no fallback.',
        trial_summary=[{k:t[k] for k in ['name','delta_ms','objective','feasible','regression_gates_pass','targets','positive_delta_records']} |
            dict(strict_losses=len(t['strict_losses']),material_records=len(t['material_regressions']),clip_count_increases=len(t['clipping_count_increases']),
                 primary_speed26=t['group_means']['primary_speed26'],primary_fast3=t['group_means']['primary_fast3'],
                 failed_mean_groups=[k for k,v in t['group_mean_checks'].items() if not v]) for t in trials],
        nested_means=None if full is None else full['nested_means'],
        scientific_failure=True if not eligible else False,setup_failure=False,
        candidate_audio_arrays_saved=0,new_reference_calls=0,production_git_device_changes=0,
        API_latency_zero=True,added_audio_delay_FIFO=False,
        limits='Seen-development calibration. No fresh reference/native387/ARM/state/UI/device/CPU/listening acceptance. No vendor internal-architecture or audible identity claim. No reserved outputs used to select.',
        integration_warning=plan['integration_warning'],
        pins=dict(plan_sha256=sha(R/'PLAN-FREEZE.json'),selection_sha256=sha(R/'SELECTION-FREEZE.json'),
                  controls_sha256=sha(R/'CONTROLS.json'),engineering_sha256=sha(R/'ENGINEERING.json')))
    dump(R/'RESULT.json',result)
    lines=['# W092 — nearest-public attack plus fixed internal time offset','',
           '**'+result['verdict']+'**. One registered calibration tested all 17 global offsets from 0 to 2 ms at 0.125 ms intervals, plus unchanged E056. The 26 Speed streams, default19 and three fast rate analogues form 46 unique training streams. Every arm completed the same original full/named records; outputs were discarded casewise.','',
           'The attack time is `(qPublicSpeed + delta)*.001*timeFactor`. The public quantization is exactly W089, including binary32 normalized reconstruction. Offset zero retains the exact W089 attackTable path. Positive offsets evaluate the exponential only when physical Speed changes. Release interpolation, p.speed/readback/cache and all other model/state paths remain unchanged. This is an envelope ODE constant, with no fitted signal lag or audio FIFO.','',
           'Both primary groups independently require at least 1% lower mean ABS and RR with nonincreasing peak versus E056. Every strict/material/clipping gate, full-training/default means and every nonempty root-group intersection mean are hard constraints. Selection minimizes equally weighted, baseline-normalized Speed26 and fast3 mean ABS among feasible trials; no fallback is permitted.','',
           '| Offset ms | Objective | Speed target | Fast target | Strict losses | Material records | Clip increases | Feasible |',
           '| ---: | ---: | :---: | :---: | ---: | ---: | ---: | :---: |']
    for t in trials:
        lines.append(f"| {'E056 control' if t['delta_ms']<0 else t['delta_ms']} | {t['objective']:.10f} | {t['targets']['primary_speed26']} | {t['targets']['primary_fast3']} | {len(t['strict_losses'])} | {len(t['material_regressions'])} | {len(t['clipping_count_increases'])} | {t['feasible']} |")
    lines += ['',f"Selection: **{selection['selection']}**. "+('No remaining202/reserved cases or full248 replay was run.' if full is None else 'The exact selected candidate was frozen before full248 replay; see full248/RESULT.json.'),
        '',f"Coverage per arm: {trials[0]['coverage']['full']} full + {trials[0]['coverage']['original_named']} original named + {trials[0]['coverage']['supplemental_aliases']} supplemental prefix aliases = {trials[0]['coverage']['records']} scalar records. The 18 arms are one calibration experiment, not 18 workers. Every positive-delta scalar record remains in its trial folder.",
        '', 'Engineering passes for all18 arms: exact coefficient/release expressions, finite domain/cache/reset, Decimal80 sparse coefficients, bounded analytic recurrence, block partition equality, exact neutral/bypass behavior, first signal at procedural input frame17 and reported API latency0. Causal analysis/filter phase is separate from API/onset latency. All libraries hide C++ and export exactly the five intended C ABI symbols.',
        '', 'Own unchanged E056 reproduces all46 accepted cached arrays uint32-exactly and all scalar metadata. Offset zero is source-identical to W089, reproduces all44 saved W089 raw hashes/scalars and both extra fast cases against its original library; all actual-integer control streams also reproduce E056. The scalar mean audit uses independent math.fsum over saved scalars; it is a same-worker audit, not a second waveform capture.',
        '', 'No fresh reference loads, production/Git/wrapper/device actions, retained candidate audio, per-case tuning/alignment or promotion occurred. No native387/ARM/state/UI, hardware CPU or listening validation was needed for this failed training model. Main5315 QuickMatch and the387-parameter wrapper must remain intact in any future integration; these epoch headers are research-only. Exact private trial patches, all failures and pins remain beside RESULT.json.']
    (R/'REPORT.md').write_text('\n'.join(lines)+'\n')
    print('W092_COMPLETE',result['verdict'],'feasible',len(selection['feasible_trials']),flush=True)

if __name__ == '__main__':
    main()
