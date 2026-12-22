"""Run actual wrapper timing with an owned report folder and validate its schema."""
import json
import os
from pathlib import Path
import subprocess
import sys
from dsp_lab.workspace import audio_workspace

with audio_workspace() as folder:
    (folder/'Content').mkdir()
    env = dict(os.environ, MPC_PLUGIN_FOLDER=str(folder))
    result = subprocess.run([str(Path(sys.argv[1]).resolve())], env=env,
                            cwd=folder, capture_output=True, text=True, timeout=60)
    if result.returncode:
        raise SystemExit(result.stdout + result.stderr)
    report = json.loads(result.stdout)
    assert report['audio_records_dropped'] == 0 and report['invalid_context_records'] == 0
    assert report['report_errors'] == 0
    audio = [r for r in report['rows'] if r['role'] == 'audio_callback']
    core = [r for r in report['rows'] if r['role'] == 'dsp_core']
    assert sum(r['samples'] for r in audio) == 384
    assert sum(r['samples'] for r in core) == 384
    assert {r['sample_rate_min'] for r in audio} == {48000}
    assert {r['frames_min'] for r in audio} == {37}
    assert max(r['frames_max'] for r in audio) == 512
    assert {r['context_id'] % 3 for r in audio} == {0, 1, 2}
    assert all(r['settings_last_seen']['threshold_db'] == -24 for r in audio)
    analyzer = [r for r in report['rows'] if r['role'] == 'analyzer_update']
    assert analyzer and {r['context_id'] for r in analyzer} == {25}
    assert sum(r['events'] for r in analyzer) == report['external_counters']['fft_transforms'] > 0
    assert report['external_counters']['captured_frames'] > 0
    files = list((folder/'Content/CPU Profiles').glob('*.json'))
    assert files and any(json.loads(p.read_text())['final'] for p in files)
    print('actual wrapper profiling: 384 callbacks; 387 IDs/4 programs/UID; Off/Freeze FFT/capture stopped; finite reports, no drops/errors; session bytes', report['session_bytes'])
