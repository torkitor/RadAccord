"""E4c throughput batches (REVISION_PROTOCOL.md Section 9.1, "Throughput (E4c)"), run by run_e4.py.

Design:
  * Jobs: the 24 sources x 2 engines with the frozen cubic 2 mm workflow of each source's modality
    (48 jobs). A job runs one arm, in a fresh process, with the frozen timer scope
    (e4_throughput_worker.py). Jobs are listed in plan input order, PyRadiomics then MIRP for each
    source; every batch uses this order.
  * Batches: a native-only batch (arm A of all 48 jobs) and an audited-only batch (arm B).
  * Worker pools W in {1, 2, 4, 8, 12}: up to W jobs run at once; the next job starts when one ends.
  * Order: two passes, W ascending and then W descending. Within each pool size the two batches
    run native-only first in the first pass and audited-only first in the second pass.
  * Session rules ("the same AC and quiet rules as above"). The protocol words the quiet rule for
    one worker launch; for a batch it is read as follows, a reading to be entered in
    protocol/revision_2026-12/DEVIATIONS.md before E4 starts:
      - before each batch, while none of its jobs runs, revision_harness.e4_launch_gate: refusal
        unless the AC line is online (30-s steps until AC, then a further 120 s), then the idle
        fraction over 5 s; below 80 % the controller waits in 10-s steps for up to 120 s and then
        starts the batch with the batch flagged. The wait and the flag are per batch: within a
        batch the controller's own jobs keep processors busy by design (with W = 8 or 12 on a host
        with 24 logical processors the pool alone keeps the idle fraction below 80 %), and a wait
        before every job would put idle gaps into the makespan;
      - before every job launch, the first included, the idle fraction over the 5 s before the
        launch is recorded without delaying the launch: a background thread samples
        GetSystemTimes every 0.5 s, and the window ends with a sample taken at the launch. Next to
        it are recorded the number of jobs of the batch running at that moment and the fraction of
        the logical processors they occupy (one each), so load from outside the pool stays visible;
      - before every further job launch in the batch, GetSystemPowerStatus; if the AC line is not
        online the launch is refused and revision_harness.e4_restore_ac waits as above. The wait,
        and its start and end within the batch, are recorded against that job. Such a batch has
        the controller's waiting time inside its makespan, so its makespan is not a valid T(W)
        (makespan_valid_for_T false; the analysis uses only valid makespans and lists the others);
      - AC state, battery percentage and power scheme are recorded before and after every job; a
        job whose post-job check is not online is power_compromised, and so is its batch, as is a
        batch with a refused launch after its first job.
    Before each batch the number of Python processes running outside this run is recorded
    (descriptive, exclusive-host rule of run_e4.py).
  * Measurement: the batch makespan T runs from the first job launch to the end of the last job,
    with time.perf_counter; each job's end is taken by a thread waiting on that process. Per job:
    launch and end offsets, wall time, the timer-scope time and the PeakWorkingSetSize reported by
    the job, exit code and final state. A job exceeding its timeout (300 s per complete
    subprocess, Section 1.5 item 4) is terminated with its process tree and recorded as timeout;
    the sum of PeakWorkingSetSize over its process tree, read just before the termination, is
    recorded as the peak observed by the controller.
  * Containment: when run_e4.py passes its job object, every job process is assigned to it as soon
    as it is created, so no job outlives the launcher.
  * No retry: every job keeps its first and only attempt.

Public, path-free records: <public>/jobs.jsonl (one line per job execution), runs.jsonl (one line
per batch), job_starts.jsonl and summary.json. Every line and the summary carry the label of
Section 0.2 and the attempt ('first attempt' or 'technical retry N'). Private: per-job records and
logs.
"""
from collections import deque
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import queue
import subprocess
import sys
import threading
import time

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import revision_harness as harness  # noqa: E402
from preflight import LABEL, probe_inventory  # noqa: E402

PLAN_SCHEMA = 'radaccord-revision-e4-throughput-plan-1'
POOLS = (1, 2, 4, 8, 12)
BATCHES = {'native_only': 'A', 'audited_only': 'B'}
BATCH_ORDER = {1: ('native_only', 'audited_only'), 2: ('audited_only', 'native_only')}
JOB_TIMEOUT_SECONDS = 300
THREAD_VARIABLES = ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS', 'MKL_NUM_THREADS', 'NUMEXPR_NUM_THREADS',
                    'ITK_GLOBAL_DEFAULT_NUMBER_OF_THREADS')
WORKER = HERE/'e4_throughput_worker.py'
JOB_FIELDS = ('job', 'input_id', 'collection', 'modality', 'engine', 'workflow')
FIRST_ATTEMPT = 'first attempt'
LOAD_SAMPLE_SECONDS = 0.5
# GetSystemTimes, taken when this module is imported; the load sampler always reads the processor times.
SYSTEM_TIMES = harness.system_times


