"""Render licensed reference and compiled candidate; fit on deterministic probes."""
import argparse, json, itertools, subprocess, sys
from pathlib import Path
import numpy as np
from scipy.io import wavfile
from scipy.optimize import least_squares
from scipy.signal import stft
SR=48000

def generate(root):
    root.mkdir(parents=True,exist_ok=True)
    t=np.arange(3*SR)/SR
    rng=np.random.default_rng(42)
    probes={}
    for f,db in itertools.product([60,250,1000,4000,10000],[-30,-12,-3]):
        probes[f'tone_{f}_{db}']=10**(db/20)*np.sin(2*np.pi*f*t)
    for f in [80,500,3000]:
        probes[f'step_{f}']=np.sin(2*np.pi*f*t)*np.where((t>.5)&(t<1.5),.7,.03)
    probes['multitone']=sum(.12*np.sin(2*np.pi*f*t) for f in [60,240,1000,4000,10000])
    probes['noise']=rng.normal(0,.08,len(t))
    probes['burst']=rng.normal(0,.15,len(t))*(np.mod(t,.5)<.08)
    for name,x in probes.items():
        wavfile.write(root/(name+'.wav'),SR,np.stack([x,x],axis=1).astype('float32'))
    wavfile.write(root/'stereo.wav',SR,np.stack([probes['step_80'],probes['step_3000']],axis=1).astype('float32'))

def discover():
    """Locate plugin bundles without loading arbitrary plugins or needing pedalboard."""
    roots = [Path('/Library/Audio/Plug-Ins'), Path.home()/'Library/Audio/Plug-Ins',
             Path('/usr/lib/vst3'), Path.home()/'.vst3']
    found = sorted({str(p) for root in roots if root.exists()
                    for pattern in ('**/*WaveShell*.vst3', '**/*IDX*.vst3',
                                    '**/*WaveShell*.component', '**/*IDX*.component')
                    for p in root.glob(pattern)})
    print(json.dumps({'reference_candidates': found,
                      'next': 'Use list --reference PATH; a Waves shell may require --plugin-name.'}, indent=2))
    if not found:
        raise SystemExit('No Waves/IDX bundles found in standard locations. Supply --reference explicitly.')

def read(path):
    sr,x=wavfile.read(path)
    if sr!=SR or x.dtype!=np.float32 or x.ndim!=2 or x.shape[1]!=2:
        raise ValueError(f'Expected stereo float32 {SR} Hz: {path}')
    if not np.isfinite(x).all(): raise ValueError(f'Nonfinite audio: {path}')
    return x

def features(x):
    f,t,z=stft(x.T,fs=SR,nperseg=2048,noverlap=1536,axis=-1)
    power=np.abs(z)**2
    edges=[0,100,250,500,1000,2000,4000,8000,16000,24001]
    bands=np.stack([10*np.log10(np.maximum(power[:,(f>=a)&(f<b)].sum(axis=1),1e-10)) for a,b in zip(edges,edges[1:])])
    return bands

def candidate(exe,x,amount,tilt,hard,ingain=0,outgain=0,mix=1):
    raw=subprocess.run([str(Path(exe).resolve()),str(SR),str(amount),str(tilt),str(int(hard)),str(ingain),str(outgain),str(mix)],input=x.astype('<f4').tobytes(),stdout=subprocess.PIPE,check=True).stdout
    y=np.frombuffer(raw,dtype='<f4').reshape(-1,2)
    if y.shape!=x.shape or not np.isfinite(y).all(): raise ValueError('Invalid candidate output')
    return y

