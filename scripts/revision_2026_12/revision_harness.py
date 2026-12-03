"""Frozen, counterbalanced native timing and constructed correction benchmark.

Public output contains study identifiers, hashes and derived records only. Inputs
are loaded once per worker. Timing mode warms both arms before a measured pair;
coverage mode runs one un-warmed pair without estimating overhead. This is a
controlled development/validation experiment, not an
external-user study or a measurement of spontaneous error prevalence.

Revision harness of protocol radaccord-revision-2026-12 (REVISION_PROTOCOL.md
Section 1.4). This file is a copy of scripts/run_operational_benchmark.py; the
published diff lists every change. Measurement, the AB/BA order, warm-up,
digests, preservation comparison and the ledger structure are unchanged. Changes:
  * location: the copy lives in scripts/revision_2026_12/, so ROOT is two levels up;
  * interpreter (Section 1.2): the controller and every worker refuse to run unless
    the interpreter was started with -I -B -X utf8, PYTHONDONTWRITEBYTECODE=1 is
    set and no other PYTHON* variable is present; the check runs before any
    repository module is imported, and workers are started with -I -B -X utf8;
  * environment gate: the interpreter's package inventory must equal the one
    recorded in protocol/revision_2026-12/revision_freeze.json (PyRadiomics:
    ENV_PYR; MIRP: ENV_MIRP_B), instead of the frozen plan's package versions;
  * evaluated checker: the SHA-256 of the checker files bound in the revision
    freeze are verified before every run, the frozen scripts that the harness
    imports or copies must equal their Appendix C.1 SHA-256, and the import
    locations of radaccord and of the frozen study helpers must lie inside this
    repository (Section 1.2);
  * feature vectors: with --vector-dir, the full native outputs of both arms
    (PyRadiomics key/values; MIRP table with column names) are kept in a private
    file per slot; the public ledger holds the file's SHA-256 and a check that the
    stored values reproduce the ledger digests;
  * settings: --timeout-seconds overrides the plan's per-pair timeout; --label N
    selects the ROI label (PyRadiomics receives label=N in both arms; for MIRP the
    binary mask is built from mask == N exactly as the frozen harness builds it
    from mask == 1; the constructed correction tasks use the same label; every
    ledger record of a run with N other than 1 carries revision_label);
  * worker records: UTC window, AC-line state, battery percentage and active
    power scheme before and after each worker (Section 1.5 item 7);
  * run metadata and summary: the Section 0.2 label;
  * E4 only (--e4-session): no worker is launched unless the AC line is online,
    the idle fraction over the 5 s before each launch is recorded and waited for,
    power_compromised and background-load pairs are flagged, and the host is
    recorded (Section 9.1);
  * E5 only (--perturbation, --partner-map): the feature-calculation arguments are
    perturbed in both arms before RadAccord's feature-input checkpoint observes
    them, and the activity of each perturbation is recorded per arm (Sections 10.2
    and 10.3);
  * E2 slots in coverage mode (--memory-cap-mib 12288): a per-worker memory
    watchdog terminates a worker whose working set exceeds the cap, and a worker
    found above the cap after it exited is recorded the same way (Section 7.2);
  * output locations: public output under results/revision_2026_12/; private
    logs and vectors outside the repository (Section 1.5 item 6).
Each of the --label, --e4-session, --perturbation and --memory-cap-mib changes is
inactive unless its option is given; without these options the ledger records are
unchanged.
"""
from __future__ import annotations

import argparse
from contextlib import contextmanager
from copy import deepcopy
from datetime import datetime, timezone
import hashlib
from importlib.metadata import version
import json
import math
import os
from pathlib import Path
import platform
import re
import subprocess
import sys
import tempfile
import time
import traceback


def interpreter_gate(flags=None, environ=None):
    """Section 1.2: the unmet interpreter conditions (an empty list when all are met).

    Required: python -I -B -X utf8, PYTHONDONTWRITEBYTECODE=1 and no other PYTHON* variable.
    """
    flags = sys.flags if flags is None else flags
    environ = os.environ if environ is None else environ
    unmet = [name for name, value in (('-I', flags.isolated), ('-B', flags.dont_write_bytecode),
                                      ('-X utf8', flags.utf8_mode)) if not value]
    if environ.get('PYTHONDONTWRITEBYTECODE') != '1':
        unmet.append('PYTHONDONTWRITEBYTECODE=1')
    if any(key.upper().startswith('PYTHON') and key.upper() != 'PYTHONDONTWRITEBYTECODE' for key in environ):
        unmet.append('no other PYTHON* variable')
    return unmet


# Run as a script, the harness refuses before any repository module is imported, so that a
# non-compliant interpreter writes no __pycache__ into the repository.
if __name__ == '__main__' and interpreter_gate():
    print(json.dumps({'completed': False, 'reason_code': 'benchmark_preflight_failed',
                      'exception_type': 'InterpreterGate', 'unmet': interpreter_gate()}), flush=True)
    raise SystemExit(2)

for _variable in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS', 'MKL_NUM_THREADS',
                  'NUMEXPR_NUM_THREADS', 'ITK_GLOBAL_DEFAULT_NUMBER_OF_THREADS'):
    os.environ[_variable] = '1'

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT/'scripts'))
from run_native_study import digest, json_value, mirp_objects, pair_synthetic, sitk
from radaccord.evidence import config_digest, feature_digest, frame_record
import numpy as np

sitk.ProcessObject.SetGlobalDefaultNumberOfThreads(1)
SCHEMA = 'operational-benchmark-1'
ENGINES = ('pyradiomics', 'mirp')
STATES = ('satisfied', 'violated', 'indeterminate', 'unavailable')
REQUIRED_FREEZE_FILES = {
    'scripts/run_operational_benchmark.py', 'scripts/run_native_study.py',
    'scripts/run_sampling_study.py', 'protocol/operational_benchmark.md',
    'scripts/tests/test_operational_benchmark.py', 'pyproject.toml', 'radaccord/__init__.py',
    'radaccord/evidence.py', 'radaccord/legacy.py', 'radaccord/operators.py',
    'radaccord/numerics.py', 'radaccord/pyradiomics.py', 'radaccord/mirp.py',
    'software/physical_contracts.py', 'software/sampling_contracts.py',
}

# Revision-stage additions (protocol radaccord-revision-2026-12, Sections 1.2-1.5).
REVISION_PROTOCOL_ID = 'radaccord-revision-2026-12'
REVISION_LABEL = 'Revision-stage, post hoc relative to the original frozen evaluation.'
REVISION_FREEZE_SHA256 = 'e84010bac762b8ec3f5e5f18579f26c074737a073e5ed986fc9e4a7b0b17d4be'
REVISION_FREEZE = ROOT/'protocol'/'revision_2026-12'/'revision_freeze.json'
REVISION_PROTOCOL_TWIN = 'protocol/revision_2026-12/revision_protocol.json'
# Frozen scripts that the harness imports (run_native_study, run_sampling_study) or copies.
FROZEN_HELPERS = ('scripts/run_operational_benchmark.py', 'scripts/run_native_study.py',
                  'scripts/run_sampling_study.py')
ENGINE_ENVIRONMENTS = {'pyradiomics': 'ENV_PYR', 'mirp': 'ENV_MIRP_B'}
VECTOR_SCHEMA = 'radaccord-revision-native-vectors-1'
# Identical to the probe that recorded the inventories bound in the revision freeze.
INVENTORY_PROBE = (
    "import hashlib, importlib.metadata as md, json, platform, sys\n"
    "packages, shadowed = {}, []\n"
    "for dist in md.distributions():\n"
    "    name = dist.metadata.get('Name')\n"
    "    if not name:\n"
    "        continue\n"
    "    key = name.lower().replace('_', '-')\n"
    "    location = str(getattr(dist, '_path', ''))\n"
    "    if key in packages:\n"
    "        shadowed.append({'name': name, 'version': dist.version, 'location': location})\n"
    "        continue\n"
    "    packages[key] = {'name': name, 'version': dist.version, 'location': location}\n"
    "flat = {v['name']: v['version'] for v in packages.values()}\n"
    "canonical = json.dumps({'python': platform.python_version(), 'packages': flat}, sort_keys=True, separators=(',', ':'))\n"
    "print(json.dumps({'python': platform.python_version(), 'sys_version': sys.version, 'platform': platform.platform(),\n"
    "                  'implementation': platform.python_implementation(), 'executable': sys.executable,\n"
    "                  'prefix': sys.prefix, 'base_prefix': sys.base_prefix, 'sys_path': sys.path,\n"
    "                  'packages': dict(sorted(flat.items(), key=lambda kv: kv[0].lower())),\n"
    "                  'shadowed_duplicates': shadowed, 'n_packages': len(flat),\n"
    "                  'inventory_sha256': hashlib.sha256(canonical.encode('utf-8')).hexdigest()}))\n"
)
POWER_SCHEMES = {'381b4222-f694-41f0-9685-ff5bb260df2e': 'Balanced',
                 '8c5e7fda-e8bf-4a96-9a85-a6e23a8c635c': 'High performance',
                 'a1841308-3541-4fab-bc81-f71556f20b4a': 'Power saver',
                 'e9a42b02-d5df-448d-aa00-03f14749eb61': 'Ultimate Performance'}
POWER_OVERLAYS = {'961cc777-2547-4f9d-8174-7d86181b8a7a': 'Best power efficiency',
                  '00000000-0000-0000-0000-000000000000': 'Balanced',
                  '3af9b8d9-7c97-431d-ad78-34a8bfea439f': 'Better performance',
                  'ded574b5-45a0-4f42-8737-46345c09c238': 'Best performance'}
# Section 10.3. Arrays are handled in the NumPy order of SimpleITK and MIRP grids (z, y, x);
# the first spatial axis is x, the last NumPy axis.
PERTURBATIONS = ('P0', 'P1a', 'P1b', 'P2', 'P3', 'P4', 'P5', 'P6', 'P7')
PERTURBATION_DEFINITIONS = {
    'P0': 'Hook control: the arguments at the injection points are rebuilt unchanged (identity).',
    'P1a': 'Shared origin shift of +7 mm along physical x (the first world coordinate), image and mask '
           'together; arrays unchanged.',
    'P1b': 'One-voxel translation of the ROI along the first spatial axis (x index, towards higher index), '
           'relative to the image; ROI voxels moved past the grid edge are dropped and counted per call '
           '(roi_voxels_shifted_off_grid). The grid is that of the feature-calculation argument: for PyRadiomics '
           'the ROI bounding box (padDistance 0), so the ROI voxels of the highest-x face always leave it and an ROI '
           'one voxel wide in x becomes empty; for MIRP the full feature-calculation grid with its context.',
    'P2': '+2 decoded units to every image voxel, in the storage type of the argument; where an integer storage '
          'type cannot hold the result, the slot is not_constructible.',
    'P3': 'One-voxel erosion of the ROI with 6-connectivity; voxels outside the grid count as background (exact '
          'on the PyRadiomics bounding-box grid, which contains the whole ROI).',
    'P4': 'One-voxel dilation of the ROI with 6-connectivity, clipped to the grid; the dilation voxels that fall '
          'outside the grid are counted per call (dilation_voxels_off_grid). For PyRadiomics the grid is the ROI '
          'bounding box (padDistance 0), so the ROI cannot grow beyond its own bounding box; for MIRP it is the '
          'full feature-calculation grid with its context.',
    'P5': "Mask swap: the partner's ROI (partner map, Appendix B.3), loaded like the slot's own input (private "
          "manifest and hash check) and taken on the partner's own source grid without resampling, is placed on "
          'the current grid with ROI bounding-box centres aligned in index space (offset rounded down where the '
          'centres differ by half a voxel) and cropped or zero-padded to the grid. Each placement records the '
          'partner voxels cropped, the partner source spacing, the current spacing and their ratio per axis, the '
          "factor by which the placed ROI's physical extent differs from the partner's (not 1 in resampled "
          'workflows and between sources of different spacing). For PyRadiomics the current grid is the ROI '
          'bounding box (padDistance 0), so the placed ROI is cut to the bounding box of the current ROI. No '
          'partner or an empty placed ROI makes the slot not_constructible.',
    'P6': 'Spacing x 1.10 along x (first index axis) for image and mask; arrays and origin unchanged.',
    'P7': 'PyRadiomics only: one-voxel 6-connected erosion of the ROI inside the internal shape crop only '
          '(featureextractor.py line 433, also the ROI bounding box, where the erosion is exact).',
}
# The grid of the feature-calculation argument that the perturbations act on (Section 10.2).
FEATURE_INPUT_GRIDS = {
    'pyradiomics': 'output of radiomics.imageoperations.cropToTumorMask at featureextractor.py line 329 with '
                   'padDistance 0 (kernelRadius 0 in segment-based extraction): exactly the bounding box of the '
                   'selected ROI on the image after any resampling',
    'mirp': 'image and mask passed to StandardWorkflow._compute_radiomics_features: the full grid of the '
            'feature-calculation image (the input with its context, after any resampling)',
}
X_AXIS = 2
MIRP_MASK_COMPONENTS = ('roi', 'roi_intensity', 'roi_morphology')
# Section 9.1 session rules (E4).
E4_POWER_STEP_SECONDS = 30
E4_POWER_SETTLE_SECONDS = 120
E4_IDLE_WINDOW_SECONDS = 5
E4_IDLE_THRESHOLD = 0.80
E4_LOAD_STEP_SECONDS = 10
E4_LOAD_MAX_WAIT_SECONDS = 120
# Section 7.2 runtime memory cap.
MEMORY_CAP_MIB = 12288
MEMORY_SAMPLE_SECONDS = 0.1
MEMORY_TERMINATION_PASSES = 5
MEMORY_TERMINATION_WAIT_MS = 5000


