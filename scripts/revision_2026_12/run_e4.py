"""E4: timing at scale (REVISION_PROTOCOL.md Section 9), launcher.

E4 runs alone, in a dedicated session on AC power (Sections 1.5 item 5, 4 step 9 and 9.1). Every
pre-start check runs before anything is written to the E4 output folders. A refused launch writes
only a private refusal record (REVPRIV/E4_refused_launches/) and does not block a later launch; the
run record counts the earlier refusals. The launcher refuses unless:
  * no other E4 launcher holds the attempt lock (REVPRIV/E4_attempt.lock; the operating system
    releases it when its holder ends, however it ends);
  * the E4 output folders are new (first attempt), or the technical-retry conditions below hold;
  * the analysis cut-off recorded in the freeze record (Section 4) has not passed;
  * the launcher runs with python -I -B -X utf8 (Section 1.2) in ENV_PYR;
  * GetSystemPowerStatus reports the AC line online;
  * the E0 gate of Section 4 has passed (the freeze record's E0 verdict PASS with 144/144 slots, and
    REVPRIV/replay/replay_gate.json has the SHA-256 bound in the freeze);
  * preflight() passes (Sections 1.2, 1.3, 1.4 and 14) for ENV_PYR, ENV_MIRP_B and ENV_TOOLS, with the
    E4 execution code, the analysis code and the self-test committed;
  * no other Python process runs on the host (the exclusive-host rule; the idle-fraction rule alone
    would not detect one or two concurrent single-threaded experiments on a host with many logical
    processors). Excluded are the launcher, its descendants and its parent when that parent is the
    virtual-environment interpreter that started the launcher (same file as sys.executable); any
    other Python process counts, a Python ancestor further up included;
  * everything the run needs can be built in memory: the frozen
    protocol/prospective_operational/coverage_plan.json has its frozen SHA-256, the private manifest
    PRIV/cropped_inputs.json (frozen, read only) has the SHA-256 bound in the source plan's
    provenance, the timing plan validates, the environment specifications are complete, every file
    the freeze binds exists, and the E4c throughput plan follows.
Only then does the launcher create the E4 folders and run, in this order:
  1. preflight.json; the timing plan (Section 9.1): every input and every workflow configuration of
     the frozen coverage plan, that is the 24 frozen crops with the identity, linear 1.5 mm and cubic
     2 mm configurations, in mode timing with repeats 2 (one AB and one BA measured pair per cell),
     one reverse-order warm-up pair per worker, one native thread and 300 s per worker. It is frozen
     with the harness's create_freeze, which binds the private manifest and the E4 code. The E4c
     throughput plan follows. Both plans and the freeze are hashed into plan/plan_record.json, and
     run_record_start.json (status started) is written, before the first worker;
  2. the timing run: one revision-harness controller per engine with --e4-session, serially,
     PyRadiomics in ENV_PYR and then MIRP in ENV_MIRP_B. The slot order within each controller is the
     harness's planned_slots(); every worker runs its warm-up pair and one measured pair; the native
     vectors are kept privately (Section 1.4 item 2);
  3. the E4c throughput batches (e4_throughput.py);
  4. run_record.json, with the host record of revision_harness.host_record().
Exclusive-host evidence after the launch: the number of Python processes running outside this run is
recorded before each stage and at the end, and a monitor thread takes a process snapshot every 15 s
from the first controller to the end of E4c. Each change of the set of outside Python processes
(process id and image name) is appended to the public host_monitor.jsonl; the analysis marks the
pairs and batches whose time window meets an interval with such a process (descriptive).
Every child process (controllers, E4c jobs) is assigned to a Windows job object with
JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE as soon as it is created, so no child outlives the launcher. While
E4 runs, the launcher asks Windows not to enter sleep because of inactivity (SetThreadExecutionState).
Child processes inherit no PYTHON* variable except PYTHONDONTWRITEBYTECODE=1, and one native thread.
Their working directory is a new, empty private folder, so a stray file written by a native library
is visible. There is no automatic retry: a controller or batch that fails keeps its records and the
remaining stages still run. The run record's status is completed, completed_with_stage_failures (a
timing controller that exited with a code other than 0 or could not be started, or an E4c stage that
did not complete) or interrupted_or_failed (an exception in the launcher; the records written so far
are kept). If the launcher itself ends without writing run_record.json (host restart, power loss),
the attempt keeps run_record_start.json and every ledger as written, and the analysis reports its
started_without_record and unstarted slots; such an attempt is never resumed.

Technical retry (Section 1.5 item 2): --technical-retry N --retry-reason TEXT runs E4 again after an
infrastructure failure unrelated to any unit, with identical inputs, code and configuration, into
results/revision_2026_12/E4/technical_retry_N/ and REVPRIV/E4/technical_retry_N/. It refuses unless
the first attempt's folders, plans and start record exist (they are never changed), retries 1 to N-1
exist, the previous attempt did not complete, the reason is given as plain text (no path), the plans
rebuilt now are byte-identical to the first attempt's, and the first attempt's freeze still verifies
(plan, private manifest and every bound file unchanged) with the same environment inventories. The
retry runs on byte-identical copies of the first attempt's plans and freeze, and every record it
writes carries the attempt label 'technical retry N'. The first attempt is retained and reported.

Public, path-free outputs: results/revision_2026_12/E4/ (preflight.json, plan/, run_record_start.json,
timing/<engine>/, throughput/, host_monitor.jsonl, run_record.json). Private outputs: REVPRIV/E4/
(controller output, worker logs, native vectors, job records, records with paths). The analysis
(analysis/e4_analysis.py, ENV_TOOLS) runs after the launcher has finished.

    <ENV_PYR> -I -B -X utf8 scripts/revision_2026_12/run_e4.py --roots <REVPRIV/roots.json>
    <ENV_PYR> -I -B -X utf8 scripts/revision_2026_12/run_e4.py --roots <REVPRIV/roots.json> \\
        --technical-retry 1 --retry-reason "host restart during the MIRP timing controller"
"""
import sys