def now():
    return datetime.now(timezone.utc).isoformat()


def emit(handle, record):
    handle.write(json.dumps(harness.json_value(record), sort_keys=True, allow_nan=False)+'\n')
    handle.flush()


def child_environment():
    """No PYTHON* variable except PYTHONDONTWRITEBYTECODE=1; one native, BLAS and ITK thread."""
    environment = {key: value for key, value in os.environ.items() if not key.upper().startswith('PYTHON')}
    environment['PYTHONDONTWRITEBYTECODE'] = '1'
    environment.update({name: '1' for name in THREAD_VARIABLES})
    return environment


def cubic_workflow(plan, modality):
    """The frozen cubic 2 mm workflow of a modality: PyRadiomics sitkBSpline at 2 mm, MIRP spline order 3 at 2 mm."""
    found = []
    for workflow in plan['workflows']:
        pyradiomics, mirp = workflow['configs'].get('pyradiomics', {}), workflow['configs'].get('mirp', {})
        setting = pyradiomics.get('setting', {})
        if modality in workflow['modalities'] and setting.get('interpolator') == 'sitkBSpline' and \
                setting.get('resampledPixelSpacing') == [2.0, 2.0, 2.0] and mirp.get('new_spacing') == 2.0 and \
                mirp.get('spline_order') == 3:
            found.append(workflow)
    if len(found) != 1:
        raise ValueError('Exactly one cubic 2 mm workflow per modality is required.')
    return found[0]


def build_throughput_plan(timing_plan, timing_plan_sha256, pools=POOLS, timeout=JOB_TIMEOUT_SECONDS):
    """The E4c plan: jobs, batches and run order. Deterministic; written and hashed before the first worker."""
    jobs = []
    for item in timing_plan['inputs']:
        workflow = cubic_workflow(timing_plan, item['modality'])
        for engine in harness.ENGINES:
            jobs.append({'job': len(jobs), 'input_id': item['id'], 'collection': item.get('collection', 'unspecified'),
                         'modality': item['modality'], 'engine': engine, 'workflow': workflow['id'],
                         'config_sha256': harness.config_digest(workflow['configs'][engine])})
    runs = []
    for number, order in ((1, sorted(pools)), (2, sorted(pools, reverse=True))):
        for workers in order:
            for batch in BATCH_ORDER[number]:
                runs.append({'run': len(runs), 'pass': number, 'pool_order': 'ascending' if number == 1 else 'descending',
                             'workers': workers, 'batch': batch, 'arm': BATCHES[batch]})
    return {'schema': PLAN_SCHEMA, 'protocol_id': harness.REVISION_PROTOCOL_ID, 'experiment': 'E4c',
            'protocol_section': '9.1', 'label': LABEL, 'timing_plan_sha256': timing_plan_sha256,
            'workflow': 'cubic 2 mm: the frozen cubic workflow of each source modality',
            'batches': {'native_only': {'arm': 'A', 'role': 'native extraction only'},
                        'audited_only': {'arm': 'B', 'role': 'audited extraction (construction, execution, checking, report)'}},
            'worker_pools': sorted(pools), 'passes': [{'pass': 1, 'pool_order': 'ascending'},
                                                      {'pass': 2, 'pool_order': 'descending'}],
            'batch_order_within_pool': {f'pass_{number}': list(order) for number, order in BATCH_ORDER.items()},
            'job_order': 'plan input order; PyRadiomics then MIRP for each source; the same order in every batch',
            'jobs': jobs, 'runs': runs, 'timeout_seconds_per_job': timeout,
            'session_rules': {
                'batch_launch': 'revision_harness.e4_launch_gate: AC line online (30-s steps until AC, then a further '
                                '120 s), idle fraction over 5 s, below 80 % 10-s steps for up to 120 s, then launch '
                                'and flag the batch',
                'job_launch_idle_fraction': 'recorded before every job launch without delaying it: idle fraction over '
                                            'the 5 s before the launch (GetSystemTimes sampled every 0.5 s), with the '
                                            'jobs of the batch running and the fraction of logical processors they '
                                            'occupy',
                'job_launch': 'GetSystemPowerStatus before every further job launch; not online: refusal and '
                              'revision_harness.e4_restore_ac, the wait and its start and end within the batch recorded',
                'makespan_validity': 'a batch with a refused job launch has controller waiting time inside its '
                                     'makespan; its makespan is recorded and is not a valid T(W)',
                'power_compromised': 'a job whose post-job check is not online; a batch with such a job or with a '
                                     'refused launch after its first job'},
            'timer_scope': 'as frozen: loading and copying excluded; construction, execution, checking (audited arm) '
                           'and report construction included; no warm-up (cold process per job)',
            'per_job_memory': 'PeakWorkingSetSize of the job interpreter process (revision_harness.peak_memory); for a '
                              'job terminated at its timeout, the sum over its process tree read before termination',
            'makespan': 'time.perf_counter from the first job launch to the end of the last job of the batch',
            'speedup': 'S(W) = T(1)/T(W), T the median over the two passes of the valid batch makespans'}