def revision_freeze_record(path):
    if digest(path) != REVISION_FREEZE_SHA256:
        raise ValueError('The revision freeze record differs from the frozen record.')
    return json.loads(path.read_text(encoding='utf-8'))


def revision_environment_gate(revision_freeze, engine):
    """Section 1.3: the inventory must equal the one recorded at the revision freeze."""
    name = ENGINE_ENVIRONMENTS[engine]
    expected = revision_freeze_record(revision_freeze)['environment_inventories_at_freeze'][name]
    with tempfile.TemporaryDirectory(prefix='radaccord_inventory_') as cwd:
        process = subprocess.run([sys.executable, '-I', '-B', '-X', 'utf8', '-c', INVENTORY_PROBE], cwd=cwd,
                                 check=True, capture_output=True, text=True, encoding='utf-8')
    observed = json.loads(process.stdout)
    if observed['python'] != expected['python'] or observed['inventory_sha256'] != expected['inventory_sha256']:
        raise ValueError('The Python environment differs from the revision freeze.')
    return {'environment': name, 'python': observed['python'], 'n_packages': observed['n_packages'],
            'inventory_sha256': observed['inventory_sha256'],
            'probe_sha256': hashlib.sha256(INVENTORY_PROBE.encode('utf-8')).hexdigest()}


def checker_hash_gate(revision_freeze):
    """Section 1.2: the evaluated checker files must equal their frozen SHA-256 values."""
    files = revision_freeze_record(revision_freeze)['evaluated_checker_files_in_CLONE']['files_sha256']
    package = {f'radaccord/{path.name}' for path in (ROOT/'radaccord').glob('*.py')}
    if not package <= files.keys() or any(digest(ROOT/relative) != expected for relative, expected in files.items()):
        raise ValueError('An evaluated checker file differs from the revision freeze.')
    return {'files_checked': len(files), 'all_equal': True}


def frozen_helper_gate(revision_freeze):
    """Section 1.2: the frozen scripts that the harness imports or copies must equal Appendix C.1.

    The expected values are read from the protocol twin, whose SHA-256 is bound in the revision freeze;
    an internal freeze created now therefore cannot bind other versions of these scripts.
    """
    freeze = revision_freeze_record(revision_freeze)
    twin = ROOT/REVISION_PROTOCOL_TWIN
    if digest(twin) != freeze['protocol_files_sha256'][REVISION_PROTOCOL_TWIN]:
        raise ValueError('The protocol twin differs from the revision freeze.')
    appendix = json.loads(twin.read_text(encoding='utf-8'))['appendix_C_input_hashes']['C.1_frozen_repository_files']
    expected = {entry['path']: entry['sha256'] for group in appendix['groups'].values() for entry in group['files']}
    if any(path not in expected or digest(ROOT/path) != expected[path] for path in FROZEN_HELPERS):
        raise ValueError('A frozen script differs from its Appendix C.1 SHA-256.')
    return {'files_checked': len(FROZEN_HELPERS), 'all_equal': True,
            'reference': 'Appendix C.1, read from revision_protocol.json (bound in the revision freeze)'}


def import_locations():
    """Section 1.2: radaccord and the frozen study helpers must be imported from this repository."""
    import radaccord
    import run_native_study
    locations = {}
    for name, module in (('radaccord', radaccord), ('run_native_study', run_native_study)):
        path = Path(module.__file__).resolve()
        inside = ROOT in path.parents
        locations[name] = {'inside_repository': inside, 'relative_path': path.relative_to(ROOT).as_posix() if inside else None}
    if not all(value['inside_repository'] for value in locations.values()):
        raise ValueError('An evaluated module was imported from outside the repository.')
    return locations


def power_state():
    """Section 1.5 item 7: UTC time, AC-line state, battery percentage and active power scheme."""
    state = {'utc': datetime.now(timezone.utc).isoformat(), 'available': False}
    if sys.platform != 'win32':
        return state
    import ctypes
    from ctypes import wintypes
    class Status(ctypes.Structure):
        _fields_ = [('ACLineStatus', ctypes.c_ubyte), ('BatteryFlag', ctypes.c_ubyte),
                    ('BatteryLifePercent', ctypes.c_ubyte), ('SystemStatusFlag', ctypes.c_ubyte),
                    ('BatteryLifeTime', wintypes.DWORD), ('BatteryFullLifeTime', wintypes.DWORD)]
    class Guid(ctypes.Structure):
        _fields_ = [('Data1', wintypes.DWORD), ('Data2', wintypes.WORD), ('Data3', wintypes.WORD),
                    ('Data4', ctypes.c_ubyte*8)]
    def text(guid):
        tail = bytes(guid.Data4)
        return f'{guid.Data1:08x}-{guid.Data2:04x}-{guid.Data3:04x}-{tail[:2].hex()}-{tail[2:].hex()}'
    kernel = ctypes.WinDLL('kernel32', use_last_error=True)
    status = Status()
    if kernel.GetSystemPowerStatus(ctypes.byref(status)):
        state.update(available=True, ac_line={0: 'offline', 1: 'online'}.get(status.ACLineStatus, 'unknown'),
                     battery_percent=None if status.BatteryLifePercent == 255 else int(status.BatteryLifePercent),
                     battery_saver=bool(status.SystemStatusFlag & 1))
    try:
        powrprof = ctypes.WinDLL('powrprof', use_last_error=True)
        active = ctypes.POINTER(Guid)()
        if powrprof.PowerGetActiveScheme(None, ctypes.byref(active)) == 0 and active:
            scheme = text(active.contents)
            kernel.LocalFree.argtypes = (ctypes.c_void_p,)
            kernel.LocalFree(ctypes.cast(active, ctypes.c_void_p))
            state['power_scheme'] = {'guid': scheme, 'name': POWER_SCHEMES.get(scheme, 'custom')}
        overlay = Guid()
        getter = getattr(powrprof, 'PowerGetEffectiveOverlayScheme', None)
        if getter is not None and getter(ctypes.byref(overlay)) == 0:
            mode = text(overlay)
            state['power_mode_overlay'] = {'guid': mode, 'name': POWER_OVERLAYS.get(mode, 'other')}
    except OSError:
        pass
    return state


def system_times():
    """GetSystemTimes: cumulative idle, kernel (idle included) and user time of all processors, in 100 ns."""
    import ctypes
    from ctypes import wintypes
    class FileTime(ctypes.Structure):
        _fields_ = [('low', wintypes.DWORD), ('high', wintypes.DWORD)]
    values = [FileTime() for _ in range(3)]
    kernel = ctypes.WinDLL('kernel32', use_last_error=True)
    if not kernel.GetSystemTimes(*(ctypes.byref(value) for value in values)):
        raise OSError('GetSystemTimes failed.')
    return tuple(value.high << 32 | value.low for value in values)


def idle_fraction(window_seconds=E4_IDLE_WINDOW_SECONDS):
    """Section 9.1: fraction of processor time spent idle over the next window_seconds."""
    first = system_times()
    time.sleep(window_seconds)
    second = system_times()
    total = (second[1]-first[1])+(second[2]-first[2])
    return (second[0]-first[0])/total if total > 0 else None


def e4_restore_ac(record, state):
    """Section 9.1, on battery: wait in 30-s steps until the AC line is online, then a further 120 s.

    The further wait also runs in 30-s steps with an AC check after each step; a reading other
    than online refuses the launch again and the wait starts over.
    """
    while True:
        while state.get('ac_line') != 'online':
            time.sleep(E4_POWER_STEP_SECONDS)
            record['battery_wait_steps'] += 1
            record['power_waited_seconds'] += E4_POWER_STEP_SECONDS
            state = power_state()
        for _ in range(E4_POWER_SETTLE_SECONDS//E4_POWER_STEP_SECONDS):
            time.sleep(E4_POWER_STEP_SECONDS)
            record['settle_wait_steps'] += 1
            record['power_waited_seconds'] += E4_POWER_STEP_SECONDS
            state = power_state()
            if state.get('ac_line') != 'online':
                record['battery_refusals'] += 1
                break
        else:
            return state


def e4_launch_gate(notify=None):
    """Section 9.1 session rules before one worker launch (E4).

    The controller refuses to launch unless GetSystemPowerStatus reports the AC line online
    (e4_restore_ac). It then records the idle fraction over 5 s; below 80 % it waits in 10-s steps
    for up to 120 s, and then launches anyway with the pair flagged. Each 10-s step is a 5-s pause
    followed by a new 5-s idle window, so the recorded fraction is always that of the 5 s before the
    launch and the load wait never exceeds 120 s; its wall time is recorded. A final AC check follows
    the last idle window; if it is not online, the launch is refused again and the procedure starts
    over. Returns the session record and the power state of that final check, which is the worker's
    'power_before' state.
    """
    started = time.perf_counter()
    record = {'battery_refusals': 0, 'battery_wait_steps': 0, 'settle_wait_steps': 0, 'power_waited_seconds': 0,
              'idle_window_seconds': E4_IDLE_WINDOW_SECONDS, 'idle_fractions': [], 'load_wait_steps': 0,
              'load_waited_seconds': 0, 'load_wait_wall_seconds': 0.0}
    state = power_state()
    while True:
        if state.get('ac_line') != 'online':
            record['battery_refusals'] += 1
            if notify is not None:
                notify('launch_refused_ac_line_not_online')
            state = e4_restore_ac(record, state)
        fraction, waited = idle_fraction(), 0
        record['idle_fractions'].append(fraction)
        load_started = time.perf_counter()
        while (fraction is None or fraction < E4_IDLE_THRESHOLD) and waited < E4_LOAD_MAX_WAIT_SECONDS:
            time.sleep(E4_LOAD_STEP_SECONDS-E4_IDLE_WINDOW_SECONDS)
            fraction = idle_fraction()
            waited += E4_LOAD_STEP_SECONDS
            record['load_wait_steps'] += 1
            record['load_waited_seconds'] += E4_LOAD_STEP_SECONDS
            record['idle_fractions'].append(fraction)
        record['load_wait_wall_seconds'] += time.perf_counter()-load_started
        state = power_state()
        if state.get('ac_line') == 'online':
            break
    flagged = fraction is None or fraction < E4_IDLE_THRESHOLD
    if flagged and notify is not None:
        notify('launched_with_background_load')
    record.update(idle_fraction_before_launch=fraction, background_load_flagged=flagged,
                  gate_wall_seconds=time.perf_counter()-started)
    return record, state


def e4_pair_record(gate, power_after):
    """Section 9.1: a pair whose post-worker check does not show the AC line online is power_compromised."""
    return {**gate, 'power_compromised': power_after.get('ac_line') != 'online'}


def host_record():
    """Section 9.1 host record, with the fields of the frozen protocol/prospective_host.json.

    No host name, user name or hardware serial is recorded.
    """
    import ctypes
    from ctypes import wintypes
    import winreg
    class MemoryStatus(ctypes.Structure):
        _fields_ = [('dwLength', wintypes.DWORD), ('dwMemoryLoad', wintypes.DWORD),
                    *[(name, ctypes.c_ulonglong) for name in (
                        'ullTotalPhys', 'ullAvailPhys', 'ullTotalPageFile', 'ullAvailPageFile',
                        'ullTotalVirtual', 'ullAvailVirtual', 'ullAvailExtendedVirtual')]]
    def registry(key, name):
        try:
            with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, key) as handle:
                return winreg.QueryValueEx(handle, name)[0]
        except OSError:
            return None
    status = MemoryStatus()
    status.dwLength = ctypes.sizeof(status)
    kernel = ctypes.WinDLL('kernel32', use_last_error=True)
    memory = int(status.ullTotalPhys) if kernel.GlobalMemoryStatusEx(ctypes.byref(status)) else None
    windows = sys.getwindowsversion()
    revision = windows.service_pack_major << 16 | windows.service_pack_minor
    update = registry('SOFTWARE\\Microsoft\\Windows NT\\CurrentVersion', 'UBR')
    clock = time.get_clock_info('perf_counter')
    return {'os': f'Microsoft Windows NT {windows.major}.{windows.minor}.{windows.build}.{revision}',
            'os_build': f'{windows.build}.{update}' if update is not None else str(windows.build),
            'processor': registry('HARDWARE\\DESCRIPTION\\System\\CentralProcessor\\0', 'ProcessorNameString'),
            'logical_processors': os.cpu_count(), 'physical_memory_bytes': memory, 'native_threads': 1,
            'clock_measurement': 'time.perf_counter',
            'clock_info': {'implementation': clock.implementation, 'resolution': clock.resolution,
                           'monotonic': clock.monotonic, 'adjustable': clock.adjustable},
            'memory_measurement': 'Windows PeakWorkingSetSize for whole worker',
            'no_hostname_or_hardware_serial_recorded': True}


