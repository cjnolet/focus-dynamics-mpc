from pathlib import Path
import sys
sys.dont_write_bytecode=True
import ast,datetime,hashlib,json,os,shutil,subprocess
R=Path(__file__).resolve().parent
MAIN=Path('PRIVATE-WORKTREES/idx-workers100e/focus-dynamics-mpc')
W008=R.parent/'W008-quickmatch-signbit'
SDK=Path('PRIVATE-WORKSPACE/FATSTACK-build/mpc-plugin-builder-sdk')
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def dump(name,obj):
    with (R/name).open('x') as f:f.write(json.dumps(obj,indent=2,allow_nan=False)+'\n')
def main():
    assert shutil.disk_usage(R).free>4*1024**3
    assert subprocess.check_output(['git','rev-parse','HEAD'],cwd=MAIN,text=True).strip()=='24b2344c79671a05df915f083f3846def5ed91bc'
    assert json.loads((W008/'RESULT.json').read_text())['development_eligible']
    source=R/'source';(source/'include').mkdir(parents=True)
    shutil.copytree(W008/'candidate/include/focus',source/'include/focus')
    project=source/'mpc/plugins/FOCUS Dynamics';(project/'src').mkdir(parents=True)
    for rel in ['plugin.json','src/FOCUSDynamics.cpp']:
        shutil.copy2(MAIN/'mpc/plugins/FOCUS Dynamics'/rel,project/rel)
    for p in (source/'include/focus').glob('*.hpp'):
        assert sha(p)==sha(W008/'candidate/include/focus'/p.name)
        if p.name!='dynamics.hpp':assert sha(p)==sha(MAIN/'include/focus'/p.name)
    assert sha(project/'src/FOCUSDynamics.cpp')==sha(MAIN/'mpc/plugins/FOCUS Dynamics/src/FOCUSDynamics.cpp')
    sourcepins={str(p.relative_to(source)):sha(p) for p in source.rglob('*') if p.is_file()}
    dump('SOURCE-FREEZE.json',{'complete':True,'created_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'main':str(MAIN),'main_head':'24b2344c79671a05df915f083f3846def5ed91bc','candidate':str(W008/'candidate'),'sourcepins':sourcepins,'candidate_identity':'All eight exact W008 headers; only dynamics differs from current main. Exact unedited current387 wrapper and manifest. No SDK/skins/audio copied.','sdk_pins':{str(SDK/p):sha(SDK/p) for p in ['framework/mpc_plugin.h','framework/mpc_vst2_abi.h','tools/build.py']}})
    env=os.environ.copy();env.update(PYTHONDONTWRITEBYTECODE='1',ZIG_GLOBAL_CACHE_DIR=str(R/'zig-global'),ZIG_LOCAL_CACHE_DIR=str(R/'zig-local'))
    commands=[('native-build',[sys.executable,str(SDK/'tools/build.py'),str(project),'--target','native']),('helper-build',['clang++','-std=c++17','-O2','-isysroot','SDKROOT','-isystem','SDKROOT/usr/include/c++/v1','-I'+str(SDK/'framework'),'-I'+str(source/'include'),str(R/'native_quickmatch.cpp'),'-o',str(R/'native_quickmatch')])]
    rows=[]
    for name,argv in commands:
        with (R/(name+'.stdout')).open('x') as out,(R/(name+'.stderr')).open('x') as err:p=subprocess.run(argv,cwd=R,env=env,stdout=out,stderr=err,timeout=240)
        rows.append({'name':name,'argv':argv,'returncode':p.returncode})
        dump(name+'-EXIT.json',rows[-1]);assert p.returncode==0,(name,p.returncode)
    lib=project/'build/native/focus-dynamics.dylib'
    dump('BUILD.json',{'complete':True,'commands':rows,'native_library':str(lib),'native_sha256':sha(lib),'helper_sha256':sha(R/'native_quickmatch'),'helper_source_sha256':sha(R/'native_quickmatch.cpp'),'source_freeze_sha256':sha(R/'SOURCE-FREEZE.json')})
    for rel,h in sourcepins.items():assert sha(source/rel)==h
if __name__=='__main__':main()
