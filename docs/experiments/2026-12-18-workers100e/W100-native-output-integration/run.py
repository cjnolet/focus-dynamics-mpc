from pathlib import Path
import ast,datetime,hashlib,json,subprocess
R=Path(__file__).resolve().parent
SDK=Path('PRIVATE-WORKSPACE/FATSTACK-build/mpc-plugin-builder-sdk')
SYS='SDKROOT'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def dump(n,d):
 with (R/n).open('x') as f:f.write(json.dumps(d,indent=2,allow_nan=False)+'\n')
def main():
 plan=json.loads((R/'PLAN-FREEZE.json').read_text())
 for f,h in plan['pins'].items():assert sha(f)==h,f
 flags=['clang++','-std=c++17','-O3','-fvisibility=hidden','-isysroot',SYS,'-isystem',SYS+'/usr/include/c++/v1','-I'+str(SDK/'framework')]
 commands=[]
 def cmd(name,args):
  with (R/(name+'.stdout')).open('x') as o,(R/(name+'.stderr')).open('x') as e:q=subprocess.run([str(x) for x in args],stdout=o,stderr=e,timeout=300)
  commands.append(dict(name=name,args=[str(x) for x in args],returncode=q.returncode));dump(name+'-EXIT.json',commands[-1]);assert q.returncode==0,name
 for tag in ['candidate','main']:cmd('build-'+tag,flags+['-dynamiclib',R/tag/'mpc/plugins/FOCUS Dynamics/src/FOCUSDynamics.cpp','-o',R/(tag+'.dylib')])
 cmd('dependency',flags+['-fsyntax-only','-H',R/'candidate/mpc/plugins/FOCUS Dynamics/src/FOCUSDynamics.cpp'])
 lines=[x for x in (R/'dependency.stderr').read_text().splitlines() if 'dynamics.hpp' in x];assert len(lines)==1,lines
 header=Path(lines[0].lstrip('. ')).resolve();assert header==(R/'candidate/include/focus/dynamics.hpp').resolve();assert sha(header)==plan['candidate_header_sha256']
 dump('INCLUDE-DEPENDENCY-AUDIT.json',dict(complete=True,exact_candidate=True,compiler_line=lines[0],resolved_header_sha256=sha(header)))
 cmd('build-helper',flags+['-I'+str(R/'candidate/include'),R/'native.cpp','-o',R/'native'])
 dump('BUILD-FREEZE.json',dict(complete=True,before_scientific_outputs=True,commands=commands,pins={str(R/f):sha(R/f) for f in ['candidate.dylib','main.dylib','native']}))
 cmd('native',[R/'native',R/'candidate.dylib',R/'main.dylib'])
 d=json.loads((R/'native.stdout').read_text());assert d['case_count']==24
 d['all_native_core_bitexact']=all(x['mismatches']==0 and x['max_error']==0 for x in d['cases'])
 for f,h in plan['pins'].items():assert sha(f)==h,f
 dump('NATIVE-RESULT.json',d);print(json.dumps({'complete':True,'all_native_core_bitexact':d['all_native_core_bitexact'],'cases':24,'samples':sum(x['compared_samples'] for x in d['cases'])}))
if __name__=='__main__':ast.parse(Path(__file__).read_text());main()