def encode_value(value):
    """Lossless JSON form of a native output value (finite floats round-trip through repr)."""
    if value is None or isinstance(value, (bool, str)):
        return value
    if isinstance(value, np.bool_):
        return bool(value)
    if isinstance(value, (int, np.integer)):
        return int(value)
    if isinstance(value, (float, np.floating)):
        number = float(value)
        if math.isfinite(number):
            return number
        return {'nonfinite': 'nan' if math.isnan(number) else ('inf' if number > 0 else '-inf')}
    if isinstance(value, np.ndarray):
        return {'ndarray': value.dtype.str, 'shape': list(value.shape), 'values': encode_value(value.tolist())}
    if isinstance(value, (list, tuple)):
        return [encode_value(item) for item in value]
    return {'unsupported_type': type(value).__name__, 'repr': repr(value)}


def decode_value(value):
    if isinstance(value, dict):
        if 'nonfinite' in value:
            return float(value['nonfinite'])
        if 'ndarray' in value:
            return decode_value(value['values'])
        raise ValueError('A stored native value has an unsupported type.')
    if isinstance(value, list):
        return [decode_value(item) for item in value]
    return value


def native_output_payload(value):
    if hasattr(value, 'select_dtypes'):  # MIRP table
        return {'kind': 'table', 'columns': [str(column) for column in value.columns],
                'dtypes': [str(dtype) for dtype in value.dtypes],
                'index': [encode_value(item) for item in value.index.tolist()],
                'rows': [[encode_value(item) for item in row] for row in value.itertuples(index=False, name=None)],
                'digest_columns': [str(column) for column in value.select_dtypes(include=np.number).columns]}
    return {'kind': 'mapping', 'entries': [[str(key), encode_value(item)] for key, item in value.items()]}


def payload_digest(payload):
    """Recompute the ledger digest (feature_comparison) from a stored native output."""
    if payload['kind'] == 'mapping':
        return feature_digest({key: decode_value(item) for key, item in payload['entries']})
    position = {name: index for index, name in enumerate(payload['columns'])}
    return feature_digest({name: decode_value(payload['rows'][0][position[name]]) for name in payload['digest_columns']})


def write_native_vectors(vector_dir, slot, outputs, record):
    """Keep both arms' native outputs privately; return the public, path-free record."""
    payload = {'schema': VECTOR_SCHEMA, 'protocol_id': REVISION_PROTOCOL_ID, 'engine': slot['engine'],
               'slot': slot['slot'], 'input_id': slot['input_id'], 'workflow': slot['workflow'],
               'config_sha256': slot['config_sha256'], 'arms': {}}
    for arm, role in (('A', 'direct'), ('B', 'audited')):
        if arm in outputs:
            payload['arms'][arm] = {'role': role, **native_output_payload(outputs[arm])}
    data = (json.dumps(payload, separators=(',', ':'), allow_nan=False)+'\n').encode('utf-8')
    target = vector_dir/f"{slot['slot']:05d}.json"
    temporary = target.with_suffix('.tmp')
    temporary.write_bytes(data)
    temporary.replace(target)
    stored = json.loads(target.read_bytes().decode('utf-8'))
    expected = {'A': record.get('baseline_values'), 'B': record.get('observed_values')}
    arms = {arm: {'role': body['role'], 'kind': body['kind'],
                  'entries': len(body['entries']) if body['kind'] == 'mapping' else len(body['columns']),
                  'digest_equals_record': payload_digest(body) == expected[arm]}
            for arm, body in stored['arms'].items()}
    return {'completed': True, 'file': target.name, 'sha256': hashlib.sha256(data).hexdigest(), 'bytes': len(data),
            'arms': arms}


def mirp_label_objects(pair, modality, identity, label):
    """MIRP inputs for a numeric label other than 1 (Section 7.6).

    The frozen helper run_native_study.mirp_objects builds the binary BaseMask from mask == 1.
    This copy differs only in building it from mask == label and in the ROI name, so MIRP's own
    label handling is not exercised.
    """
    from mirp._images.generic_image import GenericImage
    from mirp._masks.base_mask import BaseMask
    image, mask = pair
    if any(getattr(image, method)() != getattr(mask, method)()
           for method in ('GetSize', 'GetSpacing', 'GetOrigin', 'GetDirection')):
        raise ValueError('Converting distinct native source grids is outside this study.')
    reverse = np.eye(3)[::-1]
    geometry = dict(image_origin=tuple(reverse @ np.asarray(image.GetOrigin())),
                    image_orientation=reverse @ np.asarray(image.GetDirection()).reshape(3, 3) @ reverse,
                    image_spacing=tuple(image.GetSpacing()[::-1]),
                    image_dimensions=tuple(image.GetSize()[::-1]),
                    image_modality=modality, sample_name=identity)
    values = sitk.GetArrayFromImage(image)
    membership = sitk.GetArrayFromImage(mask) == label
    return (GenericImage(image_data=values.copy(), **geometry),
            BaseMask(roi_name=f'selected_label_{label}', image_data=membership, **geometry))


def shifted_roi(roi, axis, step):
    """Boolean copy moved by one voxel (step +1 or -1) along axis; vacated voxels are background."""
    roi = np.asarray(roi, dtype=bool)
    if step not in (-1, 1):
        raise ValueError('Only one-voxel translations are defined.')
    result = np.zeros_like(roi)
    source, target = [slice(None)]*roi.ndim, [slice(None)]*roi.ndim
    source[axis], target[axis] = (slice(None, -1), slice(1, None)) if step == 1 else (slice(1, None), slice(None, -1))
    result[tuple(target)] = roi[tuple(source)]
    return result


def eroded_roi(roi):
    """One-voxel erosion with 6-connectivity; voxels outside the grid count as background."""
    roi = np.asarray(roi, dtype=bool)
    result = roi.copy()
    for axis in range(roi.ndim):
        for step in (-1, 1):
            result &= shifted_roi(roi, axis, step)
    return result


def dilated_roi(roi):
    """One-voxel dilation with 6-connectivity, clipped to the grid."""
    roi = np.asarray(roi, dtype=bool)
    result = roi.copy()
    for axis in range(roi.ndim):
        for step in (-1, 1):
            result |= shifted_roi(roi, axis, step)
    return result


def roi_voxels_shifted_off_grid(roi):
    """P1b: ROI voxels on the highest-x index slab, which the translation moves past the grid edge."""
    return int(np.count_nonzero(np.take(np.asarray(roi, dtype=bool), -1, axis=X_AXIS)))


def dilation_voxels_off_grid(roi):
    """P4: voxels that a 6-connected dilation on an unbounded grid would add outside the grid."""
    padded = np.pad(np.asarray(roi, dtype=bool), 1)
    inside = np.zeros_like(padded)
    inside[(slice(1, -1),)*padded.ndim] = True
    return int(np.count_nonzero(dilated_roi(padded) & ~inside))


def placed_partner_roi(partner, current):
    """P5: the partner ROI on the current grid, ROI bounding-box centres aligned in index space.

    The offset per axis is floor((lower + upper of the current ROI - lower - upper of the partner
    ROI) / 2). Partner voxels falling outside the grid are dropped (cropped, and counted); grid
    voxels the partner does not cover are background (zero-padded).
    """
    partner, current = np.asarray(partner, dtype=bool), np.asarray(current, dtype=bool)
    if partner.ndim != current.ndim:
        raise ValueError('The partner and current ROI grids differ in dimension.')
    placed = np.zeros(current.shape, dtype=bool)
    partner_points, current_points = np.argwhere(partner), np.argwhere(current)
    details = {'partner_roi_voxels': int(len(partner_points)), 'offset_xyz': None, 'placed_roi_voxels': 0,
               'partner_voxels_cropped': int(len(partner_points))}
    if not len(partner_points) or not len(current_points):
        return placed, details
    offset = (current_points.min(axis=0)+current_points.max(axis=0)
              - partner_points.min(axis=0)-partner_points.max(axis=0))//2
    target = partner_points+offset
    inside = np.all((target >= 0) & (target < np.asarray(current.shape)), axis=1)
    placed[tuple(target[inside].T)] = True
    details.update(offset_xyz=[int(value) for value in offset[::-1]], placed_roi_voxels=int(inside.sum()),
                   partner_voxels_cropped=int(len(partner_points)-inside.sum()))
    return placed, details


def changed_elements(before, after):
    """Number of differing array elements (NaN equals NaN); None if the shapes differ."""
    before, after = np.asarray(before), np.asarray(after)
    if before.shape != after.shape:
        return None
    same = before == after
    if before.dtype.kind in 'fc' and after.dtype.kind in 'fc':
        same |= np.isnan(before) & np.isnan(after)
    return int(np.count_nonzero(~same))


def sitk_activity(image, mask, perturbed_image, perturbed_mask, label):
    """Section 10.3 activity of a perturbed SimpleITK argument, independent of RadAccord."""
    fields = [f'{role}.{name}' for role, before, after in (('image', image, perturbed_image),
                                                           ('mask', mask, perturbed_mask))
              for name, method in (('origin', 'GetOrigin'), ('spacing', 'GetSpacing'), ('direction', 'GetDirection'),
                                   ('size', 'GetSize'), ('storage_type', 'GetPixelID'))
              if getattr(before, method)() != getattr(after, method)()]
    before_mask, after_mask = sitk.GetArrayFromImage(mask), sitk.GetArrayFromImage(perturbed_mask)
    record = {'grid_size_xyz': list(image.GetSize()),
              'image_elements_changed': changed_elements(sitk.GetArrayFromImage(image),
                                                         sitk.GetArrayFromImage(perturbed_image)),
              'mask_elements_changed': changed_elements(before_mask, after_mask),
              'roi_voxels_before': int(np.count_nonzero(before_mask == label)),
              'roi_voxels_after': int(np.count_nonzero(after_mask == label)), 'geometry_fields_changed': fields}
    record['active'] = bool(fields) or record['image_elements_changed'] != 0 or record['mask_elements_changed'] != 0
    return record


def mirp_activity(image, mask, altered_image, altered_mask, components):
    """Section 10.3 activity of perturbed MIRP arguments (image and every mask component)."""
    fields = []
    for role, before, after in [('image', image, altered_image)]+[
            (name, getattr(mask, name), getattr(altered_mask, name)) for name in components]:
        for name, attribute in (('origin', 'image_origin'), ('spacing', 'image_spacing'),
                                ('direction', 'image_orientation'), ('size', 'image_dimension')):
            first, second = getattr(before, attribute), getattr(after, attribute)
            if (first is None) != (second is None) or (first is not None and (
                    np.shape(first) != np.shape(second) or
                    not np.array_equal(np.asarray(first, dtype=float), np.asarray(second, dtype=float)))):
                fields.append(f'{role}.{name}')
    values, altered = image.get_voxel_grid(), altered_image.get_voxel_grid()
    if values.dtype != altered.dtype:
        fields.append('image.storage_type')
    changes = {name: changed_elements(getattr(mask, name).get_voxel_grid(), getattr(altered_mask, name).get_voxel_grid())
               for name in components}
    record = {'grid_size_xyz': [int(size) for size in np.shape(values)[::-1]],
              'image_elements_changed': changed_elements(values, altered),
              'mask_elements_changed': changes.get('roi'), 'mask_component_elements_changed': changes,
              'roi_voxels_before': int(np.count_nonzero(mask.roi.get_voxel_grid())),
              'roi_voxels_after': int(np.count_nonzero(altered_mask.roi.get_voxel_grid())),
              'geometry_fields_changed': fields}
    record['active'] = bool(fields) or record['image_elements_changed'] != 0 or \
        any(value != 0 for value in changes.values())
    return record


class PerturbationNotConstructible(BaseException):
    """The perturbation cannot be constructed for this slot: P5 without a partner, with an empty partner
    ROI or with an empty placed ROI, or P2 whose offset the integer storage type cannot hold.

    It derives from BaseException so that the arms' handlers, which record native failures, let it
    pass: the slot ends at the injection point, before any feature is computed on the perturbed
    argument, and is recorded as not_constructible (Section 1.5 item 1).
    """


class PerturbationHookFailure(BaseException):
    """The perturbation code itself raised an exception (a harness defect).

    Like PerturbationNotConstructible it passes the arms' handlers, so that a defect of the hooks is
    never recorded as a native failure; the slot is recorded as failed with reason code
    perturbation_hook_failed.
    """