def stage_gates(interpreters):
    """Once per stage: the inventory of each engine environment and the evaluated checker files."""
    freeze = harness.revision_freeze_record(harness.REVISION_FREEZE)
    environments = {}
    for engine, interpreter in interpreters.items():
        name = harness.ENGINE_ENVIRONMENTS[engine]
        observed = probe_inventory(interpreter, harness.INVENTORY_PROBE)
        expected = freeze['environment_inventories_at_freeze'][name]
        environments[engine] = {'environment': name, 'python': observed['python'],
                                'inventory_sha256': observed['inventory_sha256'],
                                'equal_to_freeze': observed['python'] == expected['python']
                                and observed['inventory_sha256'] == expected['inventory_sha256']}
    checker = harness.checker_hash_gate(harness.REVISION_FREEZE)
    return {'environments': environments, 'checker': checker,
            'passed': all(value['equal_to_freeze'] for value in environments.values()) and checker['all_equal']}


class LoadSampler:
    """Idle fraction over the 5 s before each job launch, recorded without delaying the launch (Section 9.1).

    A daemon thread samples the cumulative idle, kernel and user times of all processors
    (GetSystemTimes) every LOAD_SAMPLE_SECONDS. before_launch() takes one further sample and returns
    the idle fraction between it and the latest sample at least 5 s older (the oldest sample when the
    history is shorter), with the actual window length. The fraction is idle / (kernel + user), as in
    revision_harness.idle_fraction (kernel time includes idle time).
    """

    def __init__(self, times=None, interval=LOAD_SAMPLE_SECONDS, window=None, history=64):
        self.times = times or SYSTEM_TIMES
        self.interval = interval
        self.window = harness.E4_IDLE_WINDOW_SECONDS if window is None else window
        self.samples = deque(maxlen=history)
        self.lock = threading.Lock()
        self.stopping = threading.Event()
        self.thread = None
        self.taken = self.failures = 0

    def sample(self):
        try:
            values = tuple(int(value) for value in self.times())
        except Exception:
            with self.lock:
                self.failures += 1
            return
        with self.lock:
            self.samples.append((time.perf_counter(), *values))
            self.taken += 1

    def loop(self):
        while not self.stopping.wait(self.interval):
            self.sample()

    def start(self):
        self.sample()
        self.thread = threading.Thread(target=self.loop, name='e4c-load-sampler', daemon=True)
        self.thread.start()
        return self

    def stop(self):
        self.stopping.set()
        if self.thread is not None:
            self.thread.join(timeout=10)

    def before_launch(self):
        self.sample()
        with self.lock:
            samples = list(self.samples)
        if len(samples) < 2:
            return {'idle_fraction': None, 'window_seconds': None}
        end = samples[-1]
        older = [sample for sample in samples[:-1] if end[0]-sample[0] >= self.window]
        start = older[-1] if older else samples[0]
        total = (end[2]-start[2])+(end[3]-start[3])
        return {'idle_fraction': (end[1]-start[1])/total if total > 0 else None, 'window_seconds': end[0]-start[0]}

    def record(self):
        return {'source': 'GetSystemTimes; idle fraction = idle / (kernel + user)',
                'sample_interval_seconds': self.interval, 'window_seconds': self.window, 'samples': self.taken,
                'failed_samples': self.failures}