def main():
    p=argparse.ArgumentParser()
    p.add_argument('command',choices=['discover','generate','list','render','compare','tune'])
    p.add_argument('--inputs',type=Path,default=Path('measurements/input'))
    p.add_argument('--reference',type=Path)
    p.add_argument('--plugin-name')
    p.add_argument('--settings',type=Path)
    p.add_argument('--out',type=Path,default=Path('measurements/reference'))
    p.add_argument('--exe',default='build/focus_render')
    p.add_argument('--amount',type=float,default=.5)
    p.add_argument('--tilt',type=float,default=0)
    p.add_argument('--output-db',type=float,default=0,help='Candidate output gain, including replay of fitted mappings')
    p.add_argument('--hard',action='store_true')
    p.add_argument('--latency',type=int,default=0,help='Measured reference delay in samples')
    a=p.parse_args()
    if a.command=='discover': discover(); return
    if a.command=='generate': generate(a.inputs); return
    if a.command in ['list','render']:
        if a.reference is None: p.error('--reference is required for list/render')
        from pedalboard import load_plugin
        def load():
            return load_plugin(str(a.reference),**({'plugin_name':a.plugin_name} if a.plugin_name else {}))
        if a.command=='list':
            for k,v in load().parameters.items(): print(k,v)
            return
        if a.settings is None: p.error('--settings is required for render')
        settings=json.loads(a.settings.read_text())
        paths=sorted(a.inputs.glob('*.wav'))
        if not paths: p.error(f'No WAV probes in {a.inputs}; run generate first')
        a.out.mkdir(parents=True,exist_ok=False)
        for path in paths:
            fx=load()
            for k,v in settings.items():
                if k not in fx.parameters: raise ValueError(k)
                setattr(fx,k,v)
                actual=getattr(fx,k)
                if isinstance(v,(float,int)) and not isinstance(v,bool):
                    if not np.isclose(float(actual),v,atol=.05): raise ValueError((k,v,actual))
                elif actual!=v: raise ValueError((k,v,actual))
            x=read(path)
            y=fx(x.T,SR,reset=True).T
            if y.shape!=x.shape or not np.isfinite(y).all():
                raise ValueError(f'Invalid reference output: {path.name}')
            wavfile.write(a.out/path.name,SR,y.astype('float32'))
        (a.out/'manifest.json').write_text(json.dumps({'plugin':str(a.reference),'settings':settings,'sample_rate':SR},indent=2))
        return
    cases=[]
    for path in sorted(a.inputs.glob('*.wav')):
        x=read(path); y=read(a.out/path.name)
        if x.shape!=y.shape or not 0<=a.latency<len(x): raise ValueError('Invalid length or latency')
        cases.append((path.name,x,features(y[a.latency:])))
    if len(cases)<5: raise ValueError('Need at least five probes')
    def residual(v,subset):
        result=[]
        for name,x,target in subset:
            y=candidate(a.exe,x,*v[:2],a.hard,outgain=v[2])
            if a.latency: y=y[:-a.latency]
            pred=features(y)
            mask=target>-85
            if mask.any(): result.extend((pred-target)[mask])
        if not result: raise ValueError('No reference energy above the scoring floor')
        return np.asarray(result)
    initial=[a.amount,a.tilt,a.output_db]
    train=[c for i,c in enumerate(cases) if i%5!=0]
    test=[c for i,c in enumerate(cases) if i%5==0]
    rms=lambda v: float(np.sqrt(np.mean(v*v)))
    if a.command=='compare':
        print(json.dumps({c[0]:rms(residual(initial,[c])) for c in cases},indent=2)); return
    fit=least_squares(lambda v:residual(v,train),initial,bounds=([0,-1,-12],[1,1,12]),max_nfev=30,diff_step=.01)
    report={'amount':float(fit.x[0]),'tilt':float(fit.x[1]),'output_db':float(fit.x[2]),'hard':a.hard,'baseline_holdout_db':rms(residual(initial,test)),'fitted_holdout_db':rms(residual(fit.x,test)),'training_db':rms(fit.fun),'holdout':[c[0] for c in test],'optimizer_success':bool(fit.success),'optimizer_message':fit.message,'evaluations':fit.nfev}
    (a.out/'fit.json').write_text(json.dumps(report,indent=2))
    print(json.dumps(report,indent=2))
if __name__=='__main__': main()

