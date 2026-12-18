"""Casewise scalar-only execution of the frozen BOTH rounding candidate."""
from pathlib import Path
import ast, importlib.util, json, subprocess, sys
sys.dont_write_bytecode=True
L=Path(__file__).resolve().parent
def module(p,n):
    s=importlib.util.spec_from_file_location(n,p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
sys.path.insert(0,str(L.parent))
if __name__=='__main__':
    ast.parse(Path(__file__).read_text())
    q=subprocess.run([sys.executable,str(L/'engineering.py')])
    assert q.returncode==0,'Engineering/baseline preflight failed; no candidate scientific renders'
    scorer=module(L.parent/'SCORER.py','_w090_scorer')
    scorer.execute(L/'PLAN-FREEZE.json')
