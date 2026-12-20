import json,hashlib,argparse
from pathlib import Path
import numpy as np
from scipy.io import wavfile
from dsp_lab.hosts import load_plugin
from compare import DEFAULTS
from verify_reference import SHELL, COMPONENT


def main():
    parser=argparse.ArgumentParser(description='Capture fresh-instance IDX steady Priority/Tilt and neutral threshold grids; reference WAVs stay local.')
    parser.add_argument('--root',type=Path,required=True)
    parser.add_argument('--rate',type=int,choices=[44100,48000,96000],default=48000)
    parser.add_argument('--plugin',default=SHELL)
    parser.add_argument('--component',default=COMPONENT)
    args=parser.parse_args()
    ROOT=args.root;ROOT.mkdir(parents=True,exist_ok=False)
    RATE=args.rate;FREQS=[40,60,90,135,200,300,450,670,1000,1500,2200,3300,4900,7300,11000,16000]
    LEVELS=[-18,-6];PAD=RATE//2;GAP=RATE//4;DWELL=RATE
    base=DEFAULTS|{'threshold':-24.,'auto_gain':'Manual ','priority_on_off':'Off ','knee':'Hard '}
    cases={'neutral':base}
    for mode,shape in [('bell','Bell '),('low','Lo-Shelf ')]:
     for gain in [-12.,-6.,6.,12.]:cases[f'{mode}_{gain:g}']=base|{'priority_on_off':'On ','priority_type':shape,'priority':gain}
    for gain in [-12.,-6.,6.,12.]:cases[f'tilt_{gain:g}']=base|{'tilt':gain}
    for threshold in [-48.,-42.,-36.,-30.,-18.,-12.]:cases[f'neutral_t{threshold:g}']=base|{'threshold':threshold}
    segments=[];grid=[];t=np.arange(DWELL)/RATE;cursor=0
    for level in LEVELS:
     for f in FREQS:
      grid.append(np.zeros((GAP,2),np.float32));cursor+=GAP
      x=np.stack([10**(level/20)*np.sin(2*np.pi*f*t)]*2,axis=1).astype(np.float32)
      grid.append(x);segments.append({'frequency':f,'peak_db':level,'start':cursor,'end':cursor+DWELL,'fit_start':cursor+int(.6*RATE),'fit_end':cursor+DWELL});cursor+=DWELL
    x=np.concatenate(grid);wavfile.write(ROOT/'input.wav',RATE,x)
    def h(p):return hashlib.sha256(p.read_bytes()).hexdigest()
    def render(p,x):
     fx=load_plugin(args.plugin,plugin_name=args.component)
     readbacks={}
     for k,v in p.items():
      setattr(fx,k,v);a=getattr(fx,k)
      if isinstance(v,(int,float)) and not isinstance(v,bool):assert abs(float(a)-v)<.05,(k,v,a);a=float(a)
      else:assert a==v,(k,v,a);a=bool(a) if isinstance(v,bool) else str(a)
      readbacks[k]=a
     y=fx(np.concatenate([np.zeros((PAD,2),np.float32),x]).T,RATE,reset=True).T[PAD:].astype(np.float32)
     assert y.shape==x.shape and np.isfinite(y).all()
     return y,readbacks,fx.reported_latency_samples
    manifest={'complete':False,'capture_script_sha256':h(Path(__file__)),'sample_rate':RATE,'plugin':args.plugin,'component':args.component,'fresh_instance_per_grid':True,'silent_pre_roll_samples':PAD,'gap_samples':GAP,'dwell_samples':DWELL,'fit_samples_per_tone':int(.4*RATE),'segments':segments,'input_sha256':h(ROOT/'input.wav'),'captures':[],'spot_checks':[]}
    for name,p in cases.items():
     y,readbacks,latency=render(p,x);dst=ROOT/(name+'.wav');wavfile.write(dst,RATE,y)
     manifest['captures'].append({'name':name,'settings':p,'readback':readbacks,'reported_latency_samples':latency,'reference_sha256':h(dst)})
     print('Captured',name,flush=True);(ROOT/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
    # Fresh isolated tones check whether previous segments contaminate the fitted tail.
    for name,f,level in [('neutral',40,-18),('neutral',16000,-6),('low_-12',60,-6),('low_12',300,-18),('bell_12',1000,-6),('tilt_-12',40,-6)]:
     seg=next(s for s in segments if s['frequency']==f and s['peak_db']==level);isolated=x[seg['start']:seg['end']]
     y,readbacks,latency=render(cases[name],isolated);grid_y=wavfile.read(ROOT/(name+'.wav'))[1][seg['fit_start']:seg['fit_end']];tail=y[int(.6*RATE):]
     error=float(np.sqrt(np.mean((grid_y-tail).astype(float)**2))/max(np.sqrt(np.mean(tail.astype(float)**2)),1e-15))
     dst=ROOT/f'spot_{name}_{f}_{level}.wav';wavfile.write(dst,RATE,y)
     manifest['spot_checks'].append({'setting':name,'frequency':f,'peak_db':level,'fresh_isolated_reference_sha256':h(dst),'tail_relative_rms_vs_grid':error,'maximum_absolute_error':float(np.max(np.abs(grid_y-tail)))})
     print('Fresh isolated check',name,f,level,error,flush=True)
    manifest['complete']=True;(ROOT/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')


if __name__ == '__main__':
    main()
