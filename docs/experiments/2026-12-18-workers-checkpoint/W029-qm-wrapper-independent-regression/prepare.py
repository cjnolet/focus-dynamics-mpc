from pathlib import Path
import datetime
import hashlib
import io
import json
import shutil
import subprocess
import tarfile

LANE = Path(__file__).resolve().parent
MAIN = Path('PRIVATE-WORKTREES/idx-workers100e/focus-dynamics-mpc')
PRIOR = LANE.parent / 'W024-qm-latest-notifications'
SDK = Path('PRIVATE-WORKSPACE/FATSTACK-build/mpc-plugin-builder-sdk')
HEAD = '24b2344c79671a05df915f083f3846def5ed91bc'
WRAPPER = Path('mpc/plugins/FOCUS Dynamics/src/FOCUSDynamics.cpp')

def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()

def write_json(path, value):
    path.write_text(json.dumps(value, indent=2, allow_nan=False) + '\n')

assert subprocess.check_output(['git', '-C', str(MAIN), 'rev-parse', 'HEAD'], text=True).strip() == HEAD
assert shutil.disk_usage(LANE).free >= 4 * 1024**3
source = LANE / 'source'
source.mkdir()
archive = subprocess.check_output(['git', '-C', str(MAIN), 'archive', HEAD,
                                   'include', 'tools', 'tests', 'CMakeLists.txt',
                                   str(WRAPPER), 'mpc/plugins/FOCUS Dynamics/plugin.json'])
with tarfile.open(fileobj=io.BytesIO(archive)) as tar:
    tar.extractall(source, filter='data')
sealed = (PRIOR / 'source' / WRAPPER).read_bytes()
assert sha(PRIOR / 'candidate.patch') == 'f3b60cbf49a6446e4a009285711bdcfc0ba21ea9171a5026af8f66294e1a565b'
assert hashlib.sha256(sealed).hexdigest() == 'f28fe434fbf229cc7d24171362d83df024625e0b49e6bfb455f7f0e262b79c74'
(source / WRAPPER).write_bytes(sealed)
wrapper = (source / WRAPPER).read_text()
assert wrapper.count('private:\n') == 1
wrapper = wrapper.replace('private:\n', 'private:\n    friend struct FocusQuickMatchTestAccess;\n', 1)
(source / WRAPPER).write_text(wrapper)
cmake = source / 'CMakeLists.txt'
cmake.write_text(cmake.read_text() + '''
# Optional deterministic regression against the real MPC SDK and wrapper.
if(FOCUS_MPC_SDK_DIR)
  add_executable(focus_quickmatch_notifications_test tests/quickmatch_notifications.cpp)
  target_include_directories(focus_quickmatch_notifications_test PRIVATE "${FOCUS_MPC_SDK_DIR}/framework")
  target_link_libraries(focus_quickmatch_notifications_test PRIVATE focus Threads::Threads ${CMAKE_DL_LIBS})
  focus_add_test(focus_quickmatch_notifications_test focus_quickmatch_notifications_test)
endif()
''')
shutil.copyfile(LANE / 'quickmatch_notifications.cpp', source / 'tests/quickmatch_notifications.cpp')
current_headers = sorted((MAIN / 'include/focus').glob('*.hpp'))
assert len(current_headers) == 8
header_pins = {str(p.relative_to(MAIN)): sha(p) for p in current_headers}
assert all(sha(source / name) == value for name, value in header_pins.items())
assert (source / WRAPPER).read_text().replace('    friend struct FocusQuickMatchTestAccess;\n', '') == sealed.decode()
source_pins = {str(p.relative_to(source)): sha(p) for p in source.rglob('*') if p.is_file()}
sdk_pins = {str(SDK / 'framework' / n): sha(SDK / 'framework' / n)
            for n in ('mpc_plugin.h', 'mpc_vst2_abi.h', 'mpc_resources.h')}
write_json(LANE / 'SOURCE-FREEZE.json', dict(main=str(MAIN), main_head=HEAD,
           source_pins=source_pins, sdk_pins=sdk_pins, headers=header_pins,
           W024_exact_wrapper_plus_only_friend=True, W008_excluded=True))
write_json(LANE / 'PLAN-FREEZE.json', dict(
    worker='W029', created_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),
    hypothesis='Exact W024 wrapper notification behavior preserves later host Output/state and newer pending click; a deterministic public regression reproduces real process publications without private flag injection.',
    fixtures=dict(rates=[44100,96000], hosts=['passive','mirror-through-real-SDK-setter'],
                  cases=['later-host-Output','later-state-Output','pending-new-click','coalescing',
                         'mix-zero','bypass','silence','unchanged-Output'],
                  total=32, warm_frames='rate/2', raw_block=128,
                  signal='L=.08*sin(2*pi*997*n/rate),R=.06*sin(2*pi*613*n/rate+.2); silence zeros',
                  initial=dict(output=-6,threshold=0,auto_gain=0,mix=100,priority_on=0),
                  newer_host_B_db=9, coalescing_second_output_db=-9),
    equations=dict(ownership='real process consumes QuickMatch1, requires actual normalized Output change A; later host-write/state-restore B; drain emits and retains exactly current B and reset0',
                   new_click='real pending reset from consumed click -> hostQuickMatch1 -> drain must leave1 and emit no reset; next real process consumes1; next drain emits explicit reset0',
                   coalescing='two actual changed clicks plus one actual unchanged bypass click before drain -> exactly one latest Output and one reset0; empty subsequent drain produces no callbacks',
                   guards='mix0/bypass/silence/neutral unity each require no normalized Output change and exactly one reset0, with no Output callback',
                   tolerance='exact normalized callback/getter equality in these serialized tests; finite scratch audio; no per-case tuning/audio fitting'),
    deterministic_control='construct wrapper with no host/effect, friend stops and joins existing worker BEFORE real SDK createEffect assigns owned host/effect; helper only drains publishMatchNotifications after real processing; no sleeps or timing predicates, no direct pending-mask reads/writes',
    gates=['all32 public cases pass normal and ASan+UBSan with empty sanitizer stderr',
           'all8 E056 headers byte-identical, exact W024 wrapper apart from one friend declaration',
           '387 ordered IDs,15 persistent controls,4 programs,FreqHeads,FQsg,505,statev2/8944,latency0',
           'independently verify all W024 final/source/SDK pins and independently reduce native75/225 audio hashes and clicked values against baseline',
           'independently reduce larger W024 normal/ASan/TSan/ARM/lifecycle evidence; audit memory ordering/latest readpoint/new-trigger guard',
           'appropriate existing CTest/UI suite once; retain failures and setup corrections'],
    controls='No DSP/model changes, no W008, no reference loads, production/Git/SDK/device edits, no corpus/materialized audio.',
    limits=['no new sonic/vendor-button identity acceptance','no arbitrary concurrent mirror transaction guarantee',
            'new public regression deterministic serialized boundaries, not independent runtime stress or hardware coverage'],
    pins={str(LANE / p): sha(LANE / p) for p in ['prepare.py','quickmatch_notifications.cpp','SOURCE-FREEZE.json']}))
print('Source and prospective plan frozen')