class KillOnCloseJob:
    """A Windows job object with JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE, held by the launcher.

    Each child process is assigned to it as soon as it is created; the processes it then starts
    belong to the job as well. When the launcher ends, however it ends, the operating system closes
    the handle and ends every process of the job, so no controller, worker or job keeps running or
    writing records without the launcher. Creation or assignment errors are recorded, not raised.
    """

    def __init__(self):
        self.handle, self.kernel, self.assigned, self.errors = None, None, 0, []
        if sys.platform != 'win32':
            self.errors.append('not_windows')
            return
        try:
            import ctypes
            from ctypes import wintypes
            kernel = ctypes.WinDLL('kernel32', use_last_error=True)
            kernel.CreateJobObjectW.restype = wintypes.HANDLE
            kernel.CreateJobObjectW.argtypes = (ctypes.c_void_p, wintypes.LPCWSTR)
            kernel.SetInformationJobObject.restype = wintypes.BOOL
            kernel.SetInformationJobObject.argtypes = (wintypes.HANDLE, ctypes.c_int, ctypes.c_void_p, wintypes.DWORD)
            kernel.AssignProcessToJobObject.restype = wintypes.BOOL
            kernel.AssignProcessToJobObject.argtypes = (wintypes.HANDLE, wintypes.HANDLE)
            kernel.CloseHandle.argtypes = (wintypes.HANDLE,)
            kernel.CloseHandle.restype = wintypes.BOOL

            class BasicLimit(ctypes.Structure):
                _fields_ = [('PerProcessUserTimeLimit', ctypes.c_int64), ('PerJobUserTimeLimit', ctypes.c_int64),
                            ('LimitFlags', wintypes.DWORD), ('MinimumWorkingSetSize', ctypes.c_size_t),
                            ('MaximumWorkingSetSize', ctypes.c_size_t), ('ActiveProcessLimit', wintypes.DWORD),
                            ('Affinity', ctypes.c_size_t), ('PriorityClass', wintypes.DWORD),
                            ('SchedulingClass', wintypes.DWORD)]

            class IoCounters(ctypes.Structure):
                _fields_ = [(name, ctypes.c_uint64) for name in (
                    'ReadOperationCount', 'WriteOperationCount', 'OtherOperationCount', 'ReadTransferCount',
                    'WriteTransferCount', 'OtherTransferCount')]

            class ExtendedLimit(ctypes.Structure):
                _fields_ = [('BasicLimitInformation', BasicLimit), ('IoInfo', IoCounters),
                            ('ProcessMemoryLimit', ctypes.c_size_t), ('JobMemoryLimit', ctypes.c_size_t),
                            ('PeakProcessMemoryUsed', ctypes.c_size_t), ('PeakJobMemoryUsed', ctypes.c_size_t)]

            handle = kernel.CreateJobObjectW(None, None)
            if not handle:
                self.errors.append(f'CreateJobObjectW:{ctypes.get_last_error()}')
                return
            info = ExtendedLimit()
            info.BasicLimitInformation.LimitFlags = 0x2000  # JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE
            if not kernel.SetInformationJobObject(handle, 9, ctypes.byref(info), ctypes.sizeof(info)):
                self.errors.append(f'SetInformationJobObject:{ctypes.get_last_error()}')
                kernel.CloseHandle(handle)
                return
            self.handle, self.kernel = handle, kernel
        except (OSError, AttributeError, ValueError) as error:
            self.errors.append(type(error).__name__)

    def assign(self, process):
        if self.handle is None:
            return False
        if self.kernel.AssignProcessToJobObject(self.handle, int(process._handle)):
            self.assigned += 1
            return True
        self.errors.append('AssignProcessToJobObject')
        return False

    def close(self):
        if self.handle is not None:
            self.kernel.CloseHandle(self.handle)
            self.handle = None

    def record(self):
        return {'job_object': 'JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE', 'created': self.kernel is not None,
                'processes_assigned': self.assigned, 'errors': self.errors[:20]}


def windows_processes():
    """{pid: (parent pid, image name)} of every process, from one Toolhelp32 snapshot; OSError if it fails."""
    import ctypes
    from ctypes import wintypes

    class Entry(ctypes.Structure):
        _fields_ = [('dwSize', wintypes.DWORD), ('cntUsage', wintypes.DWORD), ('th32ProcessID', wintypes.DWORD),
                    ('th32DefaultHeapID', ctypes.c_size_t), ('th32ModuleID', wintypes.DWORD),
                    ('cntThreads', wintypes.DWORD), ('th32ParentProcessID', wintypes.DWORD),
                    ('pcPriClassBase', wintypes.LONG), ('dwFlags', wintypes.DWORD), ('szExeFile', wintypes.WCHAR*260)]

    kernel = ctypes.WinDLL('kernel32', use_last_error=True)
    kernel.CreateToolhelp32Snapshot.argtypes = (wintypes.DWORD, wintypes.DWORD)
    kernel.CreateToolhelp32Snapshot.restype = wintypes.HANDLE
    for function in (kernel.Process32FirstW, kernel.Process32NextW):
        function.argtypes, function.restype = (wintypes.HANDLE, ctypes.POINTER(Entry)), wintypes.BOOL
    kernel.CloseHandle.argtypes, kernel.CloseHandle.restype = (wintypes.HANDLE,), wintypes.BOOL
    snapshot = kernel.CreateToolhelp32Snapshot(0x2, 0)  # TH32CS_SNAPPROCESS
    if not snapshot or snapshot == ctypes.c_void_p(-1).value:
        raise OSError('The process snapshot failed.')
    table = {}
    try:
        entry = Entry()
        entry.dwSize = ctypes.sizeof(Entry)
        more = kernel.Process32FirstW(snapshot, ctypes.byref(entry))
        while more:
            table[int(entry.th32ProcessID)] = (int(entry.th32ParentProcessID), str(entry.szExeFile))
            more = kernel.Process32NextW(snapshot, ctypes.byref(entry))
    finally:
        kernel.CloseHandle(snapshot)
    return table


