"""Metadata-only W073 event classification; never opens sample arrays or libraries."""
from pathlib import Path
import ast
import collections
import datetime
import hashlib
import json
import shutil
import sys

sys.dont_write_bytecode = True
R = Path(__file__).resolve().parent
C = R.parent
P = C / "W073-priority-curve-smoothing"
M = C.parent
SOURCE = Path("PRIVATE-WORKTREES/idx-workers100e/focus-dynamics-mpc")
DISCRETE = {"priority_type", "priority_on_off"}
CONTINUOUS = {"priority", "tilt", "priority_freq"}
WITNESS = "unseen-06-near-unity-fractional-priority-r48000"


def read(p):
    return json.loads(Path(p).read_text())


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def dump(p, value):
    with Path(p).open("x") as stream:
        stream.write(json.dumps(value, indent=2, allow_nan=False) + "\n")


def freeze():
    baseline = read(C / "BASELINE.json")
    for p, h in baseline["source_pins"].items():
        assert sha(p) == h, p
    paths = [Path(__file__), C / "BASELINE.json", C / "common.py", C / "SCORER.py",
             C / "CHARTER.md", C / "DISPATCH-NOTES.md",
             P / "REPORT.md", P / "RESULT.json", P / "PLAN-FREEZE.json",
             P / "candidate.patch", P / "NOVELTY.json",
             P / "candidate/include/focus/dynamics.hpp",
             M / "parallel10/03-curve-smoothing/RESULT.md",
             M / "parallel10/03-curve-smoothing/prepare_experiment.py",
             SOURCE / "mpc/plugins/FOCUS Dynamics/src/FOCUSDynamics.cpp"]
    assert all(p.is_file() for p in paths)
    paths += [Path(p) for p in baseline["source_pins"]]
    previous = read(P / "RESULT.json")
    failed_names = list(dict.fromkeys(row["case"]
                        for key in ["strict_losses", "material_regressions"]
                        for row in previous[key]))
    paths += [P / "science/cases" / (name + ".json") for name in failed_names]
    ast.parse(Path(__file__).read_text())
    json.dumps({"finite": 0.0, "nullable": None}, allow_nan=False)
    dump(R / "PLAN-FREEZE.json", {
        "complete": True, "worker": "W076", "experiment_count": 1,
        "created_utc": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        "baseline_commit": baseline["main_commit"],
        "study_type": "metadata_classification_and_deterministic_redundancy_proof",
        "prior_results_seen_before_plan": True,
        "hypothesis": "Immediate discrete Priority mode changes might repair W073 regressions while retaining its continuous-knob transport.",
        "proposed_fixed_hybrid": {
            "target": "Unchanged original normalized float amplitude C_b from W073.",
            "snap": "On first actual curve OR sanitized priority_type/priority_on_off change: u_b=v_b=double(C_b), curveAmplitude_b=C_b before samples.",
            "continuous": "Otherwise retain W073: c=1-exp(-1/(sr*.010)); u+=(double(C)-u)*c; v+=(UPDATED_u-v)*c; amplitude=float(v) each sample before unchanged gain law.",
            "scope": "Same W073 two poles for Priority/Tilt/frequency changes. No case IDs, amplitude gates, parameter fit, reset/priming, audioFIFO or source promotion.",
            "alternatives": 0
        },
        "stop_rule": "If any W073 strict loss is on a whole stream with no post-initial discrete events, the proposed hybrid is identical on that stream and cannot retain strict passes. Classify every prior failure and stop without candidate build/audio evaluation.",
        "classification": "Use ORIGINAL controls and original bounds/windows, verify process_controls equality for failing cases. List changed keys, active event at window start and every event inside each window. Cold windows that overlap an event are identified explicitly; window labels alone never assign event type or causality.",
        "conditional_audio_protocol": "Only if distinction survives metadata: ONE hybrid, same W073 default19+five guards panel24, 3 Priority targets >=1% ABS/RR improvement and peak nonincrease; every strict/material/clip/means gate unchanged; all248 conditional. No fallback.",
        "engineering_if_built": "Minimal discrete snap/continuous ramp/reset/block/domain/onset/API0 with prospective numeric budgets would be separately frozen before new candidate outputs. Not run if metadata stop rule holds.",
        "budget": {"max_jobs": 2, "min_free_bytes": 4 * 1024**3, "audio_files": 0, "reference_calls": 0},
        "pins": {str(p): sha(p) for p in paths}
    })


def events(case):
    assert case["controls_mode"] == "original_canonical_physical_requests"
    assert case["controls"] == case["process_controls"]
    out = []
    for i in range(1, len(case["controls"])):
        before, after = case["controls"][i-1:i+1]
        changes = {k: {"before": before[k], "after": after[k]}
                   for k in after if before[k] != after[k]}
        keys = set(changes)
        discrete = bool(keys & DISCRETE)
        kind = ("discrete_with_joint_continuous_or_other" if discrete and keys - DISCRETE
                else "discrete_only" if discrete
                else "continuous_priority_only" if keys == {"priority"}
                else "continuous_curve_only" if keys and keys <= CONTINUOUS
                else "other_or_joint_without_discrete")
        out.append({"control_index": i, "frame": case["bounds"][i],
                    "classification": kind, "changes": changes,
                    "hybrid_snap_trigger": discrete})
    return out