if __name__ == '__main__' and not (sys.flags.isolated and sys.flags.dont_write_bytecode and sys.flags.utf8_mode):
    raise SystemExit('Run with python -I -B -X utf8 (Section 1.2: isolated mode, no __pycache__).')

import argparse  # noqa: E402
from copy import deepcopy  # noqa: E402
from dataclasses import dataclass  # noqa: E402
from datetime import datetime, timezone  # noqa: E402
import hashlib  # noqa: E402
import json  # noqa: E402
import os  # noqa: E402
from pathlib import Path  # noqa: E402
import re  # noqa: E402
import subprocess  # noqa: E402
import threading  # noqa: E402
import time  # noqa: E402

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import revision_harness as harness  # noqa: E402
import e4_throughput  # noqa: E402
from preflight import LABEL, ROOT, preflight, sha256_file  # noqa: E402

EXPERIMENT = 'E4'
ENVIRONMENTS = {'pyradiomics': 'ENV_PYR', 'mirp': 'ENV_MIRP_B'}
ANALYSIS_ENVIRONMENT = 'ENV_TOOLS'
SOURCE_PLAN = ROOT/'protocol'/'prospective_operational'/'coverage_plan.json'
SOURCE_PLAN_SHA256 = '5cb2e34b41c2217f8dea91ddabd411f05478702b75222d530319826f0003a983'
EXPECTED_SOURCES = {'Task02_Heart': 12, 'Task06_Lung': 12}
TIMING_SETTINGS = {'mode': 'timing', 'repeats': 2, 'warmup_pairs_per_worker': 1, 'native_threads': 1,
                   'timeout_seconds_per_pair': 300}
WORKFLOW_KINDS = ('identity', 'linear_1p5', 'cubic_2')
COPIED_FIELDS = ('inputs', 'selected_inputs', 'workflows', 'selected_volume_slots', 'source_eligible_volume_slots',
                 'prepared_volume_slots')
CODE_FILES = ('run_e4.py', 'e4_throughput.py', 'e4_throughput_worker.py', 'timing_model.py',
              'analysis/e4_analysis.py', 'analysis/e4_complexity.json', 'analysis/e4_complexity.md', 'selftest_e4.py',
              'revision_harness.py', 'revision_harness.diff', 'preflight.py')
FREEZE_EXTRA_FILES = tuple(f'scripts/revision_2026_12/{name}' for name in CODE_FILES) + (
    'protocol/prospective_operational/coverage_plan.json', 'protocol/prospective_host.json',
    'protocol/revision_2026-12/REVISION_PROTOCOL.md', 'protocol/revision_2026-12/revision_protocol.json',
    'protocol/revision_2026-12/revision_freeze.json')
PLAN_FILES = ('timing_plan.json', 'timing_freeze.json', 'throughput_plan.json')
MONITOR_SECONDS = 15.
RETRY_REASON = re.compile(r"[A-Za-z0-9 .,;:()'-]{10,300}")
FREEZE_FORMAT_NOTE = ('timing_freeze.json is written by the frozen harness function create_freeze in its frozen format: it '
                      'carries no label, and its analysis_role field holds the frozen harness string. The ledgers under '
                      'timing/ have the frozen harness formats as well. The label of Section 0.2 for these files is '
                      'carried by this record, run_record_start.json, run_record.json and results/revision_2026_12/'
                      'README.md.')


def utc_now():
    return datetime.now(timezone.utc)


@dataclass
class Setup:
    """Locations and settings of one E4 launch; production_setup() gives the protocol values."""
    roots_path: Path
    public_base: Path
    private_base: Path
    refusal_dir: Path
    source_plan: Path
    source_plan_sha256: object
    manifest: Path
    manifest_label: str
    expected_sources: dict
    interpreters: dict
    controller_script: Path
    pools: tuple
    job_timeout: float
    host_check: object = None  # callable returning the Python processes outside this run
    e0_record: Path = None     # REVPRIV/replay/replay_gate.json
    lock_path: Path = None     # REVPRIV/E4_attempt.lock
    attempt: int = 0           # 0: the first attempt; N: technical retry N
    first_public_base: Path = None   # the first attempt's folders (default: public_base, private_base)
    first_private_base: Path = None
    retry_reason: str = None
    clock: object = None       # callable returning the current UTC time (default utc_now)
    monitor_seconds: float = MONITOR_SECONDS
    load_times: object = None  # GetSystemTimes replacement for the E4c load sampler (default: the real function)


def attempt_label(number):
    return e4_throughput.FIRST_ATTEMPT if number == 0 else f'technical retry {number}'


def production_setup(roots_path, retry=0, reason=None):
    roots = json.loads(Path(roots_path).read_text(encoding='utf-8'))
    revpriv = Path(roots['roots']['REVPRIV'])
    first_public, first_private = ROOT/'results'/'revision_2026_12'/EXPERIMENT, revpriv/EXPERIMENT
    folder = f'technical_retry_{retry}'
    return Setup(roots_path=Path(roots_path), public_base=first_public/folder if retry else first_public,
                 private_base=first_private/folder if retry else first_private,
                 refusal_dir=revpriv/'E4_refused_launches', source_plan=SOURCE_PLAN, source_plan_sha256=SOURCE_PLAN_SHA256,
                 manifest=Path(roots['roots']['PRIV'])/'cropped_inputs.json',
                 manifest_label='PRIV/cropped_inputs.json (frozen, read only)', expected_sources=dict(EXPECTED_SOURCES),
                 interpreters={engine: Path(roots['environments'][name]) for engine, name in ENVIRONMENTS.items()},
                 controller_script=HERE/'revision_harness.py', pools=e4_throughput.POOLS,
                 job_timeout=e4_throughput.JOB_TIMEOUT_SECONDS, host_check=foreign_python_processes,
                 e0_record=revpriv/'replay'/'replay_gate.json', lock_path=revpriv/'E4_attempt.lock', attempt=retry,
                 first_public_base=first_public, first_private_base=first_private, retry_reason=reason)