def process_peak(pid):
    """PeakWorkingSetSize of one process (GetProcessMemoryInfo), or None if it cannot be read."""
    if sys.platform != 'win32':
        return None
    import ctypes
    from ctypes import wintypes

    class Counters(ctypes.Structure):
        _fields_ = [('cb', wintypes.DWORD), ('PageFaultCount', wintypes.DWORD),
                    *[(name, ctypes.c_size_t) for name in (
                        'PeakWorkingSetSize', 'WorkingSetSize', 'QuotaPeakPagedPoolUsage', 'QuotaPagedPoolUsage',
                        'QuotaPeakNonPagedPoolUsage', 'QuotaNonPagedPoolUsage', 'PagefileUsage', 'PeakPagefileUsage')]]

    kernel = ctypes.WinDLL('kernel32', use_last_error=True)
    psapi = ctypes.WinDLL('psapi', use_last_error=True)
    kernel.OpenProcess.argtypes, kernel.OpenProcess.restype = (wintypes.DWORD, wintypes.BOOL, wintypes.DWORD), \
        wintypes.HANDLE
    kernel.CloseHandle.argtypes, kernel.CloseHandle.restype = (wintypes.HANDLE,), wintypes.BOOL
    psapi.GetProcessMemoryInfo.argtypes = (wintypes.HANDLE, ctypes.POINTER(Counters), wintypes.DWORD)
    psapi.GetProcessMemoryInfo.restype = wintypes.BOOL
    handle = kernel.OpenProcess(0x1000 | 0x0010, False, pid)  # QUERY_LIMITED_INFORMATION | VM_READ
    if not handle:
        return None
    try:
        counters = Counters()
        counters.cb = ctypes.sizeof(counters)
        if not psapi.GetProcessMemoryInfo(handle, ctypes.byref(counters), counters.cb):
            return None
        return int(counters.PeakWorkingSetSize)
    finally:
        kernel.CloseHandle(handle)


def tree_peak(killer, pid):
    """Sum of PeakWorkingSetSize over a job's process tree (members from revision_harness.MemoryWatchdog.tree);
    None if no member can be read."""
    try:
        members = killer.tree(pid)
    except Exception:
        return None
    peaks = [value for value in (process_peak(member) for member in members) if value is not None]
    return sum(peaks) if peaks else None


def wait_for_job(job, process, timeout, killer, completions):
    """Thread body: wait for one job, terminate its process tree on timeout, report its end."""
    state, error, peak = 'exited', None, None
    try:
        try:
            process.wait(timeout=timeout)
        except subprocess.TimeoutExpired:
            state = 'timeout'
            peak = tree_peak(killer, process.pid)
            killer.terminate(process)
    except BaseException as exception:  # reported to the controller, never lost
        state, error = 'wait_failed', type(exception).__name__
    finally:
        ended = time.perf_counter()
        try:
            power_after = harness.power_state()
        except Exception as exception:
            power_after = {'available': False, 'exception_type': type(exception).__name__}
        completions.put({'job': job, 'state': state, 'error': error, 'exit_code': process.returncode,
                         'ended': ended, 'ended_utc': now(), 'power_after': power_after, 'tree_peak_bytes': peak})


def next_completion(completions):
    while True:
        try:
            return completions.get(timeout=1.0)
        except queue.Empty:
            continue


def read_result(path):
    try:
        return json.loads(path.read_text(encoding='utf-8'))
    except (OSError, ValueError):
        return None


def report_summary(report):
    """Path-free fields of an audited report: state, checkpoint states and declared candidate shapes."""
    checkpoints = []
    for checkpoint in report.get('checkpoints', []):
        contract = checkpoint.get('contract') if isinstance(checkpoint.get('contract'), dict) else {}
        checkpoints.append({'checkpoint': checkpoint.get('checkpoint'), 'status': checkpoint.get('status'),
                            'candidate_shape': contract.get('candidate_shape')})
    return {'status': report.get('status'), 'checkpoints': checkpoints, 'elapsed_seconds': report.get('elapsed_seconds'),
            'source_selected_voxels': (report.get('source') or {}).get('selected_voxels')}


