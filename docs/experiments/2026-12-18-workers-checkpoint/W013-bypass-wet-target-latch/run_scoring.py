from pathlib import Path
import sys
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent.parent))
from common import *
import ast
import subprocess

R=Path(__file__).resolve().parent
ast.parse(Path(__file__).read_text())
pins={str(R/n):sha(R/n) for n in ['ORACLE-RESULT.json','ENGINEERING-RESULT.json','COMPATIBILITY-RESULT.json','SCORER-PLAN.json']}
for n in ['ORACLE-RESULT.json','ENGINEERING-RESULT.json','COMPATIBILITY-RESULT.json']:
    assert read(R/n)['pass_gate'],n
dump(R/'SCORER-PREREQUISITES-FREEZE.json',dict(complete=True,before_first_canonical_output=True,
    all_prerequisites_pass=True,runner_sha256=sha(__file__),pins=pins,
    conditional='SharedSCORER default19; full248 onlyafterdefault19 unchangedstrict/material/clip/mean gates and nonincreasing canonicalbypass. Useful externaloracle target already passed.'))
r=subprocess.run([sys.executable,str(R.parent/'SCORER.py'),'--plan',str(R/'SCORER-PLAN.json')],capture_output=True,text=True)
(R/'scorer.stdout').write_text(r.stdout)
(R/'scorer.stderr').write_text(r.stderr)
assert r.returncode==0,r.stderr
