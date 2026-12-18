from pathlib import Path
import importlib.util, sys
sys.dont_write_bytecode = True
R = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('w063_pinned_w057', R.parent / 'W057-qm-unused-loss-optimization/run.py')
prior = importlib.util.module_from_spec(spec)
spec.loader.exec_module(prior)
prior.R = R
result = prior.panels()
assert result['all_exact'], result