def job_record(run, job, entry, event, batch_start, attempt=FIRST_ATTEMPT):
    """The public, path-free record of one job execution."""
    record = {'label': LABEL, 'attempt': attempt,
              'run': run['run'], 'pass': run['pass'], 'workers': run['workers'], 'batch': run['batch'], 'arm': run['arm'],
              **{field: job[field] for field in JOB_FIELDS},
              'launch_utc': entry['launch_utc'], 'end_utc': event['ended_utc'],
              'launch_offset_seconds': entry['launched']-batch_start, 'end_offset_seconds': event['ended']-batch_start,
              'wall_seconds': event['ended']-entry['launched'], 'exit_code': event['exit_code'],
              'power_before': entry['power_before'], 'power_after': event['power_after'], 'launch_gate': entry['launch_gate'],
              'load_before_launch': entry['load'],
              'power_compromised': event['power_after'].get('ac_line') != 'online'}
    if event['state'] == 'timeout':
        return {**record, 'final_state': 'timeout', 'reason_code': 'job_timeout',
                'peak_memory_bytes_observed_by_controller': event.get('tree_peak_bytes')}
    if event['state'] == 'launch_failed':
        return {**record, 'final_state': 'failed', 'reason_code': 'job_launch_failed', 'exception_type': event['error']}
    if event['state'] != 'exited':
        return {**record, 'final_state': 'failed', 'reason_code': 'job_wait_failed', 'exception_type': event['error']}
    payload = read_result(entry['result'])
    if payload is None:
        return {**record, 'final_state': 'failed', 'reason_code': 'worker_incomplete'}
    if any(payload.get(key) != value for key, value in (('input_id', job['input_id']), ('engine', job['engine']),
                                                         ('workflow', job['workflow']), ('arm', run['arm']))):
        return {**record, 'final_state': 'failed', 'reason_code': 'worker_record_mismatch'}
    completed = payload.get('completed') is True and event['exit_code'] == 0
    gates = payload.get('gates', {})
    record.update(final_state='completed' if completed else 'failed', reason_code=payload.get('reason_code'),
                  exception_type=payload.get('exception_type'), seconds=payload.get('seconds'),
                  peak_memory_bytes=(payload.get('peak_memory') or {}).get('bytes'),
                  process_cpu_seconds=payload.get('process_cpu_seconds'), output_digest=payload.get('output_digest'),
                  gates={'freeze_and_bound_files_verified': gates.get('freeze_and_bound_files_verified'),
                         'checker_all_equal': (gates.get('checker') or {}).get('all_equal'),
                         'package_versions_equal_e4_freeze': gates.get('package_versions_equal_e4_freeze'),
                         'imports_inside_repository': all(value.get('inside_repository') for value in
                                                          (gates.get('imports') or {}).values()) if gates.get('imports') else None})
    if not completed and record['reason_code'] is None:
        record['reason_code'] = 'worker_incomplete'
    if isinstance(payload.get('report'), dict):
        record['report'] = report_summary(payload['report'])
    return record