class Perturbation:
    """E5 perturbation hooks (Sections 10.2 and 10.3); the same perturbation is applied in both arms.

    PyRadiomics: a wrapper of radiomics.imageoperations.getOriginalImage sets a flag while the
    feature loop iterates over the original image, and a wrapper of
    radiomics.imageoperations.cropToTumorMask perturbs its outputs only while that flag is set
    (the feature-input crop, featureextractor.py line 329). A class-level wrapper of
    RadiomicsFeatureExtractor.computeShape sets a separate flag, so that P7 perturbs only the
    internal shape crop (line 433). The three wrappers are installed for every perturbation; only
    the perturbation's own injection points are changed (P0 rebuilds the crop at both points
    unchanged). loadImage and computeShape receive their arguments unchanged. The perturbed crop is
    the argument of computeFeatures, so in the audited arm it is what RadAccord's
    feature_input:original checkpoint observes.
    MIRP: StandardWorkflow.standard_extraction is patched to install a wrapper on
    workflow._compute_radiomics_features that perturbs deep copies of image and mask before
    delegating (the pattern of tests/test_mirp.py). In the audited arm the wrapper delegates to
    RadAccord's instance-level observer, so original_feature_input observes the perturbed
    arguments; the native export is untouched.
    The perturbations act on the grid of the feature-calculation argument (FEATURE_INPUT_GRIDS): for
    PyRadiomics the ROI bounding box, for MIRP the full feature-calculation grid. What the grid edge
    removes is counted per call (P1b, P4 and the P5 placement).
    Activity is determined independently of RadAccord: every perturbed argument is compared with the
    unperturbed one element by element and geometry field by geometry field, per arm.
    An exception raised by the perturbation code itself ends the slot as perturbation_hook_failed;
    it is never recorded as a native failure.
    """

    def __init__(self, identifier, engine, label=1):
        if identifier not in PERTURBATIONS or (identifier == 'P7' and engine != 'pyradiomics'):
            raise ValueError('Unsupported perturbation for this engine.')
        self.identifier, self.engine, self.label = identifier, engine, label
        if identifier == 'P7':
            self.points = ('internal_shape_crop',)
        elif identifier == 'P0' and engine == 'pyradiomics':
            self.points = ('feature_input', 'internal_shape_crop')
        else:
            self.points = ('feature_input',)
        self.partner_id = self.partner_roi = self.partner_spacing = self.not_constructible = None
        self.hook_failure = None
        self.calls = {'A': [], 'B': []}
        self.arm, self.flags = None, set()

    def load_partner(self, partners, plan, item, private_inputs):
        """P5: the partner's mask on its own source grid, read through the same private manifest and
        hash check (load_pair)."""
        if self.identifier != 'P5':
            return
        self.partner_id = partners[item['id']]
        if self.partner_id is None:
            self.stop('no_partner')
        partner = next(value for value in plan['inputs'] if value['id'] == self.partner_id)
        _, mask = load_pair(partner, private_inputs)
        self.partner_roi = sitk.GetArrayFromImage(mask) == self.label
        self.partner_spacing = [float(value) for value in mask.GetSpacing()]
        if not self.partner_roi.any():
            self.stop('empty_partner_roi')

    def stop(self, reason, **details):
        self.not_constructible = {'reason': reason, **details}
        raise PerturbationNotConstructible(reason)

    def guarded(self, point, function, *arguments):
        """Run perturbation code; an exception it raises ends the slot as a hook failure."""
        try:
            return function(*arguments)
        except Exception as error:
            self.hook_failure = {'arm': self.arm, 'point': point, 'exception_type': type(error).__name__}
            traceback.print_exc()  # the worker's private log
            raise PerturbationHookFailure(type(error).__name__) from None

    def wrap(self, arm, callback):
        """The arm's native call, with the hooks installed for exactly its duration."""
        def run(inputs):
            self.arm = arm
            try:
                with (self.pyradiomics_hooks() if self.engine == 'pyradiomics' else self.mirp_hooks()):
                    return callback(inputs)
            finally:
                self.arm = None
                self.flags.clear()
        return run

    def image_values(self, values, call):
        """P2: +2 decoded units in the storage type of the argument; otherwise unchanged.

        An integer storage type that cannot hold the result makes the slot not_constructible.
        """
        if self.identifier != 'P2':
            return values
        result = values+values.dtype.type(2)
        if values.dtype.kind in 'iu' and not np.all(result.astype(np.float64)-values.astype(np.float64) == 2.):
            self.calls[self.arm].append({**call, 'not_constructible': 'offset_not_representable'})
            self.stop('offset_not_representable', arm=self.arm, point=call['point'], storage_type=values.dtype.str)
        return result

    def roi_values(self, roi):
        """New ROI membership for P1b, P3, P4 and P7; the identity otherwise (P5 is placed separately)."""
        if self.identifier == 'P1b':
            return shifted_roi(roi, X_AXIS, 1)
        if self.identifier in ('P3', 'P7'):
            return eroded_roi(roi)
        if self.identifier == 'P4':
            return dilated_roi(roi)
        return np.asarray(roi, dtype=bool)

    def grid_edge_losses(self, roi):
        """P1b and P4: what the grid edge removes, so that translation or dilation can be told apart from
        loss at the edge (zero where the ROI does not reach the edge)."""
        if self.identifier == 'P1b':
            return {'roi_voxels_shifted_off_grid': roi_voxels_shifted_off_grid(roi)}
        if self.identifier == 'P4':
            return {'dilation_voxels_off_grid': dilation_voxels_off_grid(roi)}
        return {}

    def placed(self, call, roi, spacing_xyz):
        """P5: the partner ROI placed by index on the current grid, with the spacings of both grids."""
        placed, call['placement'] = placed_partner_roi(self.partner_roi, roi)
        current = [float(value) for value in spacing_xyz]
        call['placement'].update(partner_spacing_xyz=list(self.partner_spacing), current_spacing_xyz=current,
                                 physical_extent_scale_xyz=[now/before for now, before in
                                                            zip(current, self.partner_spacing)])
        if not placed.any():
            self.calls[self.arm].append({**call, 'not_constructible': 'empty_placed_roi'})
            self.stop('empty_placed_roi', arm=self.arm, point=call['point'], **call['placement'])
        return placed

    def perturb_sitk(self, image, mask, point):
        """Perturbed copies of a SimpleITK crop (image and label map); the inputs are not modified."""
        image_values, mask_values = sitk.GetArrayFromImage(image), sitk.GetArrayFromImage(mask)
        roi = mask_values == self.label
        call = {'point': point, **self.grid_edge_losses(roi)}
        new_roi = self.placed(call, roi, image.GetSpacing()) if self.identifier == 'P5' else self.roi_values(roi)
        new_mask = mask_values.copy()
        new_mask[roi & ~new_roi] = 0
        new_mask[new_roi & ~roi] = self.label
        outputs = []
        for values, reference in ((self.image_values(image_values, call), image), (new_mask, mask)):
            output = sitk.GetImageFromArray(values)
            output.CopyInformation(reference)
            if output.GetPixelID() != reference.GetPixelID():
                raise ValueError('The perturbed argument changed its storage type.')
            if self.identifier == 'P1a':
                output.SetOrigin(tuple(np.asarray(reference.GetOrigin())+np.asarray([7., 0., 0.])))
            elif self.identifier == 'P6':
                output.SetSpacing(tuple(np.asarray(reference.GetSpacing())*np.asarray([1.10, 1., 1.])))
            outputs.append(output)
        call.update(sitk_activity(image, mask, *outputs, self.label))
        self.calls[self.arm].append(call)
        return tuple(outputs)

    def perturb_mirp(self, image, mask):
        """Perturbed deep copies of MIRP's feature-calculation arguments; the inputs are not modified."""
        altered_image, altered_mask = deepcopy(image), deepcopy(mask)
        components = [name for name in MIRP_MASK_COMPONENTS if getattr(altered_mask, name) is not None]
        call = {'point': 'feature_input'}
        if self.identifier in ('P1b', 'P4'):
            call.update(self.grid_edge_losses(altered_mask.roi.get_voxel_grid()))
        if self.identifier == 'P2':
            altered_image.set_voxel_grid(self.image_values(altered_image.get_voxel_grid(), call))
        if self.identifier == 'P5':
            spacing = [float(value) for value in altered_image.image_spacing][::-1]
            placed = self.placed(call, altered_mask.roi.get_voxel_grid(), spacing)
            for name in components:
                getattr(altered_mask, name).set_voxel_grid(placed.copy())
        elif self.identifier in ('P1b', 'P3', 'P4'):
            for name in components:
                component = getattr(altered_mask, name)
                component.set_voxel_grid(self.roi_values(component.get_voxel_grid()))
        for value in [altered_image]+[getattr(altered_mask, name) for name in components]:
            if self.identifier == 'P1a':
                value.image_origin = tuple(np.asarray(value.image_origin, dtype=float)+np.asarray([0., 0., 7.]))
            elif self.identifier == 'P6':
                value.image_spacing = tuple(np.asarray(value.image_spacing, dtype=float)*np.asarray([1., 1., 1.10]))
        call.update(mirp_activity(image, mask, altered_image, altered_mask, components))
        self.calls[self.arm].append(call)
        return altered_image, altered_mask

    @contextmanager
    def pyradiomics_hooks(self):
        from radiomics import featureextractor, imageoperations
        extractor = featureextractor.RadiomicsFeatureExtractor
        get_original, crop = imageoperations.getOriginalImage, imageoperations.cropToTumorMask
        compute_shape = extractor.__dict__['computeShape']
        state = self

        def getOriginalImage(inputImage, inputMask, **kwargs):
            # The flag is set while the feature loop iterates over the original image.
            state.flags.add('feature_input')
            try:
                yield from get_original(inputImage, inputMask, **kwargs)
            finally:
                state.flags.discard('feature_input')

        def cropToTumorMask(imageNode, maskNode, boundingBox, **kwargs):
            image, mask = crop(imageNode, maskNode, boundingBox, **kwargs)
            point = next((value for value in state.points if value in state.flags), None)
            return (image, mask) if point is None else state.guarded(point, state.perturb_sitk, image, mask, point)

        def computeShape(extractor_self, image, mask, boundingBox, **kwargs):
            state.flags.add('internal_shape_crop')
            try:
                return compute_shape(extractor_self, image, mask, boundingBox, **kwargs)
            finally:
                state.flags.discard('internal_shape_crop')

        imageoperations.getOriginalImage, imageoperations.cropToTumorMask = getOriginalImage, cropToTumorMask
        extractor.computeShape = computeShape
        try:
            yield
        finally:
            imageoperations.getOriginalImage, imageoperations.cropToTumorMask = get_original, crop
            extractor.computeShape = compute_shape

    @contextmanager
    def mirp_hooks(self):
        from mirp._images.transformed_image import TransformedImage
        from mirp._workflows.standardWorkflow import StandardWorkflow
        original = StandardWorkflow.__dict__['standard_extraction']
        state = self

        def standard_extraction(workflow, *args, **kwargs):
            compute = workflow._compute_radiomics_features
            local = '_compute_radiomics_features' in vars(workflow)

            def changed_argument(image, mask):
                if not isinstance(image, TransformedImage):
                    image, mask = state.guarded('feature_input', state.perturb_mirp, image, mask)
                yield from compute(image=image, mask=mask)

            workflow._compute_radiomics_features = changed_argument
            try:
                return original(workflow, *args, **kwargs)
            finally:
                if local:
                    workflow._compute_radiomics_features = compute
                else:
                    del workflow._compute_radiomics_features

        StandardWorkflow.standard_extraction = standard_extraction
        try:
            yield
        finally:
            StandardWorkflow.standard_extraction = original

    def record(self):
        """Public, path-free ledger record: identifier, partner and per-arm activity with counts."""
        arms = {arm: {'active': any(call.get('active', False) for call in calls), 'calls': calls}
                for arm, calls in self.calls.items()}
        return {'id': self.identifier, 'injection_points': list(self.points), 'partner_input_id': self.partner_id,
                'constructible': self.not_constructible is None, 'not_constructible': self.not_constructible,
                'hook_failure': self.hook_failure,
                'active': any(value['active'] for value in arms.values()), 'arms': arms}


def read_partner_map(path, plan):
    """--partner-map: a JSON object naming, for every plan input, its P5 partner input (Appendix B.3) or null.

    Returns the map and the SHA-256 of the bytes it was parsed from.
    """
    data = Path(path).read_bytes()
    partners = json.loads(data.decode('utf-8'))
    inputs = {item['id']: item for item in plan['inputs']}
    if not isinstance(partners, dict) or set(partners) != set(inputs):
        raise ValueError('The partner map must name a partner, or null, for every plan input.')
    for key, value in partners.items():
        if value is None:
            continue
        if not isinstance(value, str) or value not in inputs or value == key or any(
                inputs[value].get(field, 'unspecified') != inputs[key].get(field, 'unspecified')
                for field in ('collection', 'modality')):
            raise ValueError('A partner must be another plan input of the same collection and modality.')
    return partners, hashlib.sha256(data).hexdigest()


PROCESS_TERMINATE, PROCESS_VM_READ, PROCESS_QUERY_LIMITED_INFORMATION, SYNCHRONIZE = 0x0001, 0x0010, 0x1000, 0x100000
STILL_ACTIVE = 259


