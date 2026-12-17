import json,hashlib,argparse
from pathlib import Path
import numpy as np
from scipy.io import wavfile
from compare import candidate


def main():
    parser=argparse.ArgumentParser(description='Analyze steady IDX grid tails with matched silent pre-roll and input/reference/source hashes.')
    parser.add_argument('--root',type=Path,required=True)
    parser.add_argument('--exe',type=Path,required=True)
    parser.add_argument('--report',type=Path,required=True)
    parser.add_argument('--source-root',type=Path,default=Path(__file__).resolve().parents[1])
    args=parser.parse_args()
    root=args.root;m=json.loads((root/'manifest.json').read_text());assert m['complete'];rate,x=wavfile.read(root/'input.wav');assert hashlib.sha256((root/'input.wav').read_bytes()).hexdigest()==m['input_sha256'];rows=[]
    assert rate==m['sample_rate'] and x.dtype==np.float32 and x.ndim==2 and x.shape[1]==2 and np.isfinite(x).all()
    renderer_sha256=hashlib.sha256(args.exe.read_bytes()).hexdigest()
    source_sha256={str(p.relative_to(args.source_root)):hashlib.sha256(p.read_bytes()).hexdigest() for p in (args.source_root/'include/focus').glob('*.hpp')}
    assert source_sha256, 'No DSP headers found under --source-root'
    def gain(y,s):
     a,b=s['fit_start'],s['fit_end'];t=np.arange(b-a)/rate;basis=np.exp(-2j*np.pi*s['frequency']*t);transfer=(y[a:b,0].astype(float)@basis)/(x[a:b,0].astype(float)@basis)
     return float(20*np.log10(abs(transfer))),float(np.angle(transfer,deg=True))
    for c in m['captures']:
     p=root/(c['name']+'.wav');assert hashlib.sha256(p.read_bytes()).hexdigest()==c['reference_sha256'];ref_rate,ref=wavfile.read(p);assert ref_rate==rate and ref.shape==x.shape and np.isfinite(ref).all()
     y=candidate(args.exe,x,c['settings'],sample_rate=rate,pre_roll_samples=m['silent_pre_roll_samples'])
     for s in m['segments']:
      rg,rp=gain(ref,s);fg,fp=gain(y,s);rows.append({'setting':c['name'],'controls':c['settings'],'frequency':s['frequency'],'peak_db':s['peak_db'],'reference_gain_db':rg,'reference_phase_degrees':rp,'focus_gain_db':fg,'focus_phase_degrees':fp})
     print('Analyzed',c['name'],flush=True)
    args.report.parent.mkdir(parents=True,exist_ok=True)
    assert hashlib.sha256(args.exe.read_bytes()).hexdigest()==renderer_sha256
    assert {str(p.relative_to(args.source_root)):hashlib.sha256(p.read_bytes()).hexdigest() for p in (args.source_root/'include/focus').glob('*.hpp')}==source_sha256
    args.report.write_text(json.dumps({'source_sha256':source_sha256,'renderer_sha256':renderer_sha256,'candidate_silent_pre_roll_samples':m['silent_pre_roll_samples'],'reference_manifest':m,'analysis_script_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),'reference_manifest_sha256':hashlib.sha256((root/'manifest.json').read_bytes()).hexdigest(),'rows':rows},indent=2)+'\n')


if __name__ == '__main__':
    main()
