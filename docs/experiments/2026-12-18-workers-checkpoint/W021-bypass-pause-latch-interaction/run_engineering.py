from pathlib import Path
import sys
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent.parent))
from common import *
import subprocess
R=Path(__file__).resolve().parent
names=['core','controls','stability','interaction-engineering','latch-engineering','core-sanitized','controls-sanitized','stability-sanitized','interaction-engineering-sanitized','latch-engineering-sanitized']
dump(R/'ENGINEERING-EXECUTION-FREEZE.json',dict(complete=True,runner_sha256=sha(__file__),build_pins=read(R/'CANDIDATE-BUILDS.json')['artifacts'],tests=names))
rows=[]
for name in names:
    result=subprocess.run([str(R/name)],capture_output=True,text=True,timeout=180)
    (R/(name+'.run.stdout')).write_text(result.stdout);(R/(name+'.run.stderr')).write_text(result.stderr)
    rows.append(dict(name=name,returncode=result.returncode,pass_gate=result.returncode==0,sha256=sha(R/name)))
    print(name,result.returncode,flush=True)
dump(R/'ENGINEERING-RESULT.json',dict(complete=True,tests=rows,pass_gate=all(v['pass_gate'] for v in rows)))