def windows_process_api():
    import ctypes
    from ctypes import wintypes
    class Counters(ctypes.Structure):
        _fields_ = [('cb', wintypes.DWORD), ('PageFaultCount', wintypes.DWORD),
                    *[(name, ctypes.c_size_t) for name in (
                        'PeakWorkingSetSize', 'WorkingSetSize', 'QuotaPeakPagedPoolUsage',
                        'QuotaPagedPoolUsage', 'QuotaPeakNonPagedPoolUsage', 'QuotaNonPagedPoolUsage',
                        'PagefileUsage', 'PeakPagefileUsage')]]
    class Entry(ctypes.Structure):
        _fields_ = [('dwSize', wintypes.DWORD), ('cntUsage', wintypes.DWORD), ('th32ProcessID', wintypes.DWORD),
                    ('th32DefaultHeapID', ctypes.c_size_t), ('th32ModuleID', wintypes.DWORD),
                    ('cntThreads', wintypes.DWORD), ('th32ParentProcessID', wintypes.DWORD),
                    ('pcPriClassBase', wintypes.LONG), ('dwFlags', wintypes.DWORD),
                    ('szExeFile', wintypes.WCHAR*260)]
    class BasicInformation(ctypes.Structure):
        # PROCESS_BASIC_INFORMATION: six members, each pointer-sized or padded to pointer size.
        _fields_ = [(name, ctypes.c_void_p) for name in ('ExitStatus', 'PebBaseAddress', 'AffinityMask',
                                                         'BasePriority', 'UniqueProcessId',
                                                         'InheritedFromUniqueProcessId')]
    kernel = ctypes.WinDLL('kernel32', use_last_error=True)
    psapi = ctypes.WinDLL('psapi', use_last_error=True)
    ntdll = ctypes.WinDLL('ntdll')
    kernel.CreateToolhelp32Snapshot.argtypes = (wintypes.DWORD, wintypes.DWORD)
    kernel.CreateToolhelp32Snapshot.restype = wintypes.HANDLE
    for function in (kernel.Process32FirstW, kernel.Process32NextW):
        function.argtypes, function.restype = (wintypes.HANDLE, ctypes.POINTER(Entry)), wintypes.BOOL
    kernel.OpenProcess.argtypes, kernel.OpenProcess.restype = (wintypes.DWORD, wintypes.BOOL, wintypes.DWORD), \
        wintypes.HANDLE
    kernel.CloseHandle.argtypes, kernel.CloseHandle.restype = (wintypes.HANDLE,), wintypes.BOOL
    kernel.TerminateProcess.argtypes, kernel.TerminateProcess.restype = (wintypes.HANDLE, wintypes.UINT), \
        wintypes.BOOL
    kernel.GetProcessTimes.argtypes = (wintypes.HANDLE,)+(ctypes.POINTER(wintypes.FILETIME),)*4
    kernel.GetProcessTimes.restype = wintypes.BOOL
    kernel.GetExitCodeProcess.argtypes = (wintypes.HANDLE, ctypes.POINTER(wintypes.DWORD))
    kernel.GetExitCodeProcess.restype = wintypes.BOOL
    kernel.WaitForSingleObject.argtypes, kernel.WaitForSingleObject.restype = (wintypes.HANDLE, wintypes.DWORD), \
        wintypes.DWORD
    ntdll.NtQueryInformationProcess.argtypes = (wintypes.HANDLE, ctypes.c_ulong, ctypes.c_void_p, ctypes.c_ulong,
                                                ctypes.POINTER(ctypes.c_ulong))
    ntdll.NtQueryInformationProcess.restype = ctypes.c_long
    psapi.GetProcessMemoryInfo.argtypes = (wintypes.HANDLE, ctypes.POINTER(Counters), wintypes.DWORD)
    psapi.GetProcessMemoryInfo.restype = wintypes.BOOL
    return {'ctypes': ctypes, 'wintypes': wintypes, 'kernel': kernel, 'psapi': psapi, 'ntdll': ntdll,
            'Counters': Counters, 'Entry': Entry, 'BasicInformation': BasicInformation}


class MemoryWatchdog:
    """Section 7.2 runtime cap for one worker: a worker whose working set exceeds the cap is terminated.

    On Windows a virtual-environment interpreter starts the base interpreter as a child process, so
    the worker's process tree is sampled every MEMORY_SAMPLE_SECONDS with GetProcessMemoryInfo. The
    tested quantity is the tree's sum of PeakWorkingSetSize, the working-set high-water mark, so an
    excursion between two samples is not missed.

    Tree membership is verified on each process's own handle (discover): a process that a snapshot
    lists as the child of a member is accepted only if, through its handle, it names that member as
    its parent (NtQueryInformationProcess) and was created no earlier than it (GetProcessTimes).
    Windows reuses process identifiers and keeps the identifier of an exited parent in its children's
    entries, so an older process whose dead parent's identifier was handed to a member fails the test;
    it is never sampled or terminated and is counted in rejected_candidates.

    The handles of verified members stay open while the worker runs, so their identifiers cannot be
    reused. A member that has exited contributes its final PeakWorkingSetSize to the next sample and
    is then released; after the worker process exits, a final sample reads the final values of the
    members still held. An excursion above the cap in the last sampling interval is therefore
    recorded (cap_check final_sample_after_exit), as is a worker whose own reported peak exceeds the
    cap (check_reported_peak). Samples that could not measure every member are counted.
    """

    def __init__(self, cap_mib):
        self.cap_bytes = cap_mib*2**20
        self.api = windows_process_api()
        self.held, self.rejected = {}, set()
        self.record = {'cap_mib': cap_mib, 'samples': 0, 'incomplete_samples': 0, 'snapshot_failures': 0,
                       'query_failures': 0, 'max_processes': 0, 'rejected_candidates': 0,
                       'max_sampled_working_set_bytes': None, 'peak_working_set_bytes': None,
                       'final_sample_bytes': None, 'worker_reported_peak_bytes': None,
                       'terminated': False, 'cap_exceeded': False, 'cap_check': None}

    def snapshot(self):
        """[(pid, parent pid)] of every process from one Toolhelp32 snapshot, or None if it fails."""
        ctypes, kernel, Entry = self.api['ctypes'], self.api['kernel'], self.api['Entry']
        snapshot = kernel.CreateToolhelp32Snapshot(0x2, 0)  # TH32CS_SNAPPROCESS
        if not snapshot or snapshot == ctypes.c_void_p(-1).value:
            return None
        pairs = []
        try:
            entry = Entry()
            entry.dwSize = ctypes.sizeof(Entry)
            more = kernel.Process32FirstW(snapshot, ctypes.byref(entry))
            while more:
                pairs.append((int(entry.th32ProcessID), int(entry.th32ParentProcessID)))
                more = kernel.Process32NextW(snapshot, ctypes.byref(entry))
        finally:
            kernel.CloseHandle(snapshot)
        return pairs

    def open(self, pid):
        """(handle, full): query, memory-read, terminate and wait rights, or query rights only (full
        False); (None, False) if the process cannot be opened."""
        kernel = self.api['kernel']
        handle = kernel.OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION | PROCESS_VM_READ | PROCESS_TERMINATE |
                                    SYNCHRONIZE, False, pid)
        if handle:
            return handle, True
        handle = kernel.OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, False, pid)
        return (handle, False) if handle else (None, False)

    def created(self, handle):
        """Creation time (FILETIME, 100 ns) of the process behind handle, or None."""
        ctypes, wintypes = self.api['ctypes'], self.api['wintypes']
        times = [wintypes.FILETIME() for _ in range(4)]
        if not self.api['kernel'].GetProcessTimes(handle, *(ctypes.byref(value) for value in times)):
            return None
        return times[0].dwHighDateTime << 32 | times[0].dwLowDateTime

    def parent(self, handle):
        """The parent identifier recorded in the process behind handle, or None."""
        ctypes = self.api['ctypes']
        information, size = self.api['BasicInformation'](), ctypes.c_ulong()
        status = self.api['ntdll'].NtQueryInformationProcess(handle, 0, ctypes.byref(information),
                                                              ctypes.sizeof(information), ctypes.byref(size))
        return int(information.InheritedFromUniqueProcessId or 0) if status == 0 else None

    def alive(self, entry):
        code = self.api['wintypes'].DWORD()
        return bool(self.api['kernel'].GetExitCodeProcess(entry['handle'], self.api['ctypes'].byref(code))) and \
            code.value == STILL_ACTIVE

    def measure(self, entry):
        """(WorkingSetSize, PeakWorkingSetSize) through the member's handle, or None."""
        if not entry['full_access']:
            return None
        ctypes = self.api['ctypes']
        counters = self.api['Counters']()
        counters.cb = ctypes.sizeof(counters)
        if not self.api['psapi'].GetProcessMemoryInfo(entry['handle'], ctypes.byref(counters), counters.cb):
            return None
        return int(counters.WorkingSetSize), int(counters.PeakWorkingSetSize)

    def close(self, entries):
        for entry in list(entries):
            self.api['kernel'].CloseHandle(entry['handle'])

    def discover(self, root, known):
        """New verified members of root's tree from one process snapshot.

        known maps identifiers to members verified earlier, whose handles the caller keeps open; they
        seed the search together with root. Returns (new members by identifier, snapshot succeeded,
        keys of rejected candidates). A member is {'pid', 'handle', 'created', 'depth', 'full_access'};
        the caller closes the handles of the new members.
        """
        new, rejected = {}, set()
        if root not in known:
            handle, full = self.open(root)
            if handle is None:
                return new, False, rejected
            new[root] = {'pid': root, 'handle': handle, 'created': self.created(handle), 'depth': 0,
                         'full_access': full}
        pairs = self.snapshot()
        if pairs is None:
            return new, False, rejected
        children = {}
        for pid, parent in pairs:
            if pid != parent:
                children.setdefault(parent, []).append(pid)
        members = {**known, **new}
        pending = list(members.values())
        while pending:
            parent = pending.pop(0)
            for pid in children.get(parent['pid'], []):
                if pid in members:
                    continue
                handle, full = self.open(pid)
                if handle is None:
                    continue
                created = self.created(handle)
                if parent['created'] is None or created is None or created < parent['created'] or \
                        self.parent(handle) != parent['pid']:
                    self.api['kernel'].CloseHandle(handle)
                    rejected.add((pid, created))
                    continue
                member = {'pid': pid, 'handle': handle, 'created': created, 'depth': parent['depth']+1,
                          'full_access': full}
                new[pid] = members[pid] = member
                pending.append(member)
        return new, True, rejected

    def tree(self, root):
        """The identifiers of root and its verified descendants, root first (no handle is kept)."""
        new, _, _ = self.discover(root, {})
        self.close(new.values())
        return list(new)

    def sample(self, root):
        """Record one sample of the verified tree; True if the cap is exceeded."""
        new, listed, rejected = self.discover(root, self.held)
        self.held.update(new)
        self.rejected |= rejected
        complete = listed and root in self.held and self.held[root]['created'] is not None
        current = peak = 0
        for pid, member in list(self.held.items()):
            exited = not self.alive(member)
            values = self.measure(member)
            if values is None:
                self.record['query_failures'] += 1
                complete = False
            else:
                current, peak = current+values[0], peak+values[1]
            if exited and pid != root:
                # Its final values are in this sample; its identifier may be reused once released.
                self.close([self.held.pop(pid)])
        self.record['samples'] += 1
        self.record['incomplete_samples'] += not complete
        self.record['snapshot_failures'] += not listed
        self.record['rejected_candidates'] = len(self.rejected)
        self.record['max_processes'] = max(self.record['max_processes'], len(self.held))
        self.update_peak(current, peak)
        return peak > self.cap_bytes

    def update_peak(self, current, peak):
        for key, value in (('max_sampled_working_set_bytes', current), ('peak_working_set_bytes', peak)):
            if value is not None and (self.record[key] is None or value > self.record[key]):
                self.record[key] = value

    def final_sample(self):
        """After the worker process exited: the final PeakWorkingSetSize of the members still held."""
        total, measured = 0, 0
        for member in self.held.values():
            values = self.measure(member)
            if values is None:
                self.record['query_failures'] += 1
                continue
            total, measured = total+values[1], measured+1
        self.record['final_sample_bytes'] = total if measured else None
        self.update_peak(None, total if measured else None)
        if measured and total > self.cap_bytes and not self.record['cap_exceeded']:
            self.record.update(cap_exceeded=True, cap_check='final_sample_after_exit')

    def check_reported_peak(self, payload):
        """After a normal exit: a worker whose own PeakWorkingSetSize (pair_peak_memory_after) exceeds the
        cap has exceeded it as well."""
        reported = ((payload or {}).get('pair_peak_memory_after') or {}).get('bytes')
        if isinstance(reported, int) and not isinstance(reported, bool):
            self.record['worker_reported_peak_bytes'] = reported
            if reported > self.cap_bytes and not self.record['cap_exceeded']:
                self.record.update(cap_exceeded=True, cap_check='worker_reported_peak')

    def terminate_tree(self, process, known):
        """Terminate the verified descendants, deepest first, each through the handle on which it was
        verified, then the worker process itself. The tree is read again until no verified descendant
        is alive (at most MEMORY_TERMINATION_PASSES passes), so a process started meanwhile is not left
        running. Processes that are not verified descendants are never terminated."""
        kernel = self.api['kernel']
        for _ in range(MEMORY_TERMINATION_PASSES):
            new, _, _ = self.discover(process.pid, known)
            members = []
            try:
                members = [member for member in {**known, **new}.values()
                           if member['pid'] != process.pid and member['full_access'] and self.alive(member)]
                for member in sorted(members, key=lambda value: -value['depth']):
                    kernel.TerminateProcess(member['handle'], 1)
                    kernel.WaitForSingleObject(member['handle'], MEMORY_TERMINATION_WAIT_MS)
            finally:
                self.close(new.values())
            if not members:
                break
        process.kill()
        process.wait()

    def terminate(self, process):
        """Terminate a worker started by the caller, with its verified descendants (no state is kept)."""
        self.terminate_tree(process, {})

    def release(self):
        self.close(self.held.values())
        self.held = {}

    def run(self, command, log, timeout):
        """subprocess.run(command, stdout=log, stderr=STDOUT, timeout=timeout, check=False) under the cap.

        The timeout keeps subprocess.run's meaning: a worker still running when the timeout has elapsed
        is terminated and TimeoutExpired is raised. No wait extends past the deadline, and the tree is not
        sampled in the last MEMORY_SAMPLE_SECONDS before it, so an exit after the deadline is never
        reported as completed."""
        process = subprocess.Popen(command, stdout=log, stderr=subprocess.STDOUT)
        deadline = time.perf_counter()+timeout
        try:
            while True:
                if process.poll() is not None:
                    self.final_sample()
                    break
                remaining = deadline-time.perf_counter()
                if remaining > MEMORY_SAMPLE_SECONDS:
                    if self.sample(process.pid):
                        self.record.update(terminated=True, cap_exceeded=True, cap_check='sample_during_run')
                        self.terminate_tree(process, self.held)
                        break
                    if process.poll() is not None:
                        self.final_sample()
                        break
                    remaining = deadline-time.perf_counter()
                if remaining <= 0:
                    self.terminate_tree(process, self.held)
                    raise subprocess.TimeoutExpired(command, timeout)
                try:
                    process.wait(timeout=min(MEMORY_SAMPLE_SECONDS, remaining))
                except subprocess.TimeoutExpired:
                    continue
                self.final_sample()
                break
        except BaseException:
            if process.poll() is None:
                self.terminate_tree(process, self.held)
            raise
        finally:
            self.release()
        return subprocess.CompletedProcess(command, process.returncode)