class ThroughputStage:
    """Runs the planned E4c batches with the session rules; writes the public and private records."""

    def __init__(self, *, plan_path, freeze_path, throughput_plan_path, manifest, interpreters, public_dir, private_dir,
                 cwd, notify=None, host_check=None, attempt=FIRST_ATTEMPT, containment=None, load_times=None):
        self.plan_path, self.freeze_path, self.manifest = Path(plan_path), Path(freeze_path), manifest
        self.throughput_plan_path = Path(throughput_plan_path)
        self.plan = json.loads(self.throughput_plan_path.read_text(encoding='utf-8'))
        if self.plan.get('schema') != PLAN_SCHEMA or self.plan['timing_plan_sha256'] != harness.digest(self.plan_path):
            raise ValueError('The throughput plan is not bound to the E4 timing plan.')
        self.interpreters = {engine: Path(path) for engine, path in interpreters.items()}
        self.public_dir, self.private_dir, self.cwd = Path(public_dir), Path(private_dir), Path(cwd)
        self.notify = notify or (lambda record: print(json.dumps(record, sort_keys=True), flush=True))
        self.timeout = self.plan['timeout_seconds_per_job']
        self.environment = child_environment()
        self.host_check = host_check
        self.attempt = attempt
        self.containment = containment
        self.sampler = LoadSampler(load_times)
        self.processors = os.cpu_count()

    def outside_processes(self):
        """Count of Python processes outside this run before a batch; None if not taken."""
        if self.host_check is None:
            return None
        try:
            return len(self.host_check())
        except Exception:
            return None

    def command(self, job, arm, result):
        command = [str(self.interpreters[job['engine']]), '-I', '-B', '-X', 'utf8', str(WORKER),
                   '--plan', str(self.plan_path), '--freeze', str(self.freeze_path),
                   '--revision-freeze', str(harness.REVISION_FREEZE), '--engine', job['engine'],
                   '--input-id', job['input_id'], '--workflow', job['workflow'], '--arm', arm, '--result', str(result)]
        if self.manifest is not None:
            command += ['--private-inputs', str(self.manifest)]
        return command

    def load_before_launch(self, running):
        """Section 9.1 quiet rule, recorded for one job launch (never delays it)."""
        load = self.sampler.before_launch()
        busy = running/self.processors if self.processors else None
        idle = load['idle_fraction']
        return {**load, 'threshold': harness.E4_IDLE_THRESHOLD,
                'below_threshold': None if idle is None else idle < harness.E4_IDLE_THRESHOLD,
                'jobs_running': running, 'logical_processors': self.processors,
                'busy_fraction_of_running_jobs': busy,
                'busy_fraction_beyond_running_jobs': None if idle is None or busy is None else (1.-idle)-busy}

    def run_batch(self, run, killer, starts, ledger):
        """One batch at pool size run['workers']; each job record is written as the job ends.

        Returns (run record, job records). If the controller is interrupted, the running jobs are
        terminated with their process trees; their start records remain without a final record.
        """
        directory = self.private_dir/f"run_{run['run']:02d}"
        directory.mkdir(parents=True)
        events = lambda event: self.notify({'e4c_run': run['run'], 'e4_session': event})  # noqa: E731
        started_utc = now()
        outside = self.outside_processes()
        gate, state = harness.e4_launch_gate(events)
        pending, running, records = deque(self.plan['jobs']), {}, []
        completions = queue.Queue()
        batch_start, first, peak_running = None, True, 0
        mid = {'battery_refusals': 0, 'power_waited_seconds': 0}
        waits = []
        def finish(record):
            records.append(record)
            emit(ledger, record)
        try:
            while pending or running:
                while pending and len(running) < run['workers']:
                    job = pending.popleft()
                    launch = {'battery_refusals': 0, 'battery_wait_steps': 0, 'settle_wait_steps': 0,
                              'power_waited_seconds': 0}
                    if first:
                        power_before, first = state, False
                    else:
                        power_before = harness.power_state()
                        if power_before.get('ac_line') != 'online':
                            launch['battery_refusals'] += 1
                            events('launch_refused_ac_line_not_online')
                            paused = time.perf_counter()
                            power_before = harness.e4_restore_ac(launch, power_before)
                            resumed = time.perf_counter()
                            launch.update(wait_start_offset_seconds=paused-batch_start,
                                          wait_end_offset_seconds=resumed-batch_start)
                            waits.append({'job': job['job'], 'start_offset_seconds': paused-batch_start,
                                          'end_offset_seconds': resumed-batch_start, 'seconds': resumed-paused,
                                          'recorded_wait_seconds': launch['power_waited_seconds'],
                                          'battery_refusals': launch['battery_refusals'],
                                          'jobs_running_during_wait_start': len(running)})
                        mid['battery_refusals'] += launch['battery_refusals']
                        mid['power_waited_seconds'] += launch['power_waited_seconds']
                    result = directory/f"job_{job['job']:02d}.json"
                    log = (directory/f"job_{job['job']:02d}.log").open('wb')
                    entry = {'job': job, 'result': result, 'power_before': power_before, 'launch_gate': launch,
                             'load': self.load_before_launch(len(running)), 'launch_utc': now()}
                    emit(starts, {'label': LABEL, 'attempt': self.attempt, 'run': run['run'], 'pass': run['pass'],
                                  'workers': run['workers'], 'batch': run['batch'], 'arm': run['arm'],
                                  **{field: job[field] for field in JOB_FIELDS}, 'attempt_started_utc': entry['launch_utc']})
                    entry['launched'] = time.perf_counter()
                    batch_start = entry['launched'] if batch_start is None else batch_start
                    try:
                        process = subprocess.Popen(self.command(job, run['arm'], result), cwd=self.cwd,
                                                   env=self.environment, stdout=log, stderr=subprocess.STDOUT)
                    except OSError as error:
                        log.close()
                        finish(job_record(run, job, entry, {
                            'state': 'launch_failed', 'error': type(error).__name__, 'exit_code': None,
                            'ended': time.perf_counter(), 'ended_utc': now(), 'power_after': harness.power_state()},
                            batch_start, self.attempt))
                        continue
                    if self.containment is not None:
                        entry['launch_gate']['assigned_to_job_object'] = self.containment.assign(process)
                    entry.update(process=process, log=log)
                    threading.Thread(target=wait_for_job, args=(job['job'], process, self.timeout, killer, completions),
                                     daemon=True).start()
                    running[job['job']] = entry
                    peak_running = max(peak_running, len(running))
                if running:
                    event = next_completion(completions)
                    entry = running.pop(event['job'])
                    entry['log'].close()
                    finish(job_record(run, entry['job'], entry, event, batch_start, self.attempt))
        except BaseException:
            for entry in running.values():
                if entry['process'].poll() is None:
                    killer.terminate(entry['process'])
                entry['log'].close()
            raise
        records.sort(key=lambda record: record['job'])
        ends = [record['end_offset_seconds'] for record in records]
        states = [record['final_state'] for record in records]
        makespan = max(ends) if ends else None
        paused = sum(item['seconds'] for item in waits)
        record = {'label': LABEL, 'attempt': self.attempt,
                  'run': run['run'], 'pass': run['pass'], 'pool_order': run['pool_order'], 'workers': run['workers'],
                  'batch': run['batch'], 'arm': run['arm'], 'planned_jobs': len(self.plan['jobs']),
                  'started_utc': started_utc, 'finished_utc': now(), 'session_gate': gate, 'session_gate_power': state,
                  'makespan_seconds': makespan, 'max_concurrent_jobs': peak_running,
                  'completed_jobs': states.count('completed'), 'failed_jobs': states.count('failed'),
                  'timeout_jobs': states.count('timeout'), 'unstarted_jobs': len(self.plan['jobs'])-len(records),
                  'mid_batch_launch_refusals': mid['battery_refusals'],
                  'mid_batch_power_waited_seconds': mid['power_waited_seconds'],
                  'mid_batch_waits': waits, 'mid_batch_paused_seconds': paused,
                  'makespan_valid_for_T': makespan is not None and not waits,
                  'makespan_seconds_excluding_mid_batch_waits': None if makespan is None else makespan-paused,
                  'jobs_power_compromised': sum(item['power_compromised'] for item in records),
                  'background_load_flagged': gate['background_load_flagged'],
                  'python_processes_outside_this_run_before_batch': outside,
                  'sum_job_seconds': sum(item.get('seconds') or 0. for item in records),
                  'sum_job_wall_seconds': sum(item['wall_seconds'] for item in records)}
        record['power_compromised'] = record['jobs_power_compromised'] > 0 or mid['battery_refusals'] > 0
        return record, records

    def run(self):
        """All planned runs in order; returns the stage summary (also written to summary.json)."""
        if self.public_dir.exists() or self.private_dir.exists():
            raise ValueError('Use new throughput output folders; E4c is never re-run over a first attempt.')
        self.public_dir.mkdir(parents=True)
        self.private_dir.mkdir(parents=True)
        summary = {'schema': 'radaccord-revision-e4-throughput-summary-1', 'protocol_id': harness.REVISION_PROTOCOL_ID,
                   'experiment': 'E4c', 'label': LABEL, 'attempt': self.attempt, 'started_utc': now(),
                   'throughput_plan_sha256': harness.digest(self.throughput_plan_path),
                   'timing_plan_sha256': harness.digest(self.plan_path), 'freeze_sha256': harness.digest(self.freeze_path),
                   'planned_runs': len(self.plan['runs']), 'planned_job_executions': len(self.plan['runs'])*len(self.plan['jobs']),
                   'environments': {engine: harness.ENGINE_ENVIRONMENTS[engine] for engine in self.interpreters}}
        runs = []
        try:
            try:
                summary['stage_gates'] = gates = stage_gates(self.interpreters)
            except Exception as error:  # an interpreter that cannot start, an unreadable freeze record
                summary['stage_gates'] = gates = {'passed': False, 'exception_type': type(error).__name__}
            if not gates['passed']:
                summary['status'] = 'not_started_stage_gate_failed'
                return summary
            killer = harness.MemoryWatchdog(float(2**29))  # used only for its process-tree functions
            self.sampler.start()
            with (self.public_dir/'jobs.jsonl').open('w', encoding='utf-8', newline='\n') as jobs, \
                    (self.public_dir/'runs.jsonl').open('w', encoding='utf-8', newline='\n') as ledger, \
                    (self.public_dir/'job_starts.jsonl').open('w', encoding='utf-8', newline='\n') as starts:
                for run in self.plan['runs']:
                    self.notify({'e4c_run': run['run'], 'pass': run['pass'], 'workers': run['workers'], 'batch': run['batch'],
                                 'status': 'starting'})
                    record, _ = self.run_batch(run, killer, starts, jobs)
                    emit(ledger, record)
                    runs.append(record)
                    self.notify({'e4c_run': run['run'], 'makespan_seconds': record['makespan_seconds'],
                                 'completed_jobs': record['completed_jobs'], 'planned_jobs': record['planned_jobs']})
            summary['status'] = 'completed'
        except BaseException as error:
            summary.update(status='interrupted', exception_type=type(error).__name__)
            raise
        finally:
            self.sampler.stop()
            summary.update(finished_utc=now(), executed_runs=len(runs),
                           unstarted_runs=[run['run'] for run in self.plan['runs'][len(runs):]],
                           job_executions={state: sum(run[f'{state}_jobs'] for run in runs)
                                           for state in ('completed', 'failed', 'timeout', 'unstarted')},
                           runs_power_compromised=sum(run['power_compromised'] for run in runs),
                           runs_background_load_flagged=sum(run['background_load_flagged'] for run in runs),
                           runs_with_invalid_makespan=[run['run'] for run in runs if not run['makespan_valid_for_T']],
                           load_sampler=self.sampler.record(),
                           containment=None if self.containment is None else 'job processes assigned to the launcher job object',
                           makespans={f"run_{run['run']:02d}": {'pass': run['pass'], 'workers': run['workers'],
                                                                'batch': run['batch'],
                                                                'makespan_seconds': run['makespan_seconds'],
                                                                'makespan_valid_for_T': run['makespan_valid_for_T']}
                                      for run in runs})
            for name in ('jobs.jsonl', 'runs.jsonl', 'job_starts.jsonl'):
                if (self.public_dir/name).is_file():
                    summary[f"{name.split('.')[0]}_sha256"] = harness.digest(self.public_dir/name)
            with (self.public_dir/'summary.json').open('w', encoding='utf-8', newline='\n') as handle:
                handle.write(json.dumps(harness.json_value(summary), indent=1, sort_keys=True, allow_nan=False)+'\n')
        return summary
