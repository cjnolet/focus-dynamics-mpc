"""Focus-specific finite VST3 streams; run each compared bundle in a separate process."""
import argparse
import hashlib
import json
from pathlib import Path
import sys
import numpy as np
from dsp_lab.hosts import load_plugin
from dsp_lab.signals import time_axis,tone,stereo,normal_noise
from dsp_lab.provenance import sha256
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from core_host import DEFAULTS
from vst3_controls import set_controls_precisely

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--plugin',type=Path,required=True)
    parser.add_argument('--report',type=Path,required=True)
    args=parser.parse_args();rows=[]
    binary=args.plugin/'Contents/MacOS/Focus DX'
    for rate in [44100,48000,96000]:
        for profile in range(3):
            plugin=load_plugin(args.plugin.resolve())
            frames=128*64;time=time_axis(rate,frames)
            signal=stereo(tone(time,179,.29)+normal_noise(.05,frames,seed=20+profile),
                          tone(time,2771,.23)+normal_noise(.05,frames,seed=50+profile))
            digest=hashlib.sha256();issues=[];peak=0.
            for phase in range(6):
                controls=dict(DEFAULTS)
                if profile:
                    controls.update(threshold=-36.,auto_gain='Manual ',speed=[1.,10.,400.][phase%3],
                        priority=(-18.,0.,18.)[phase%3],tilt=(-12.,0.,12.)[(phase+1)%3],
                        priority_freq=(50.,1000.,14000.)[phase%3],
                        priority_type=('Bell ','Lo-Shelf ','Hi-Shelf ')[phase%3],
                        mix=37. if phase==3 else 100.,bypass=phase==4)
                back=set_controls_precisely(plugin,controls);issues.extend(back['issues'])
                source=np.zeros_like(signal) if phase in [0,2,5] else signal
                for at in range(0,frames,128):
                    out=plugin.process(source[at:at+128].T,rate,buffer_size=128,reset=False)
                    if out.shape!=(2,128) or not np.isfinite(out).all():
                        raise ValueError('invalid Focus VST3 output')
                    digest.update(np.asarray(out,dtype='<f4').tobytes())
                    peak=max(peak,float(np.max(np.abs(out))))
            rows.append({'rate':rate,'profile':profile,'output_sha256':digest.hexdigest(),
                         'frames':frames*6,'peak':peak,'readback_issues':issues})
    result={'plugin_binary_sha256':sha256(binary),'scope':'actual owned VST3, procedural audio, fixed 128-frame reset=False calls, fresh instance per case','audio_files_written':False,'cases':rows}
    args.report.parent.mkdir(parents=True,exist_ok=True);args.report.write_text(json.dumps(result,indent=2)+'\n')
    print('Focus VST3 cases:',len(rows),'finite; readback issues:',sum(len(r['readback_issues'])for r in rows))
if __name__=='__main__':main()