def revision_options(args, plan):
    """Section 1.4 items 3-6: validate the settings; each is inactive unless its option is given."""
    if args.label < 1:
        raise ValueError('The label must be a positive integer.')
    cap = args.memory_cap_mib
    if cap is not None and cap != MEMORY_CAP_MIB:
        raise ValueError('The runtime memory cap is 12,288 MiB (Section 7.2).')
    if cap is not None and plan['mode'] != 'coverage':
        raise ValueError('The memory watchdog applies to coverage-mode slots (E2).')
    if (cap is not None or args.e4_session) and sys.platform != 'win32':
        raise ValueError('The memory watchdog and the E4 session rules use the Windows API.')
    if args.e4_session and plan['mode'] != 'timing':
        raise ValueError('The E4 session rules apply to timing mode.')
    if args.perturbation is not None and plan['mode'] != 'coverage':
        raise ValueError('Perturbation pairs run in coverage mode.')
    if args.perturbation == 'P7' and args.engine != 'pyradiomics':
        raise ValueError('P7 perturbs the PyRadiomics internal shape crop only.')
    if (args.perturbation == 'P5') != (args.partner_map is not None):
        raise ValueError('A partner map is required for P5 and is used only by P5.')
    # The controller hashes the partner map once; each worker must read the same bytes.
    if args.partner_map_sha256 is not None and (args.worker_slot is None or args.partner_map is None):
        raise ValueError('--partner-map-sha256 is passed by the controller to its workers only.')
    if args.worker_slot is not None and args.partner_map is not None and args.partner_map_sha256 is None:
        raise ValueError('A worker reads the partner map only with the SHA-256 recorded by its controller.')
    args.partners = None
    if args.partner_map is not None:
        args.partners, observed = read_partner_map(args.partner_map, plan)
        if args.partner_map_sha256 is not None and observed != args.partner_map_sha256:
            raise ValueError('The partner map differs from the one recorded by the controller.')
        args.partner_map_sha256 = observed


def options_record(args):
    """run_metadata: which of the Section 1.4 options were active."""
    record = {'label': args.label, 'memory_cap_mib': args.memory_cap_mib, 'e4_session': args.e4_session,
              'perturbation': args.perturbation, 'partner_map_sha256': args.partner_map_sha256}
    if args.perturbation is not None:
        record['perturbation_definition'] = PERTURBATION_DEFINITIONS[args.perturbation]
        record['feature_input_grid'] = FEATURE_INPUT_GRIDS[args.engine]
        record['perturbation_outcomes'] = (
            'no partner, an empty partner or placed ROI (P5) or an offset that the integer storage type cannot '
            'hold (P2): not_constructible; an exception raised by the perturbation code: failed, reason code '
            'perturbation_hook_failed; a native failure under the perturbation: recorded per arm (native_arm_failed)')
    if args.memory_cap_mib is not None:
        record['memory_watchdog'] = {
            'cap_mib': MEMORY_CAP_MIB, 'sample_interval_seconds': MEMORY_SAMPLE_SECONDS,
            'tested_quantity': 'sum of PeakWorkingSetSize (GetProcessMemoryInfo) over the verified worker process '
                               'tree; a member that exited since the previous sample contributes its final value once',
            'tree_membership': 'a process listed as the child of a member is accepted only if, on its own handle, it '
                               'names that member as its parent and was created no earlier than it',
            'checks': ['every sample while the worker runs (the worker is terminated at once)',
                       'a final sample of the members still held after the worker process exited',
                       "the worker's own PeakWorkingSetSize (pair_peak_memory_after)"],
            'action': 'a cap exceedance found by any check: slot recorded as failed with reason code memory_cap'}
    if args.e4_session:
        record['e4_session_rules'] = {
            'power_step_seconds': E4_POWER_STEP_SECONDS, 'power_further_wait_seconds': E4_POWER_SETTLE_SECONDS,
            'idle_window_seconds': E4_IDLE_WINDOW_SECONDS, 'idle_threshold': E4_IDLE_THRESHOLD,
            'load_step_seconds': E4_LOAD_STEP_SECONDS, 'load_max_wait_seconds': E4_LOAD_MAX_WAIT_SECONDS,
            'load_step': 'a 5-s pause followed by a new 5-s idle window, so the load wait is at most 120 s',
            'idle_source': 'GetSystemTimes', 'power_source': 'GetSystemPowerStatus'}
    return record


def worker_options(args):
    """Worker command options; only those given to the controller with a non-default value."""
    options = ['--label', str(args.label)] if args.label != 1 else []
    if args.perturbation is not None:
        options += ['--perturbation', args.perturbation]
    if args.partner_map is not None:
        options += ['--partner-map', str(args.partner_map), '--partner-map-sha256', args.partner_map_sha256]
    return options


def emit(handle, record):
    handle.write(json.dumps(json_value(record), sort_keys=True, allow_nan=False)+'\n')
    handle.flush()


def identifier(value):
    if not isinstance(value, str) or not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_.-]{0,79}', value):
        raise ValueError('Use short public study identifiers, without paths or contacts.')
    return value


def validate_plan(plan):
    if plan.get('schema_version') != SCHEMA:
        raise ValueError('Unsupported operational benchmark plan.')
    mode, repeats = plan.get('mode'), plan.get('repeats')
    if mode not in ('coverage', 'timing'):
        raise ValueError('Specify coverage or timing mode explicitly.')
    if type(repeats) is not int or (mode == 'coverage' and repeats != 1) or \
            (mode == 'timing' and (repeats < 2 or repeats % 2)):
        raise ValueError('Coverage requires one pair; timing requires an even number of repeats, at least two.')
    warmup = 1 if mode == 'timing' else 0
    if type(plan.get('warmup_pairs_per_worker')) is not int or plan['warmup_pairs_per_worker'] != warmup or \
            type(plan.get('native_threads')) is not int or plan['native_threads'] != 1:
        raise ValueError('Mode-specific warmup count and one native thread are required.')
    timeout = plan.get('timeout_seconds_per_pair')
    if isinstance(timeout, bool) or not isinstance(timeout, (int, float)) or not 0 < timeout < 86400:
        raise ValueError('Supply a finite positive per-pair timeout below one day.')
    if (not plan.get('inputs') and not plan.get('selected_inputs')) or not plan.get('workflows'):
        raise ValueError('Specify inputs and native configurations before execution.')
    input_ids, workflow_ids = set(), set()
    for item in plan['inputs']:
        identity = identifier(item['id'])
        if identity in input_ids or item.get('modality') not in ('mr', 'ct', 'generic'):
            raise ValueError('Input identifiers must be unique and modalities explicit.')
        input_ids.add(identity)
        if item.get('kind') == 'synthetic':
            if isinstance(item.get('seed'), bool) or not isinstance(item.get('seed'), int):
                raise ValueError('A synthetic input requires an integer seed.')
            allowed = {'id', 'kind', 'modality', 'seed', 'collection', 'selection_rank'}
        elif item.get('kind') == 'image':
            if any(not re.fullmatch('[0-9a-f]{64}', str(item.get(key, '')))
                   for key in ('image_sha256', 'mask_sha256')):
                raise ValueError('Image inputs require frozen file hashes.')
            allowed = {'id', 'kind', 'modality', 'image_sha256', 'mask_sha256', 'collection', 'selection_rank'}
        else:
            raise ValueError('Unsupported input kind.')
        if set(item)-allowed:
            raise ValueError('Public input entries contain unsupported fields.')
        if 'collection' in item:
            identifier(item['collection'])
        if 'selection_rank' in item and (type(item['selection_rank']) is not int or item['selection_rank'] < 1):
            raise ValueError('Selection ranks must be positive integers.')
    for workflow in plan['workflows']:
        identity = identifier(workflow['id'])
        if identity in workflow_ids or set(workflow)-{'id', 'modalities', 'configs'}:
            raise ValueError('Workflow identifiers must be unique; fields are explicit.')
        workflow_ids.add(identity)
        if not workflow.get('modalities') or set(workflow['modalities'])-{'mr', 'ct', 'generic'}:
            raise ValueError('Workflow modalities must be specified.')
        if not workflow.get('configs') or set(workflow['configs'])-set(ENGINES):
            raise ValueError('Specify explicit native engine configurations.')
        for config in workflow['configs'].values():
            if not isinstance(config, dict):
                raise ValueError('A native configuration must be a dictionary.')
            encoded = json.dumps(config, allow_nan=False)
            if re.search(r'\\\\|[A-Za-z]:|file:|@|/', encoded):
                raise ValueError('Public configuration must not contain paths or contacts.')
    return plan


def planned_slots(plan, engine):
    """Deterministic order; timing repeats are exactly balanced within input/config."""
    slots = []
    for item in plan['inputs']:
        for workflow in plan['workflows']:
            if engine not in workflow['configs'] or item['modality'] not in workflow['modalities']:
                continue
            offset = int(hashlib.sha256((item['id']+'|'+workflow['id']).encode()).hexdigest(), 16) % 2
            for repeat in range(plan['repeats']):
                slots.append({'slot': len(slots), 'mode': plan['mode'], 'input_id': item['id'], 'source_kind': item['kind'],
                              'modality': item['modality'], 'engine': engine, 'workflow': workflow['id'],
                              'collection': item.get('collection', 'unspecified'),
                              'repeat': repeat, 'order': 'AB' if (repeat+offset) % 2 == 0 else 'BA',
                              'config_sha256': config_digest(workflow['configs'][engine])})
    return slots


def create_freeze(plan_path, environments, output_path, private_inputs=None, extra_files=()):
    """Write a new internal freeze; do not execute native extraction or decode images."""
    plan_path, output_path = Path(plan_path), Path(output_path)
    plan = validate_plan(json.loads(plan_path.read_text(encoding='utf-8')))
    engines = {engine for workflow in plan['workflows'] for engine in workflow['configs']}
    if output_path.exists() or not engines <= environments.keys():
        raise ValueError('Use a new freeze filename and specify every native environment.')
    for engine in engines:
        environment = environments[engine]
        if not environment.get('python') or not {engine, 'numpy', 'SimpleITK'} <= environment.get('packages', {}).keys():
            raise ValueError('A native environment specification is incomplete.')
    if any(item['kind'] == 'image' for item in plan['inputs']) and private_inputs is None:
        raise ValueError('Image inputs require a private manifest before freezing.')
    paths = REQUIRED_FREEZE_FILES | set(extra_files)
    hashes = {}
    for relative in sorted(paths):
        target = (ROOT/relative).resolve()
        if ROOT not in target.parents or not target.is_file():
            raise ValueError('Freeze entries must be existing repository files.')
        hashes[relative] = digest(target)
    freeze = {'schema_version': SCHEMA, 'mode': plan['mode'],
              'created_utc': datetime.now(timezone.utc).isoformat(),
              'analysis_role': 'prospectively_frozen_author_run_controlled_benchmark',
              'plan_sha256': digest(plan_path), 'environments': environments, 'files': hashes}
    if private_inputs is not None:
        freeze['private_inputs_sha256'] = digest(private_inputs)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open('x', encoding='utf-8', newline='\n') as handle:
        json.dump(freeze, handle, indent=2, sort_keys=True, allow_nan=False)
        handle.write('\n')
    return freeze


def verify_freeze(path, plan_path, private_inputs=None):
    freeze = json.loads(path.read_text(encoding='utf-8'))
    if freeze.get('schema_version') != SCHEMA or digest(plan_path) != freeze.get('plan_sha256'):
        raise ValueError('The operational plan is not bound to this freeze.')
    if not REQUIRED_FREEZE_FILES <= freeze.get('files', {}).keys():
        raise ValueError('The freeze omits required benchmark or checking sources.')
    for relative, expected in freeze['files'].items():
        target = (ROOT/relative).resolve()
        if ROOT not in target.parents or not target.is_file() or digest(target) != expected:
            raise ValueError('A required frozen source differs.')
    if private_inputs is not None and digest(private_inputs) != freeze.get('private_inputs_sha256'):
        raise ValueError('The private input manifest differs from the frozen manifest.')
    return freeze


def verify_environment(freeze, engine):
    environment = freeze.get('environments', {}).get(engine)
    if not environment or environment.get('python') != platform.python_version():
        raise ValueError('The Python environment differs from the frozen plan.')
    packages = environment.get('packages', {})
    if not {engine, 'numpy', 'SimpleITK'} <= packages.keys():
        raise ValueError('The freeze omits required native package versions.')
    if any(version(package) != expected for package, expected in packages.items()):
        raise ValueError('An installed package differs from its frozen version.')