def attempt_folders(setup, number):
    """(public, private) folders of attempt number of this setup (0: the first attempt)."""
    public = setup.first_public_base or setup.public_base
    private = setup.first_private_base or setup.private_base
    if number == 0:
        return public, private
    return public/f'technical_retry_{number}', private/f'technical_retry_{number}'


def e0_gate(path):
    """Section 4, step 9: E0 passed (freeze record: verdict PASS, 144/144, record SHA-256 bound)."""
    record = harness.revision_freeze_record(harness.REVISION_FREEZE)['e0_record']
    checks = {'verdict_pass': record.get('verdict') == 'PASS',
              'slots_144_of_144': record.get('slots_passing_all_checks') == 144 and record.get('slots_total') == 144,
              'record_sha256_equals_freeze': path is not None and Path(path).is_file()
              and sha256_file(path) == record.get('sha256')}
    return {'record': 'REVPRIV/replay/replay_gate.json', 'sha256': record.get('sha256'), 'checks': checks,
            'passed': all(checks.values())}


def analysis_cutoff():
    """Section 4: the analysis cut-off recorded in the freeze record ('YYYY-MM-DD hh:mm UTC'), as a UTC time."""
    text = harness.revision_freeze_record(harness.REVISION_FREEZE)['analysis_cutoff']['utc']
    return datetime.strptime(text, '%Y-%m-%d %H:%M UTC').replace(tzinfo=timezone.utc)


def interpreter_flags():
    return {'isolated': bool(sys.flags.isolated), 'dont_write_bytecode': bool(sys.flags.dont_write_bytecode),
            'utf8_mode': bool(sys.flags.utf8_mode)}


def process_table():
    """{pid: (parent pid, image name)} of all processes, from one Toolhelp32 snapshot (e4_throughput)."""
    return e4_throughput.windows_processes()


def image_path(pid):
    """Full image path of a process (QueryFullProcessImageNameW), or None if it cannot be read."""
    if sys.platform != 'win32':
        return None
    import ctypes
    from ctypes import wintypes
    kernel = ctypes.WinDLL('kernel32', use_last_error=True)
    kernel.OpenProcess.argtypes = (wintypes.DWORD, wintypes.BOOL, wintypes.DWORD)
    kernel.OpenProcess.restype = wintypes.HANDLE
    kernel.QueryFullProcessImageNameW.argtypes = (wintypes.HANDLE, wintypes.DWORD, wintypes.LPWSTR,
                                                  ctypes.POINTER(wintypes.DWORD))
    kernel.QueryFullProcessImageNameW.restype = wintypes.BOOL
    kernel.CloseHandle.argtypes = (wintypes.HANDLE,)
    handle = kernel.OpenProcess(0x1000, False, pid)  # PROCESS_QUERY_LIMITED_INFORMATION
    if not handle:
        return None
    try:
        size = wintypes.DWORD(32768)
        buffer = ctypes.create_unicode_buffer(size.value)
        return buffer.value if kernel.QueryFullProcessImageNameW(handle, 0, buffer, ctypes.byref(size)) else None
    finally:
        kernel.CloseHandle(handle)


def same_file(first, second):
    try:
        return os.path.samefile(first, second)
    except (OSError, TypeError, ValueError):
        return False


def launcher_redirector(table, own, interpreter=None, path_of=image_path):
    """The launcher's parent if it is the virtual-environment interpreter that started the launcher, else None.

    On Windows a virtual-environment python.exe starts the base interpreter as its child and waits for
    it; sys.executable names that python.exe. The parent counts as this redirector only if its image
    name starts with 'python' and its full image path is the same file as the interpreter.
    """
    parent = table.get(own, (None, ''))[0]
    if parent is None or parent == own or parent not in table or not table[parent][1].lower().startswith('python'):
        return None
    path = path_of(parent)
    return parent if path is not None and same_file(path, interpreter or sys.executable) else None


def foreign_python_processes(table=None, own=None, redirector='detect'):
    """Python interpreter processes outside this run (exclusive-host rule).

    A process counts when its image name starts with 'python' (python.exe, pythonw.exe, python3.exe).
    Excluded are the launcher itself, its descendants and its virtual-environment redirector (the
    parent, detected from its image path for a live snapshot, or given). Every other Python process
    counts, also a Python ancestor further up (for example a Python-hosted shell or task runner that
    started the launch). Returns [{'pid', 'image'}], sorted by pid.
    """
    live = table is None
    table = process_table() if live else table
    own = os.getpid() if own is None else own
    if redirector == 'detect':
        redirector = launcher_redirector(table, own) if live else None
    excluded = {own} | ({redirector} if redirector is not None else set())
    children = {}
    for child, (parent, _) in table.items():
        if child != parent:
            children.setdefault(parent, []).append(child)
    pending = [own]
    while pending:
        pid = pending.pop()
        for child in children.get(pid, []):
            if child not in excluded:
                excluded.add(child)
                pending.append(child)
    return [{'pid': pid, 'image': name} for pid, (_, name) in sorted(table.items())
            if pid not in excluded and name.lower().startswith('python')]