def analyze():
    assert shutil.disk_usage(R).free >= 4 * 1024**3
    plan = read(R / "PLAN-FREEZE.json")
    for p, h in plan["pins"].items():
        assert sha(p) == h, p
    baseline = read(C / "BASELINE.json")
    cases = {c["name"]: c for c in baseline["cases"]}
    old = read(P / "RESULT.json")
    assert len(old["strict_losses"]) == 4 and len(old["material_regressions"]) == 24
    names = list(dict.fromkeys(row["case"] for k in ["strict_losses", "material_regressions"]
                               for row in old[k]))
    history = {n: events(cases[n]) for n in names}
    # Recheck prior failure metrics against original baseline and per-case scalar
    # results. No sample arrays are read or regenerated.
    for key in ["strict_losses", "material_regressions"]:
        for row in old[key]:
            c = cases[row["case"]]
            saved = read(P / "science/cases" / (row["case"] + ".json"))
            for version, origin in [("baseline", c["baseline"]),
                                    ("candidate", saved["candidate"])]:
                record = origin["records"][row["record"]]
                assert row[version] == {k: record[k] for k in row[version]}
                assert row["window"] == {k: record[k] for k in row["window"]}
    classified = {}
    for key in ["strict_losses", "material_regressions"]:
        rows = []
        for row in old[key]:
            a, z = row["window"]["bounds"]
            active = [e for e in history[row["case"]] if e["frame"] <= a]
            inside = [e for e in history[row["case"]] if a <= e["frame"] < z]
            relevant = inside or active[-1:]
            assert relevant
            mode = ("discrete_or_joint_event" if any(e["hybrid_snap_trigger"] for e in relevant)
                    else "continuous_priority_only" if all(e["classification"] == "continuous_priority_only" for e in relevant)
                    else "other")
            rows.append(row | {
                "original_event_classification": mode,
                "active_change_at_window_start": active[-1] if active else None,
                "changes_inside_window": inside,
                "cold_window_overlaps_later_event": a == 0 and bool(inside),
                "window_classification_is_not_causal_isolation": True
            })
        classified[key] = rows
    witness = cases[WITNESS]
    trace = history[WITNESS]
    assert all(not e["hybrid_snap_trigger"] for e in trace)
    assert all(set(e["changes"]) == {"priority"} for e in trace)
    assert all(p["priority_type"] == "Bell " and p["priority_on_off"] == "On "
               for p in witness["controls"])
    assert all(z["case"] == WITNESS for z in old["strict_losses"])
    source = (P / "candidate/include/focus/dynamics.hpp").read_text()
    for fragment in ["const bool firstCurve=!curveValid;", "if(firstCurve)for(std::size_t b=0;b<bands;++b)",
                     "curveStage1[b]=curveStage2[b]=double(curveTarget[b]);",
                     "curveStage1[b]+=(double(curveTarget[b])-curveStage1[b])*curveSmoothing;",
                     "curveStage2[b]+=(curveStage1[b]-curveStage2[b])*curveSmoothing;",
                     "curveAmplitude[b]=float(curveStage2[b]);"]:
        assert source.count(fragment) == 1, fragment
    counts = {k: dict(collections.Counter(z["original_event_classification"] for z in v))
              for k, v in classified.items()}
    unique = {(z["case"], z["record"]) for rows in classified.values() for z in rows}
    diagnostic = {
        "complete": True, "original_controls_match_process_controls": True,
        "classification_counts": counts, "unique_failed_records": len(unique),
        "case_event_histories": history, **classified,
        "redundancy_proof": {
            "witness_case": WITNESS, "post_initial_events": len(trace),
            "post_initial_discrete_events": 0, "hybrid_and_W073_first_target_snap_identical": True,
            "hybrid_and_W073_every_subsequent_branch_and_recurrence_identical": True,
            "proof": "Initial target, coefficient and state equal. At every later control boundary type/enable are unchanged, so no new snap branch is taken. By induction both pole states, active float amplitude, unchanged DSP states and all output samples remain equal at every sample. No new render is needed to infer the already measured four strict losses.",
            "predicted_strict_loss_count_on_witness": 4,
            "prediction_scope": "Exact for proposed branch-only source change under identical operation order; no new waveform measurement or vendor architecture claim."
        }
    }
    dump(R / "FAILURE-CLASSIFICATION.json", diagnostic)
    dump(R / "RESULT.json", {
        "complete": True, "worker": "W076", "experiment_count": 1,
        "scientific_verdict": "REJECT_HYBRID_BY_ORIGINAL_EVENT_CLASSIFICATION",
        "development_eligible": False, "true_acceptance": False,
        "setup_failure": False, "metadata_stop_rule_triggered": True,
        "coverage": {"prior_panel_full_streams": 24, "prior_strict_losses_classified": 4,
                     "prior_material_records_classified": 24, "unique_failed_records": len(unique),
                     "failure_cases_classified": len(names), "new_candidate_streams": 0},
        "classification_counts": counts,
        "decisive_witness": diagnostic["redundancy_proof"],
        "new_candidate_compiled": False, "candidate_patch_created": False,
        "full248_evaluated": False, "partial_audio_coverage": True,
        "new_audio_files": 0, "new_reference_calls": 0,
        "source_or_git_or_device_changes": 0,
        "engineering_tests": "Not applicable: no candidate constructed after the required metadata precheck refuted eligibility.",
        "skipped": "Hybrid rendering, panel24, full248, native387/ARM/state/UI/CPU/fresh checks intentionally skipped; existing four strict failures provably persist.",
        "limits": "Original-event metadata/source induction diagnoses this fixed hybrid only. Discrete snapping might change other records, but cannot make it eligible. No claim about waveform identity to IDX, audibility, hardware performance or measured latency. Original W073 engineering/results remain unchanged."
    })
    print(json.dumps({"verdict": "REJECT_HYBRID_BY_ORIGINAL_EVENT_CLASSIFICATION",
                      "counts": counts, "unique_failed_records": len(unique)}, allow_nan=False))


if __name__ == "__main__":
    assert len(sys.argv) == 2 and sys.argv[1] in {"freeze", "analyze"}
    freeze() if sys.argv[1] == "freeze" else analyze()