def peak_memory():
    """Lifetime process high-water mark, never falsely attributed to one arm."""
    if sys.platform == 'win32':
        import ctypes
        from ctypes import wintypes
        class Counters(ctypes.Structure):
            _fields_ = [('cb', wintypes.DWORD), ('PageFaultCount', wintypes.DWORD),
                        *[(name, ctypes.c_size_t) for name in (
                            'PeakWorkingSetSize', 'WorkingSetSize', 'QuotaPeakPagedPoolUsage',
                            'QuotaPagedPoolUsage', 'QuotaPeakNonPagedPoolUsage', 'QuotaNonPagedPoolUsage',
                            'PagefileUsage', 'PeakPagefileUsage')]]
        kernel = ctypes.WinDLL('kernel32', use_last_error=True)
        psapi = ctypes.WinDLL('psapi', use_last_error=True)
        kernel.GetCurrentProcess.restype = wintypes.HANDLE
        psapi.GetProcessMemoryInfo.argtypes = (wintypes.HANDLE, ctypes.POINTER(Counters), wintypes.DWORD)
        psapi.GetProcessMemoryInfo.restype = wintypes.BOOL
        counters = Counters(); counters.cb = ctypes.sizeof(counters)
        if not psapi.GetProcessMemoryInfo(kernel.GetCurrentProcess(), ctypes.byref(counters), counters.cb):
            return {'bytes': None, 'method': 'windows_peak_working_set', 'available': False}
        return {'bytes': int(counters.PeakWorkingSetSize), 'method': 'windows_peak_working_set', 'available': True}
    import resource
    value = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    return {'bytes': int(value*(1 if sys.platform == 'darwin' else 1024)),
            'method': 'resource_ru_maxrss', 'available': True}


def load_pair(item, private_inputs):
    if item['kind'] == 'synthetic':
        return pair_synthetic(item['seed'])
    if private_inputs is None:
        raise ValueError('A private input manifest is required for image inputs.')
    locations = json.loads(private_inputs.read_text(encoding='utf-8'))[item['id']]
    paths = [Path(locations[key]) for key in ('image', 'mask')]
    if [digest(path) for path in paths] != [item['image_sha256'], item['mask_sha256']]:
        raise ValueError('Source input hashes differ from the frozen plan.')
    return tuple(sitk.ReadImage(str(path)) for path in paths)


def native_callbacks(engine, pair, modality, identity, config, label=1, perturbation=None):
    """Both arms include extractor construction/execution; input copies precede timing."""
    if engine == 'pyradiomics':
        from radiomics.featureextractor import RadiomicsFeatureExtractor
        from radaccord.pyradiomics import audit_pyradiomics
        def prepare():
            return tuple(sitk.Image(image) for image in pair)
        def direct(inputs):
            result = RadiomicsFeatureExtractor(deepcopy(config)).execute(*inputs, label=label)
            return {key: value for key, value in result.items() if not key.startswith('diagnostics_')}, None
        def audited(inputs):
            result = audit_pyradiomics(*inputs, config=deepcopy(config), label=label)
            return result['features'], result['report']
    else:
        from mirp import extract_features_and_images
        from radaccord.mirp import audit_mirp
        image, mask = mirp_objects(pair, modality, identity) if label == 1 else \
            mirp_label_objects(pair, modality, identity, label)
        def prepare():
            return deepcopy(image), deepcopy(mask)
        def direct(inputs):
            result = extract_features_and_images(image=inputs[0], mask=inputs[1], **deepcopy(config),
                export_features=True, export_images=True, write_features=False, write_images=False,
                image_export_format='native')
            if len(result) != 1:
                raise ValueError('The benchmark requires one native workflow per configuration.')
            return result[0][0], None
        def audited(inputs):
            result = audit_mirp(*inputs, config=deepcopy(config))
            return result['features'], result['report']
    callbacks = {'A': direct, 'B': audited}
    if perturbation is not None:
        callbacks = {arm: perturbation.wrap(arm, callback) for arm, callback in callbacks.items()}
    return prepare, callbacks


def feature_comparison(engine, baseline, audited):
    if engine == 'pyradiomics':
        missing = len(baseline.keys() ^ audited.keys())
        changed = sum(not np.array_equal(np.asarray(baseline[key]), np.asarray(audited[key]), equal_nan=True)
                      for key in baseline.keys() & audited.keys())
        details = {'missing_keys': missing, 'changed_shared_values': changed, 'affected_keys': missing+changed}
        return missing+changed == 0, feature_digest(baseline), feature_digest(audited), details
    import pandas as pd
    try:
        pd.testing.assert_frame_equal(baseline, audited, check_exact=True)
        equal = True
    except AssertionError:
        equal = False
    def record(table):
        numeric = table.select_dtypes(include=np.number)
        return feature_digest({str(column): numeric[column].iloc[0] for column in numeric})
    differences = abs(len(baseline.columns)-len(audited.columns))
    for index in range(min(len(baseline.columns), len(audited.columns))):
        try:
            pd.testing.assert_series_equal(baseline.iloc[:, index], audited.iloc[:, index], check_exact=True)
        except AssertionError:
            differences += 1
    details = {'affected_column_positions': differences, 'baseline_rows': len(baseline), 'observed_rows': len(audited),
               'scope': 'Full tables compared exactly; position counts include changed names, metadata and indices without exposing them.'}
    return equal, record(baseline), record(audited), details


def measure_pair(engine, pair, modality, identity, config, order, *, mode='timing', label=1, perturbation=None):
    prepare, callbacks = native_callbacks(engine, pair, modality, identity, config, label, perturbation)
    phase_name = 'measured' if mode == 'timing' else 'extractions'
    result = {'completed': False, 'mode': mode, 'warmup': {}, phase_name: {}, 'pair_peak_memory_before': peak_memory()}
    outputs = {}
    # Warm both arms once, in the reverse order; keep their timings separate.
    phases = [('warmup', order[::-1])] if mode == 'timing' else []
    for phase, sequence in phases+[(phase_name, order)]:
        warmup_outputs = {}
        for arm in sequence:
            try:
                inputs = prepare()
                started = time.perf_counter()
                features, report = callbacks[arm](inputs)
                seconds = time.perf_counter()-started
                result[phase][arm] = {'completed': True}
                if mode == 'timing':
                    result[phase][arm]['seconds'] = seconds
                if phase == phase_name:
                    outputs[arm] = features
                    if arm == 'B':
                        result['report'] = report
                else:
                    warmup_outputs[arm] = features
                del inputs, features, report
            except Exception as error:
                result[phase][arm] = {'completed': False, 'exception_type': type(error).__name__,
                                      'reason_code': 'native_arm_failed'}
                # Do not manufacture a measured pair after a failed warmup.
                if phase == 'warmup':
                    result['reason_code'] = 'warmup_incomplete'
                    result['pair_peak_memory_after'] = peak_memory()
                    return result
        if phase == 'warmup':
            equal, direct_values, observed_values, details = feature_comparison(
                engine, warmup_outputs['A'], warmup_outputs['B'])
            result['warmup_comparison'] = {'completed': True, 'native_values_unchanged': equal,
                                           'baseline_values': direct_values, 'observed_values': observed_values,
                                           'comparison_details': details}
            del warmup_outputs
    result['pair_peak_memory_after'] = peak_memory()
    if set(outputs) == {'A', 'B'}:
        equal, direct_values, observed_values, details = feature_comparison(engine, outputs['A'], outputs['B'])
        result.update(completed=True, native_values_unchanged=equal, baseline_values=direct_values,
                      observed_values=observed_values, comparison_details=details)
        if mode == 'timing':
            direct, audited = result['measured']['A']['seconds'], result['measured']['B']['seconds']
            result.update(baseline_seconds=direct, audited_seconds=audited,
                          absolute_overhead_seconds=audited-direct, paired_log_ratio=math.log(audited/direct))
    else:
        result['reason_code'] = 'measured_pair_incomplete' if mode == 'timing' else 'coverage_pair_incomplete'
    result['_native_outputs'] = outputs  # revision: taken out of the record by worker()
    return result


def constructed_correction_tasks(pair, label=1):
    """Owned identity tasks: shared shift or decoded intensity corruption, then restore.

    These are deliberately introduced faults, never independently discovered
    operational errors. The correct target is retained before candidate creation.
    """
    from run_sampling_study import from_sitk, declaration, source_geometry, activity
    from radaccord.numerics import verify_native_operation
    image, mask = pair
    source_pair = (sitk.Cast(image, sitk.sitkFloat64), sitk.Cast(mask == label, sitk.sitkUInt8))
    source, _ = from_sitk(source_pair)
    spec = declaration(np.eye(4), source.data.shape)
    spec['output_dtype'] = 'float64'
    records = []
    def observe(candidate_pair):
        candidate, paired = from_sitk(candidate_pair)
        return {'paired_geometry': paired, 'source_aware_geometry': source_geometry(source, candidate, spec),
                'radaccord': verify_native_operation(source, candidate, spec),
                'activity': activity(candidate, source), 'candidate': frame_record(candidate)}
    control = observe(tuple(sitk.Image(value) for value in source_pair))
    for mechanism in ('shared_origin_shift', 'decoded_intensity_offset'):
        candidate = tuple(sitk.Image(value) for value in source_pair)
        if mechanism == 'shared_origin_shift':
            for value in candidate:
                value.SetOrigin(tuple(np.asarray(value.GetOrigin())+np.asarray([7., 0., 0.])))
        else:
            candidate = (candidate[0]+2., candidate[1])
        before = observe(candidate)
        corrected = observe(tuple(sitk.Image(value) for value in source_pair))
        records.append({'mechanism': mechanism, 'case_kind': 'constructed_failure_and_declared_correction',
                        'declaration': spec, 'source': frame_record(source), 'valid_control': control,
                        'fault': before, 'correction': corrected,
                        'correction_action': 'restore_retained_identity_source',
                        'restored_declared_relationship': corrected['radaccord']['status'] == 'satisfied'})
    return records


def worker(args, plan, slot):
    item = next(value for value in plan['inputs'] if value['id'] == slot['input_id'])
    workflow = next(value for value in plan['workflows'] if value['id'] == slot['workflow'])
    record = dict(slot)
    native_outputs = {}
    perturbation = None if args.perturbation is None else Perturbation(args.perturbation, args.engine, args.label)
    try:
        pair = load_pair(item, args.private_inputs)
        if perturbation is not None:
            perturbation.load_partner(args.partners, plan, item, args.private_inputs)
        measured = measure_pair(args.engine, pair, item['modality'], item['id'],
                                workflow['configs'][args.engine], slot['order'], mode=plan['mode'],
                                label=args.label, perturbation=perturbation)
        native_outputs = measured.pop('_native_outputs', {})
        record.update(measured)
        # A single copy per input/engine: repeated timing pairs are not new fault cases.
        first = next(value for value in planned_slots(plan, args.engine) if value['input_id'] == item['id'])
        if plan['mode'] == 'coverage' and slot['slot'] == first['slot']:
            try:
                record['constructed_tasks'] = constructed_correction_tasks(pair, label=args.label)
            except Exception as error:
                record['constructed_tasks_error'] = {'reason_code': 'constructed_task_failed',
                                                      'exception_type': type(error).__name__}
    except PerturbationNotConstructible:
        record.update(completed=False, reason_code='not_constructible')
    except PerturbationHookFailure:
        record.update(completed=False, exception_type=perturbation.hook_failure['exception_type'],
                      reason_code='perturbation_hook_failed')
    except Exception as error:
        record.update(completed=False, exception_type=type(error).__name__, reason_code='benchmark_worker_failed')
    if perturbation is not None:
        record['revision_perturbation'] = perturbation.record()
    if args.label != 1:
        record['revision_label'] = args.label
    record['revision_environment'] = args.environment_gate
    record['revision_imports'] = args.import_locations
    if args.vector_dir is not None:
        if not native_outputs:
            record['native_vectors'] = {'completed': False, 'reason_code': 'no_native_outputs'}
        else:
            try:
                record['native_vectors'] = write_native_vectors(args.vector_dir, slot, native_outputs, record)
            except Exception as error:
                record['native_vectors'] = {'completed': False, 'reason_code': 'native_vectors_failed',
                                            'exception_type': type(error).__name__}
    temporary = args.worker_result.with_suffix('.tmp')
    temporary.write_text(json.dumps(json_value(record), sort_keys=True, allow_nan=False)+'\n', encoding='utf-8')
    temporary.replace(args.worker_result)


def distribution(values):
    values = [float(value) for value in values if value is not None and math.isfinite(value)]
    if not values:
        return {'n': 0, 'median': None, 'q1': None, 'q3': None}
    q1, median, q3 = np.percentile(values, [25, 50, 75])
    return {'n': len(values), 'median': float(median), 'q1': float(q1), 'q3': float(q3)}