class AttemptLock:
    """An exclusive lock on REVPRIV/E4_attempt.lock, held by a launcher from before its checks until its run record
    is written. The operating system releases it when the holding process ends, also on a hard termination, so a
    technical retry can never start beside a live launcher of an earlier attempt."""

    def __init__(self, path):
        self.path = Path(path)
        self.handle = None

    def acquire(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        handle = open(self.path, 'a+b')
        try:
            handle.seek(0)
            if sys.platform == 'win32':
                import msvcrt
                msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl
                fcntl.flock(handle.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            handle.close()
            return False
        self.handle = handle
        return True

    def release(self):
        if self.handle is None:
            return
        try:
            self.handle.seek(0)
            if sys.platform == 'win32':
                import msvcrt
                msvcrt.locking(self.handle.fileno(), msvcrt.LK_UNLCK, 1)
            else:
                import fcntl
                fcntl.flock(self.handle.fileno(), fcntl.LOCK_UN)
        except OSError:
            pass
        finally:
            self.handle.close()
            self.handle = None


class HostMonitor:
    """Process snapshots from the first controller to the end of E4c (exclusive-host evidence, Section 9.1).

    A daemon thread calls the exclusive-host check every interval seconds. host_monitor.jsonl (public;
    process ids and image names only) receives a line for the first snapshot, for every snapshot whose
    set of outside Python processes differs from the previous one (a failed snapshot is an unknown
    set, null) and a final line with the counts when the monitor stops. Every line is flushed when
    written, so an interrupted run keeps them.
    """

    def __init__(self, path, check, interval, attempt):
        self.path, self.check, self.interval, self.attempt = Path(path), check, float(interval), attempt
        self.stopping = threading.Event()
        self.thread = self.handle = None
        self.snapshots = self.failures = self.changes = self.with_outside = 0
        self.previous = 'none'

    def write(self, value):
        self.handle.write(json.dumps(harness.json_value({'label': LABEL, 'attempt': self.attempt, **value}),
                                     sort_keys=True, allow_nan=False)+'\n')
        self.handle.flush()

    def snapshot(self):
        try:
            found = sorted(({'pid': int(item['pid']), 'image': str(item['image'])} for item in self.check()),
                           key=lambda item: item['pid'])
        except Exception:
            found = None
            self.failures += 1
        self.snapshots += 1
        self.with_outside += bool(found)
        if found != self.previous:
            self.changes += 1
            self.write({'utc': utc_now().isoformat(), 'snapshot': self.snapshots, 'interval_seconds': self.interval,
                        'outside_python_processes': found})
            self.previous = found

    def loop(self):
        while not self.stopping.wait(self.interval):
            self.snapshot()

    def start(self):
        self.handle = self.path.open('x', encoding='utf-8', newline='\n')
        self.snapshot()
        self.thread = threading.Thread(target=self.loop, name='e4-host-monitor', daemon=True)
        self.thread.start()
        return self

    def stop(self):
        if self.handle is None:
            return
        self.stopping.set()
        if self.thread is not None:
            self.thread.join(timeout=60)
        self.write({'utc': utc_now().isoformat(), 'final': True, 'snapshots': self.snapshots,
                    'snapshots_with_outside_python_processes': self.with_outside, 'failed_snapshots': self.failures,
                    'interval_seconds': self.interval})
        self.handle.close()
        self.handle = None

    def record(self):
        return {'file': 'host_monitor.jsonl', 'interval_seconds': self.interval, 'snapshots': self.snapshots,
                'snapshots_with_outside_python_processes': self.with_outside, 'failed_snapshots': self.failures,
                'changes_recorded': self.changes}


def keep_awake(active):
    """SetThreadExecutionState: ES_CONTINUOUS | ES_SYSTEM_REQUIRED while E4 runs, ES_CONTINUOUS to release.

    This prevents sleep caused by inactivity only; it changes no power scheme or processor setting.
    """
    if sys.platform != 'win32':
        return False
    try:
        import ctypes
        kernel = ctypes.WinDLL('kernel32', use_last_error=True)
        kernel.SetThreadExecutionState.argtypes = (ctypes.c_uint,)
        kernel.SetThreadExecutionState.restype = ctypes.c_uint
        return kernel.SetThreadExecutionState(0x80000000 | (0x00000001 if active else 0)) != 0
    except (OSError, AttributeError):
        return False


def outside_processes(setup):
    """Count of Python processes outside this run, for the public record (None if it cannot be taken)."""
    try:
        return len(setup.host_check())
    except Exception:
        return None


def now():
    return utc_now().isoformat()


def write_json(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('x', encoding='utf-8', newline='\n') as handle:
        handle.write(json.dumps(harness.json_value(value), indent=1, sort_keys=True, allow_nan=False)+'\n')


def write_bytes(path, value):
    with path.open('xb') as handle:
        handle.write(value)


def notify(record):
    print(json.dumps(harness.json_value(record), sort_keys=True), flush=True)


def relative(path):
    """A repository-relative path for public records; outside the repository only the file name."""
    path = Path(path).resolve()
    return path.relative_to(ROOT).as_posix() if ROOT in path.parents else path.name


def plan_bytes(plan):
    return (json.dumps(plan, indent=2, sort_keys=True, allow_nan=False)+'\n').encode('utf-8')


def build_timing_plan(source, source_sha256, source_name, expected_sources):
    """The E4 timing plan derived from the frozen coverage plan; deterministic for a given source plan."""
    harness.validate_plan(source)
    if source['mode'] != 'coverage':
        raise ValueError('The E4 inputs and configurations come from the frozen coverage plan.')
    counts = {}
    for item in source['inputs']:
        counts[item.get('collection', 'unspecified')] = counts.get(item.get('collection', 'unspecified'), 0)+1
    if counts != expected_sources:
        raise ValueError('The source plan does not hold the expected sources.')
    for modality in sorted({item['modality'] for item in source['inputs']}):
        kinds = sorted(e4_kind(workflow['id']) for workflow in source['workflows'] if modality in workflow['modalities'])
        if kinds != sorted(WORKFLOW_KINDS):
            raise ValueError('Each modality needs exactly the identity, linear 1.5 mm and cubic 2 mm workflows.')
    plan = {key: deepcopy(source[key]) for key in COPIED_FIELDS if key in source}
    plan.update(schema_version=harness.SCHEMA, **TIMING_SETTINGS)
    plan['provenance'] = {**deepcopy(source.get('provenance', {})),
                          'derived_from': {'file': source_name, 'sha256': source_sha256,
                                           'fields_copied_unchanged': [key for key in COPIED_FIELDS if key in source]+
                                                                      ['provenance']}}
    plan['revision'] = {'protocol_id': harness.REVISION_PROTOCOL_ID, 'experiment': EXPERIMENT, 'protocol_section': '9.1',
                        'label': LABEL,
                        'derivation': 'All inputs and workflow configurations of the frozen coverage plan, unchanged; '
                                      'mode timing with repeats 2 (one AB and one BA measured pair per cell), one '
                                      'reverse-order warm-up pair per worker, one native thread and 300 s per worker.'}
    pairs = sum(len(harness.planned_slots(plan, engine)) for engine in harness.ENGINES)
    plan.update(intention_to_evaluate_pairs=pairs, native_planned_pairs=pairs, not_native_planned_pairs=0)
    return harness.validate_plan(plan)


def e4_kind(workflow):
    head, _, tail = workflow.rpartition('_')
    return head if head and tail in ('mr', 'ct', 'generic') else workflow


def environment_specs(inventories):
    """create_freeze environments: interpreter version and package versions re-recorded by preflight.

    The frozen create_freeze requires the keys numpy, SimpleITK and the engine name. A distribution
    whose metadata spells one of them differently (MIRP's environment lists 'simpleitk') is entered
    under the required spelling, with its version unchanged; importlib.metadata.version, used by
    verify_environment, does not distinguish the two spellings. The inventory SHA-256 is kept.
    """
    specs = {}
    for engine, name in ENVIRONMENTS.items():
        inventory = inventories[name]
        packages, renamed = dict(inventory['packages']), {}
        for required in ('numpy', 'SimpleITK', engine):
            if required in packages:
                continue
            matches = [key for key in packages if key.lower().replace('_', '-') == required.lower().replace('_', '-')]
            if len(matches) == 1:
                packages[required] = packages.pop(matches[0])
                renamed[matches[0]] = required
        specs[engine] = {'python': inventory['python'], 'packages': dict(sorted(packages.items())),
                         'environment': name, 'inventory_sha256': inventory['inventory_sha256'],
                         'keys_entered_under_required_spelling': renamed}
    return specs


def build_plans(setup, private_preflight):
    """Everything the run needs, built in memory before any E4 folder exists; raises on any failure."""
    source_bytes = setup.source_plan.read_bytes()
    source_sha = hashlib.sha256(source_bytes).hexdigest()
    if setup.source_plan_sha256 is not None and source_sha != setup.source_plan_sha256:
        raise ValueError('The frozen coverage plan differs from its frozen SHA-256.')
    source = json.loads(source_bytes.decode('utf-8'))
    manifest_sha = sha256_file(setup.manifest)
    if manifest_sha != source.get('provenance', {}).get('private_manifest_sha256'):
        raise ValueError('The private manifest differs from the one bound in the source plan.')
    plan = build_timing_plan(source, source_sha, relative(setup.source_plan), setup.expected_sources)
    timing_bytes = plan_bytes(plan)
    timing_sha = hashlib.sha256(timing_bytes).hexdigest()
    environments = environment_specs({name: private_preflight['inventories'][name] for name in ENVIRONMENTS.values()})
    for engine in harness.ENGINES:
        if not environments[engine].get('python') or \
                not {engine, 'numpy', 'SimpleITK'} <= environments[engine]['packages'].keys():
            raise ValueError('An engine environment specification is incomplete.')
    for name in sorted(harness.REQUIRED_FREEZE_FILES | set(FREEZE_EXTRA_FILES)):
        target = (ROOT/name).resolve()
        if ROOT not in target.parents or not target.is_file():
            raise ValueError('A file the E4 freeze binds is missing.')
    throughput = e4_throughput.build_throughput_plan(plan, timing_sha, setup.pools, setup.job_timeout)
    return {'source_sha256': source_sha, 'manifest_sha256': manifest_sha, 'plan': plan, 'timing_bytes': timing_bytes,
            'timing_sha256': timing_sha, 'environments': environments, 'throughput': throughput,
            'throughput_bytes': plan_bytes(throughput)}


def retry_conditions(setup):
    """Section 1.5 item 2, before preflight: (refusal reason or None, path-free details) of a technical retry."""
    number = setup.attempt
    if not isinstance(setup.retry_reason, str) or not RETRY_REASON.fullmatch(setup.retry_reason):
        return 'technical_retry_reason_missing_or_not_plain_text', {}
    first_public, first_private = attempt_folders(setup, 0)
    required = [first_public/'preflight.json', first_public/'run_record_start.json',
                *(first_public/'plan'/name for name in (*PLAN_FILES, 'plan_record.json'))]
    if not first_public.is_dir() or not first_private.is_dir() or not all(path.is_file() for path in required):
        return 'technical_retry_first_attempt_records_missing', {}
    for earlier in range(1, number):
        public, private = attempt_folders(setup, earlier)
        if not (public/'run_record_start.json').is_file() or not private.is_dir():
            return 'technical_retry_earlier_retry_missing', {'missing_retry': earlier}
    previous, _ = attempt_folders(setup, number-1)
    status = None
    if (previous/'run_record.json').is_file():
        try:
            status = json.loads((previous/'run_record.json').read_text(encoding='utf-8')).get('status')
        except (OSError, ValueError, AttributeError):
            return 'technical_retry_previous_run_record_unreadable', {'previous_attempt': attempt_label(number-1)}
        if status == 'completed':
            return 'technical_retry_previous_attempt_completed', {'previous_attempt': attempt_label(number-1),
                                                                  'previous_attempt_status': status}
    return None, {'number': number, 'reason': setup.retry_reason, 'previous_attempt': attempt_label(number-1),
                  'previous_attempt_status': status if status is not None else 'no run record (start record only)'}


def retry_identity(setup, built):
    """Section 1.5 item 2: the plans rebuilt now equal the first attempt's byte for byte; its freeze still verifies."""
    plan_dir = attempt_folders(setup, 0)[0]/'plan'
    if (plan_dir/'timing_plan.json').read_bytes() != built['timing_bytes']:
        raise ValueError('The timing plan rebuilt now differs from the first attempt\'s timing plan.')
    if (plan_dir/'throughput_plan.json').read_bytes() != built['throughput_bytes']:
        raise ValueError('The throughput plan rebuilt now differs from the first attempt\'s throughput plan.')
    freeze = harness.verify_freeze(plan_dir/'timing_freeze.json', plan_dir/'timing_plan.json', setup.manifest)
    if freeze.get('environments') != json.loads(json.dumps(built['environments'])):
        raise ValueError('The environment inventories differ from those bound in the first attempt\'s freeze.')
    record = json.loads((plan_dir/'plan_record.json').read_text(encoding='utf-8'))
    hashes = {name: sha256_file(plan_dir/name) for name in PLAN_FILES}
    if record.get('timing_plan_sha256') != hashes['timing_plan.json'] or \
            record.get('timing_freeze_sha256') != hashes['timing_freeze.json'] or \
            record.get('throughput_plan_sha256') != hashes['throughput_plan.json'] or \
            record.get('private_manifest_sha256') != built['manifest_sha256']:
        raise ValueError('The first attempt\'s plan record does not bind its plans and the private manifest.')
    first_public = attempt_folders(setup, 0)[0]
    return {'first_attempt': {'plan_record_sha256': sha256_file(plan_dir/'plan_record.json'),
                              'run_record_start_sha256': sha256_file(first_public/'run_record_start.json'),
                              **{f"{name.split('.')[0]}_sha256": value for name, value in hashes.items()}},
            'identity': 'timing and throughput plans rebuilt now are byte-identical to the first attempt\'s; its freeze '
                        'verifies (plan, private manifest and every bound file unchanged) with the same environment '
                        'inventories; the retry runs on byte-identical copies of its plans and freeze'}


def refuse(setup, reason, details):
    """A launch refused before any work: a private record only, so a later launch is not blocked."""
    setup.refusal_dir.mkdir(parents=True, exist_ok=True)
    stamp = utc_now().strftime('%Y%m%dT%H%M%S%fZ')
    number = 0  # the wall clock can repeat within one tick; a counter keeps names unique and in order
    while (setup.refusal_dir/f'refused_{stamp}_{number:03d}.json').exists():
        number += 1
    write_json(setup.refusal_dir/f'refused_{stamp}_{number:03d}.json', {
        'schema': 'radaccord-revision-e4-refused-launch-1', 'experiment': EXPERIMENT, 'refused_utc': now(),
        'attempt': attempt_label(setup.attempt), 'reason': reason, **details})


def launcher_environment(setup):
    executable = Path(sys.executable).resolve()
    for engine, path in setup.interpreters.items():
        if Path(path).resolve() == executable:
            return ENVIRONMENTS[engine]
    return None


def earlier_refusals(setup):
    """Path-free summary of the refused launches recorded before this launch."""
    found = []
    for path in sorted(setup.refusal_dir.glob('refused_*.json')) if setup.refusal_dir.is_dir() else []:
        try:
            value = json.loads(path.read_text(encoding='utf-8'))
            found.append({'refused_utc': value.get('refused_utc'), 'reason': value.get('reason'),
                          'attempt': value.get('attempt')})
        except (OSError, ValueError):
            found.append({'refused_utc': None, 'reason': 'unreadable_refusal_record'})
    return found


def run_timing(setup, plan_path, freeze_path, cwd, environment, host_counts, job=None):
    """One harness controller per engine with --e4-session, serially: PyRadiomics, then MIRP."""
    controllers, private = {}, {}
    for engine in harness.ENGINES:
        host_counts[f'before_timing_{engine}'] = outside_processes(setup)
        output = setup.public_base/'timing'/engine
        command = [str(setup.interpreters[engine]), '-I', '-B', '-X', 'utf8', str(setup.controller_script),
                   '--engine', engine, '--plan', str(plan_path), '--freeze', str(freeze_path),
                   '--private-inputs', str(setup.manifest), '--output', str(output),
                   '--private-log-dir', str(setup.private_base/'timing_logs_private'/engine),
                   '--vector-dir', str(setup.private_base/'timing_vectors'/engine), '--e4-session']
        notify({'experiment': EXPERIMENT, 'stage': 'timing', 'engine': engine, 'status': 'starting'})
        started, start = now(), time.perf_counter()
        exit_code, launch_error, assigned = None, None, False
        with (setup.private_base/f'timing_{engine}_controller_stdout.txt').open('wb') as handle:
            try:
                process = subprocess.Popen(command, cwd=cwd, env=environment, stdout=handle, stderr=subprocess.STDOUT)
            except OSError as error:  # the controller could not be started; the remaining stages still run
                launch_error = type(error).__name__
            else:
                assigned = job.assign(process) if job is not None else False
                try:
                    exit_code = process.wait()
                except BaseException:
                    if process.poll() is None:
                        process.kill()
                        process.wait()
                    raise
        controllers[engine] = {'environment': ENVIRONMENTS[engine], 'started_utc': started, 'finished_utc': now(),
                               'wall_seconds': time.perf_counter()-start, 'exit_code': exit_code,
                               'launch_error': launch_error, 'assigned_to_job_object': assigned,
                               'output': relative(output)}
        for name in ('cases.jsonl', 'attempt_starts.jsonl', 'planned_slots.json', 'run_metadata.json', 'summary.json'):
            if (output/name).is_file():
                controllers[engine][f"{name.replace('.', '_')}_sha256"] = sha256_file(output/name)
        private[engine] = {**controllers[engine], 'command': command}
        notify({'experiment': EXPERIMENT, 'stage': 'timing', 'engine': engine, 'exit_code': exit_code,
                'launch_error': launch_error})
    return controllers, private


def launch(setup, preflight_function=preflight):
    """Run one E4 attempt (the first, or a technical retry) for the given setup; returns the public run record."""
    attempt = attempt_label(setup.attempt)
    if setup.public_base.exists() or setup.private_base.exists():
        if setup.attempt == 0:
            raise SystemExit('E4 output folders already exist; E4 is never re-run over a first attempt (after an '
                             'infrastructure failure see --technical-retry).')
        raise SystemExit(f'The output folders of {attempt} already exist.')
    lock = AttemptLock(setup.lock_path or setup.refusal_dir.parent/'E4_attempt.lock')
    if not lock.acquire():
        refuse(setup, 'another_e4_launcher_holds_the_attempt_lock', {})
        raise SystemExit('Refused: another E4 launcher holds the attempt lock; nothing was started.')
    try:
        return run_attempt(setup, preflight_function, attempt)
    finally:
        lock.release()


def run_attempt(setup, preflight_function, attempt):
    """The pre-start checks, then the attempt (called by launch() while the attempt lock is held)."""
    retry = setup.attempt > 0
    clock = setup.clock or utc_now
    cutoff = analysis_cutoff()
    if clock() > cutoff:
        refuse(setup, 'analysis_cutoff_passed', {'cutoff_utc': cutoff.isoformat(), 'now_utc': clock().isoformat()})
        raise SystemExit('Refused: the analysis cut-off of Section 4 has passed.')
    flags = interpreter_flags()
    if not all(flags.values()):
        refuse(setup, 'interpreter_not_isolated_without_bytecode_utf8', {'interpreter_flags': flags})
        raise SystemExit('Refused: run the launcher with python -I -B -X utf8.')
    launch_power = harness.power_state()
    if launch_power.get('ac_line') != 'online':
        refuse(setup, 'ac_line_not_online_at_launch', {'power_state': launch_power})
        raise SystemExit('Refused: the AC line is not online at launch; E4 runs on AC power only.')
    environment_name = launcher_environment(setup)
    if environment_name != ENVIRONMENTS['pyradiomics']:
        refuse(setup, 'launcher_not_in_a_frozen_engine_environment', {'power_state': launch_power})
        raise SystemExit('Refused: run the launcher with the ENV_PYR interpreter.')
    gate = e0_gate(setup.e0_record)
    if not gate['passed']:
        refuse(setup, 'e0_gate_failed', {'power_state': launch_power, 'e0_gate': gate})
        raise SystemExit('Refused: the E0 gate of Section 4 is not established.')
    retry_record = None
    if retry:
        reason, retry_record = retry_conditions(setup)
        if reason is not None:
            refuse(setup, reason, {'power_state': launch_power, **retry_record})
            raise SystemExit(f'Refused: the conditions of a technical retry are not met ({reason}).')
    names = [*ENVIRONMENTS.values(), ANALYSIS_ENVIRONMENT]
    passed, public_preflight, private_preflight = preflight_function(
        setup.roots_path, EXPERIMENT, names, required_files=[HERE/name for name in CODE_FILES])
    if not passed:
        refuse(setup, 'preflight_failed', {'power_state': launch_power, 'preflight': public_preflight,
                                           'preflight_private': private_preflight})
        raise SystemExit('Preflight failed; E4 was not started.')
    try:
        foreign = setup.host_check()
    except Exception as error:
        refuse(setup, 'process_snapshot_failed', {'power_state': launch_power, 'exception_type': type(error).__name__})
        raise SystemExit('Refused: the process snapshot of the exclusive-host check failed.')
    if foreign:
        refuse(setup, 'other_python_processes_running', {'power_state': launch_power, 'processes': foreign})
        raise SystemExit(f'Refused: {len(foreign)} other Python process(es) run on this host; E4 runs alone.')
    try:
        built = build_plans(setup, private_preflight)
        if retry:
            retry_record.update(retry_identity(setup, built))
    except Exception as error:
        refuse(setup, 'pre_start_check_failed', {'power_state': launch_power, 'exception_type': type(error).__name__,
                                                 'message': str(error) if isinstance(error, ValueError) else None})
        raise SystemExit('Refused: a pre-start check failed; nothing was written to the E4 folders.')
    refusals = earlier_refusals(setup)

    # From here on this attempt runs; its records are kept whatever happens.
    setup.public_base.mkdir(parents=True)
    setup.private_base.mkdir(parents=True)
    write_json(setup.public_base/'preflight.json', public_preflight)
    write_json(setup.private_base/'preflight_private.json', private_preflight)
    host_counts = {'at_launch': 0}
    record = {'schema': 'radaccord-revision-run-record-1', 'protocol_id': public_preflight['protocol_id'],
              'experiment': EXPERIMENT, 'label': LABEL, 'attempt': attempt, 'protocol_section': '9',
              'revision_freeze_sha256': public_preflight['revision_freeze_sha256'],
              'code_commit': public_preflight['code_commit'], 'code_files_sha256': public_preflight['code_files_sha256'],
              'deviations_md_sha256_at_start': public_preflight['protocol_files_sha256_now'][
                  'protocol/revision_2026-12/DEVIATIONS.md'],
              'preflight_passed': passed, 'started_utc': now(), 'launch_power_state': launch_power,
              'launcher_environment': environment_name, 'interpreter_flags': flags, 'status': 'started',
              'analysis_cutoff_utc': cutoff.isoformat(),
              'refused_launches_before_this_launch': refusals, 'e0_gate': gate,
              'order': 'timing PyRadiomics, timing MIRP, then E4c throughput; E4 runs alone',
              'session_rules': 'revision harness --e4-session (Section 9.1); E4c: e4_throughput.py',
              'exclusive_host': {'rule': 'refused at launch if any Python process runs outside this launcher, its '
                                         'descendants and its virtual-environment redirector; afterwards the count is '
                                         'recorded before each stage, and host_monitor.jsonl records every change of '
                                         'the set of such processes from the first controller to the end of E4c',
                                 'python_processes_outside_this_run': host_counts}}
    if retry:
        record['technical_retry'] = retry_record
    private = {'schema': 'radaccord-revision-execution-private-1', 'experiment': EXPERIMENT, 'attempt': attempt,
               'launcher_interpreter': sys.executable}
    cwd = setup.private_base/'run_cwd'
    cwd.mkdir()
    environment = e4_throughput.child_environment()
    record['system_sleep_prevented'] = keep_awake(True)
    job = monitor = None
    try:
        plan_dir = setup.public_base/'plan'
        plan_dir.mkdir()
        plan_path, freeze_path, throughput_path = (plan_dir/name for name in PLAN_FILES)
        if retry:
            first_plans = attempt_folders(setup, 0)[0]/'plan'
            for name in PLAN_FILES:
                write_bytes(plan_dir/name, (first_plans/name).read_bytes())
        else:
            write_bytes(plan_path, built['timing_bytes'])
            harness.create_freeze(plan_path, built['environments'], freeze_path, private_inputs=setup.manifest,
                                  extra_files=FREEZE_EXTRA_FILES)
            write_bytes(throughput_path, built['throughput_bytes'])
        harness.verify_freeze(freeze_path, plan_path, setup.manifest)
        planned = {engine: len(harness.planned_slots(built['plan'], engine)) for engine in harness.ENGINES}
        throughput = built['throughput']
        plan_record = {'schema': 'radaccord-revision-e4-plan-record-1', 'experiment': EXPERIMENT, 'label': LABEL,
                       'attempt': attempt, 'written_utc': now(), 'statement': 'written before the first worker of E4',
                       'source_plan': relative(setup.source_plan), 'source_plan_sha256': built['source_sha256'],
                       'timing_plan': relative(plan_path), 'timing_plan_sha256': sha256_file(plan_path),
                       'timing_freeze': relative(freeze_path), 'timing_freeze_sha256': sha256_file(freeze_path),
                       'throughput_plan': relative(throughput_path), 'throughput_plan_sha256': sha256_file(throughput_path),
                       'private_manifest': setup.manifest_label, 'private_manifest_sha256': built['manifest_sha256'],
                       'planned_measured_pairs': planned, 'planned_warmup_pairs': planned,
                       'throughput_runs': len(throughput['runs']), 'throughput_jobs_per_run': len(throughput['jobs']),
                       'throughput_job_executions': len(throughput['runs'])*len(throughput['jobs']),
                       'freeze_format_note': FREEZE_FORMAT_NOTE}
        if retry:
            plan_record['technical_retry'] = {**retry_record,
                                              'plans': 'byte-identical copies of the first attempt\'s plans and freeze'}
        write_json(plan_dir/'plan_record.json', plan_record)
        record['plans'] = plan_record
        record['host'] = harness.host_record()
        write_json(setup.public_base/'run_record_start.json',
                   {**record, 'record': 'start record, written before the first worker; run_record.json completes it'})
        job = e4_throughput.KillOnCloseJob()
        monitor = HostMonitor(setup.public_base/'host_monitor.jsonl', setup.host_check, setup.monitor_seconds,
                              attempt).start()
        record['timing'], private['timing'] = run_timing(setup, plan_path, freeze_path, cwd, environment, host_counts,
                                                         job)
        notify({'experiment': EXPERIMENT, 'stage': 'throughput', 'status': 'starting'})
        host_counts['before_throughput'] = outside_processes(setup)
        stage = e4_throughput.ThroughputStage(
            plan_path=plan_path, freeze_path=freeze_path, throughput_plan_path=throughput_path, manifest=setup.manifest,
            interpreters=setup.interpreters, public_dir=setup.public_base/'throughput',
            private_dir=setup.private_base/'throughput_private', cwd=cwd, notify=notify, host_check=setup.host_check,
            attempt=attempt, containment=job, load_times=setup.load_times)
        summary = stage.run()
        record['throughput'] = {key: summary.get(key) for key in (
            'status', 'started_utc', 'finished_utc', 'executed_runs', 'unstarted_runs', 'job_executions',
            'runs_power_compromised', 'runs_background_load_flagged', 'runs_with_invalid_makespan', 'stage_gates',
            'jobs_sha256', 'runs_sha256', 'job_starts_sha256')}
        complete = all(value['exit_code'] == 0 for value in record['timing'].values()) and \
            summary.get('status') == 'completed'
        record['status'] = 'completed' if complete else 'completed_with_stage_failures'
    except BaseException as error:
        record.update(status='interrupted_or_failed', exception_type=type(error).__name__)
        raise
    finally:
        if monitor is not None:
            monitor.stop()
            record['exclusive_host']['monitor'] = {**monitor.record(),
                                                   'sha256': sha256_file(setup.public_base/'host_monitor.jsonl')}
        if job is not None:
            job.close()
            record['containment'] = job.record()
        keep_awake(False)
        host_counts['at_finish'] = outside_processes(setup)
        stray = sorted(path.relative_to(cwd).as_posix() for path in cwd.rglob('*')) if cwd.exists() else []
        record.update(finished_utc=now(), stray_files_in_working_directory=len(stray),
                      finish_power_state=harness.power_state())
        private.update(working_directory=str(cwd), stray_files_in_working_directory=stray, roots=str(setup.roots_path))
        write_json(setup.private_base/'execution_private.json', private)
        write_json(setup.public_base/'run_record.json', record)
    notify({'experiment': EXPERIMENT, 'attempt': attempt, 'status': record['status'],
            'stray_files': record['stray_files_in_working_directory']})
    return record


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--roots', required=True, type=Path)
    parser.add_argument('--technical-retry', type=int, default=0, metavar='N',
                        help='technical retry N after an infrastructure failure (Section 1.5 item 2)')
    parser.add_argument('--retry-reason', help='the infrastructure failure, as plain text (required with --technical-retry)')
    args = parser.parse_args(argv)
    if args.technical_retry < 0 or (args.retry_reason is not None and not args.technical_retry):
        parser.error('--retry-reason is used only with --technical-retry N, N >= 1.')
    launch(production_setup(args.roots, retry=args.technical_retry, reason=args.retry_reason))


if __name__ == '__main__':
    main()