def summarize(rows, mode='timing'):
    if mode not in ('coverage', 'timing') or any(row.get('mode', mode) != mode for row in rows):
        raise ValueError('Coverage and timing must be summarized separately.')
    groups = {}
    for row in rows:
        key = (row['input_id'], row['workflow'])
        groups.setdefault(key, []).append(row)
    volumes = []
    for (input_id, workflow), values in sorted(groups.items()):
        complete = [row for row in values if row.get('completed')]
        record = {'input_id': input_id, 'workflow': workflow, 'planned': len(values),
                  'completed': len(complete), 'unchanged': sum(row.get('native_values_unchanged', False) for row in complete),
                  'orders': {order: sum(row['order'] == order for row in values) for order in ('AB', 'BA')}}
        if mode == 'timing':
            for metric in ('baseline_seconds', 'audited_seconds', 'absolute_overhead_seconds', 'paired_log_ratio'):
                record[metric] = distribution(row.get(metric) for row in complete)
        record['pair_lifetime_peak_bytes'] = distribution(
            row.get('pair_peak_memory_after', {}).get('bytes') for row in complete)
        record['relationship_outcomes'] = {state: sum(row.get('report', {}).get('status') == state for row in complete)
                                           for state in STATES}
        volumes.append(record)
    tasks = [task for row in rows for task in row.get('constructed_tasks', [])]
    constructed = {'recorded_tasks': len(tasks),
                   'active_faults': sum(task['fault']['activity']['active'] for task in tasks),
                   'restored_relationships': sum(task['restored_declared_relationship'] for task in tasks),
                   'task_errors': sum('constructed_tasks_error' in row for row in rows),
                   'comparators': {}}
    for comparator in ('paired_geometry', 'source_aware_geometry', 'radaccord'):
        constructed['comparators'][comparator] = {
            condition: {state: sum(task[condition][comparator]['status'] == state for task in tasks)
                        for state in STATES}
            for condition in ('valid_control', 'fault', 'correction')}
    return {'mode': mode, 'planned': len(rows), 'completed': sum(row.get('completed', False) for row in rows),
            'unchanged': sum(row.get('native_values_unchanged', False) for row in rows),
            'volume_workflow_summaries': volumes,
            'constructed_tasks': constructed,
            'memory_scope': 'Process lifetime high-water mark including both arms and any warmup; not per-arm incremental memory.',
            'inference_scope': ('Descriptive within-volume paired timing; repeats are not independent volumes or participants.'
                                if mode == 'timing' else 'Coverage and exact-output preservation; no overhead estimate.')}


def run_controller(args, plan, freeze):
    slots = planned_slots(plan, args.engine)
    if args.output.exists() or args.private_log_dir.exists():
        raise ValueError('Specify new output/log directories and at least one applicable workflow.')
    public, private = args.output.resolve(), args.private_log_dir.resolve()
    if public == private or public in private.parents or private in public.parents:
        raise ValueError('Public output and private logs must use separate, non-nested directories.')
    vectors = args.vector_dir.resolve() if args.vector_dir is not None else None
    if (ROOT/'results'/'revision_2026_12').resolve() not in public.parents:
        raise ValueError('Revision output must lie under results/revision_2026_12/.')
    for location in (private, vectors):
        if location is not None and (location == ROOT or ROOT in location.parents):
            raise ValueError('Private logs and native vectors must lie outside the repository.')
    if vectors is not None and (vectors.exists() or vectors == private or private in vectors.parents
                                or vectors in private.parents):
        raise ValueError('Specify a new native-vector directory, separate from the private logs.')
    timeout = plan['timeout_seconds_per_pair'] if args.timeout_seconds is None else args.timeout_seconds
    args.output.mkdir(parents=True); args.private_log_dir.mkdir(parents=True)
    if vectors is not None:
        vectors.mkdir(parents=True)
    (args.output/'planned_slots.json').write_text(json.dumps(slots, indent=2)+'\n', encoding='utf-8')
    started = datetime.now(timezone.utc).isoformat()
    metadata = {'schema_version': SCHEMA, 'mode': plan['mode'], 'engine': args.engine,
                'planned': len(slots), 'started_utc': started, 'plan_sha256': digest(args.plan),
                'freeze_sha256': digest(args.freeze)}
    metadata['revision'] = {'protocol_id': REVISION_PROTOCOL_ID, 'label': REVISION_LABEL,
                            'harness': Path(__file__).resolve().relative_to(ROOT).as_posix(),
                            'harness_sha256': digest(Path(__file__).resolve()),
                            'revision_freeze_sha256': digest(args.revision_freeze),
                            'environment': args.environment_gate, 'checker': args.checker_gate,
                            'frozen_helpers': args.frozen_helper_gate,
                            'imports': args.import_locations, 'timeout_seconds_per_pair': timeout,
                            'native_vectors_retained': vectors is not None, 'options': options_record(args)}
    if args.e4_session:
        metadata['revision']['e4_host'] = host_record()
    (args.output/'run_metadata.json').write_text(json.dumps(metadata, indent=2)+'\n', encoding='utf-8')
    rows = []
    with (args.output/'cases.jsonl').open('w', encoding='utf-8', newline='\n') as ledger, \
            (args.output/'attempt_starts.jsonl').open('w', encoding='utf-8', newline='\n') as starts:
        for slot in slots:
            record = dict(slot)
            result_path = args.private_log_dir/f"{slot['slot']:05d}.json"
            command = [sys.executable, '-I', '-B', '-X', 'utf8', str(Path(__file__).resolve()), '--engine', args.engine,
                       '--plan', str(args.plan), '--freeze', str(args.freeze),
                       '--worker-slot', str(slot['slot']), '--worker-result', str(result_path)]
            if args.private_inputs is not None:
                command.extend(['--private-inputs', str(args.private_inputs)])
            command.extend(['--revision-freeze', str(args.revision_freeze)])
            if args.vector_dir is not None:
                command.extend(['--vector-dir', str(args.vector_dir)])
            command.extend(worker_options(args))
            gate = None
            if args.e4_session:
                gate, power_before = e4_launch_gate(lambda event: emit(sys.stdout, {
                    'engine': args.engine, 'slot': slot['slot'], 'e4_session': event}))
            else:
                power_before = power_state()
            watchdog = None if args.memory_cap_mib is None else MemoryWatchdog(args.memory_cap_mib)
            start = time.perf_counter()
            emit(starts, {**slot, 'attempt_started_utc': datetime.now(timezone.utc).isoformat()})
            with (args.private_log_dir/f"{slot['slot']:05d}.log").open('wb') as log:
                try:
                    if watchdog is None:
                        process = subprocess.run(command, stdout=log, stderr=subprocess.STDOUT,
                            timeout=timeout, check=False)
                    else:
                        process = watchdog.run(command, log, timeout)
                    # Section 7.2, stricter reading: a working set found above the cap after the worker
                    # exited (final sample, or the worker's own peak) is a memory_cap failure as well.
                    if watchdog is not None and watchdog.record['cap_exceeded']:
                        record.update(completed=False, reason_code='memory_cap')
                    elif process.returncode == 0 and result_path.is_file():
                        payload = json.loads(result_path.read_text(encoding='utf-8'))
                        if any(payload.get(key) != value for key, value in slot.items()):
                            raise ValueError('The worker record does not match its planned slot.')
                        if watchdog is not None:
                            watchdog.check_reported_peak(payload)
                        if watchdog is not None and watchdog.record['cap_exceeded']:
                            record.update(completed=False, reason_code='memory_cap')
                        else:
                            record = payload
                    else:
                        record.update(completed=False, reason_code='worker_incomplete', worker_exit_code=process.returncode)
                except subprocess.TimeoutExpired:
                    record.update(completed=False, reason_code='worker_timeout')
                except (OSError, ValueError):
                    record.update(completed=False, reason_code='worker_record_unavailable')
            if args.label != 1:
                record['revision_label'] = args.label
            record['worker_wall_seconds'] = time.perf_counter()-start
            record['revision_worker_window'] = {'power_before': power_before, 'power_after': power_state()}
            if watchdog is not None:
                record['revision_memory_watchdog'] = watchdog.record
            if gate is not None:
                record['revision_e4_session'] = e4_pair_record(gate, record['revision_worker_window']['power_after'])
            rows.append(record); emit(ledger, record)
            emit(sys.stdout, {'engine': args.engine, 'retained_slots': len(rows), 'planned_slots': len(slots)})
    summary = {'schema_version': SCHEMA, 'analysis_role': 'controlled_operational_benchmark',
               'engine': args.engine, 'engine_version': version(args.engine),
               'python_version': platform.python_version(), 'numpy_version': np.__version__,
               'started_utc': started, 'finished_utc': datetime.now(timezone.utc).isoformat(),
               'plan_sha256': digest(args.plan), 'freeze_sha256': digest(args.freeze),
               'records_sha256': digest(args.output/'cases.jsonl'), **summarize(rows, plan['mode'])}
    windows = [row['revision_worker_window'] for row in rows]
    vector_records = [row.get('native_vectors', {}) for row in rows]
    summary['revision'] = {**metadata['revision'],
                           'workers_with_ac_line_not_online': sum(
                               any(window[key].get('ac_line') != 'online' for key in ('power_before', 'power_after'))
                               for window in windows),
                           'native_vectors_completed': sum(bool(value.get('completed')) for value in vector_records),
                           'native_vector_arms_reproducing_record_digest': sum(
                               arm.get('digest_equals_record') is True
                               for value in vector_records for arm in value.get('arms', {}).values())}
    if args.memory_cap_mib is not None:
        watched = [row['revision_memory_watchdog'] for row in rows]
        summary['revision']['memory_watchdog'] = {
            'memory_cap_slots': sum(row.get('reason_code') == 'memory_cap' for row in rows),
            'terminated_while_running': sum(value['terminated'] for value in watched),
            'found_after_exit': sum(value['cap_check'] in ('final_sample_after_exit', 'worker_reported_peak')
                                    for value in watched),
            'slots_with_incomplete_samples': sum(value['incomplete_samples'] > 0 for value in watched),
            'rejected_candidates': sum(value['rejected_candidates'] for value in watched)}
    if args.perturbation is not None:
        records = [row.get('revision_perturbation', {}) for row in rows]
        summary['revision']['perturbation_slots'] = {
            'not_constructible': sum(row.get('reason_code') == 'not_constructible' for row in rows),
            'hook_failed': sum(row.get('reason_code') == 'perturbation_hook_failed' for row in rows),
            'active': sum(value.get('active') is True for value in records),
            'active_in_both_arms': sum(all(arm.get('active') for arm in value.get('arms', {}).values())
                                       and bool(value.get('arms')) for value in records)}
    if args.e4_session:
        sessions = [row['revision_e4_session'] for row in rows]
        summary['revision']['e4_session'] = {
            'pairs_power_compromised': sum(value['power_compromised'] for value in sessions),
            'pairs_background_load_flagged': sum(value['background_load_flagged'] for value in sessions),
            'launches_refused_not_on_ac': sum(value['battery_refusals'] for value in sessions),
            'power_waited_seconds': sum(value['power_waited_seconds'] for value in sessions),
            'load_waited_seconds': sum(value['load_waited_seconds'] for value in sessions),
            'load_wait_wall_seconds': sum(value['load_wait_wall_seconds'] for value in sessions)}
    (args.output/'summary.json').write_text(json.dumps(json_value(summary), indent=2, allow_nan=False)+'\n', encoding='utf-8')
    return summary


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--engine', required=True, choices=ENGINES)
    parser.add_argument('--plan', required=True, type=Path)
    parser.add_argument('--freeze', required=True, type=Path)
    parser.add_argument('--private-inputs', type=Path)
    parser.add_argument('--output', type=Path)
    parser.add_argument('--private-log-dir', type=Path)
    parser.add_argument('--worker-slot', type=int)
    parser.add_argument('--worker-result', type=Path)
    parser.add_argument('--revision-freeze', type=Path, default=REVISION_FREEZE)
    parser.add_argument('--vector-dir', type=Path)
    parser.add_argument('--timeout-seconds', type=float)
    parser.add_argument('--label', type=int, default=1)
    parser.add_argument('--memory-cap-mib', type=float)
    parser.add_argument('--e4-session', action='store_true')
    parser.add_argument('--perturbation', choices=PERTURBATIONS)
    parser.add_argument('--partner-map', type=Path)
    parser.add_argument('--partner-map-sha256')
    args = parser.parse_args(argv)
    if interpreter_gate():
        raise ValueError('The interpreter does not meet Section 1.2 (python -I -B -X utf8, PYTHONDONTWRITEBYTECODE=1).')
    plan = validate_plan(json.loads(args.plan.read_text(encoding='utf-8')))
    freeze = verify_freeze(args.freeze, args.plan, args.private_inputs)
    # Revision gates (Sections 1.2 and 1.3) replace verify_environment(freeze, args.engine).
    args.checker_gate = checker_hash_gate(args.revision_freeze)
    args.frozen_helper_gate = frozen_helper_gate(args.revision_freeze)
    args.environment_gate = revision_environment_gate(args.revision_freeze, args.engine)
    args.import_locations = import_locations()
    if args.timeout_seconds is not None and not 0 < args.timeout_seconds < 86400:
        raise ValueError('Supply a finite positive per-pair timeout below one day.')
    revision_options(args, plan)
    if any(item['kind'] == 'image' for item in plan['inputs']) and args.private_inputs is None:
        raise ValueError('Image inputs require the frozen private manifest.')
    if args.worker_slot is not None:
        slots = planned_slots(plan, args.engine)
        if args.worker_result is None or not 0 <= args.worker_slot < len(slots):
            raise ValueError('Invalid worker slot.')
        worker(args, plan, slots[args.worker_slot])
    else:
        if args.output is None or args.private_log_dir is None:
            raise ValueError('Public output and private log directories are required.')
        run_controller(args, plan, freeze)


if __name__ == '__main__':
    try:
        main()
    except Exception as error:
        # Do not echo exception text, argparse input filenames, or native traces.
        print(json.dumps({'completed': False, 'reason_code': 'benchmark_preflight_failed',
                          'exception_type': type(error).__name__}), flush=True)
        raise SystemExit(2)
