"""Self-test of the E4 code on synthetic inputs only; no study image is opened.

Started with the ENV_PYR interpreter; it runs the extraction-side groups itself and then starts the
model and analysis groups in ENV_TOOLS (the interpreters come from the private roots manifest). The
scratch folder must lie under REVPRIV/selftest/.
  1. plan: the E4 timing plan built from the frozen coverage plan (public; no image is opened):
     the 24 inputs and 6 workflow configurations unchanged, mode timing, repeats 2, one warm-up pair,
     one native thread, 300 s; 144 slots per engine with one AB and one BA pair per cell; identical
     bytes when rebuilt; the analysis's slot recomputation equals the harness's planned_slots(); the
     E4c plan (48 jobs on the cubic 2 mm workflows, 20 runs: W ascending then descending, batch order
     reversed in the second pass); refusals of a plan with other sources;
  2. complexity: the line references of analysis/e4_complexity.json against the frozen files;
  3. refusals: the launcher refuses, without creating the E4 folders, when the output exists, when
     another launcher holds the attempt lock, when the analysis cut-off has passed (not at the
     cut-off itself), when the AC line is not online, when the launcher does not run in ENV_PYR,
     when the E0 gate record differs from the one bound in the freeze (the real record passes), when
     preflight fails (the real preflight, with the E4 code not yet committed), when another Python
     process runs on the host, when the process snapshot fails, and when a pre-start check fails (a
     private manifest that differs from the source plan); technical retries are refused without a
     first attempt, without a plain-text reason and when the rebuilt plan differs from the first
     attempt's; the exclusive-host rule on synthetic process tables (only the launcher, its
     descendants and its virtual-environment redirector are excluded; a Python ancestor further up
     counts) and the redirector recognised from its image path;
  4. end_to_end: a mini E4 through run_e4.launch on two synthetic sources (NIfTI files, a private
     manifest): plan and freeze written and hashed, and the start record written, before the first
     worker; both timing controllers with --e4-session (scripted power states and idle fractions: a
     refused launch with the 30-s and 120-s waits, a background-load flag and a power_compromised
     pair), serially; then E4c with pools W in {1, 2} (a refused job launch whose wait makes its
     batch makespan not valid, a power_compromised job, a load-flagged batch); the idle fraction
     recorded before every job launch (scripted processor times); the label and attempt on every
     E4c ledger line; every child process in the job object; the host monitor records a scripted
     outside Python process; every E4c job's native output digest and audited report equal the
     timing ledger's for the same source and engine; sleep prevention, interpreter flags and the
     outside-process counts recorded;
  5. throughput_failures: an input failing its hash check, a native arm that raises (a one-voxel
     ROI), a tampered private manifest, a job timeout with its process tree terminated and its
     process-tree peak recorded, and a stage whose environment gate fails;
  5b. stage_failures: a mini E4 whose MIRP interpreter cannot be started: the PyRadiomics timing
     completes, the MIRP controller's launch error and the E4c stage-gate exception are recorded,
     every public record is still written and the run is marked completed_with_stage_failures; then
     technical retry 1 (refused without a reason and out of order; run with identical plans; the
     first attempt unchanged; every record labelled 'technical retry 1'), and retry 2 refused because
     retry 1 completed;
  5c. containment: the job object ends a virtual-environment child and the processes its base
     interpreter starts when the handle closes (without it they survive); the load sampler on the
     real GetSystemTimes;
  6. models (ENV_TOOLS): the Table 4 summaries, the mixed model (exact group means in a balanced
     design, recovery of known effects and variance components, the optimiser fallback, bootstrap
     determinism, stratified resampling, failure accounting and the Wald rule), the scaling models
     (exact slopes, t intervals against statsmodels OLS, the unstratified source bootstrap with
     degenerate replicates counted and the secondary within-collection CI, bootstrap determinism,
     exclusions, interpretation rule over both CIs), the memory rule, speedups with an invalid
     makespan and projections;
  7. analysis (ENV_TOOLS): e4_analysis on fabricated full-size E4 records with known answers
     (including E2 full-volume records with the E2c context series and a retry folder that must not
     be read, one record on battery, and E0b-like ledgers with one differing cell); ledgers changed
     after their summaries (timing, jobs, runs, job starts) and an analysis file differing from the
     E4 freeze make checks_passed false and every table says so; W_mem from failed and timed-out
     jobs; an interrupted E4c stage counted job by job; an invalid makespan left out of T(W);
     power_compromised pairs and batches with rendered sensitivity sections; the mini run of group 4
     (with the real public E0b ledgers and the host-monitor intervals recomputed independently), the
     partial run of group 5b (integrity passes, completeness fails) and the technical retry; the
     committed analysis/e4_complexity.md equals the rendering of analysis/e4_complexity.json; outputs
     are renamed from a staging folder.
Public output that the harness must write under results/revision_2026_12/ is moved to the private
scratch folder and removed from the repository.

    <ENV_PYR> -I -B -X utf8 scripts/revision_2026_12/selftest_e4.py --roots <REVPRIV/roots.json> --scratch <REVPRIV/selftest/...>
"""
import sys

if __name__ == '__main__' and not (sys.flags.isolated and sys.flags.dont_write_bytecode and sys.flags.utf8_mode):
    raise SystemExit('Run with python -I -B -X utf8 (Section 1.2: isolated mode, no __pycache__).')

import argparse  # noqa: E402
from contextlib import contextmanager  # noqa: E402
from copy import deepcopy  # noqa: E402
from dataclasses import replace  # noqa: E402
from datetime import datetime, timedelta, timezone  # noqa: E402
import hashlib  # noqa: E402
import inspect  # noqa: E402
import json  # noqa: E402
import math  # noqa: E402
import os  # noqa: E402
from pathlib import Path  # noqa: E402
import re  # noqa: E402
import shutil  # noqa: E402
import subprocess  # noqa: E402
import tempfile  # noqa: E402
import threading  # noqa: E402
import time  # noqa: E402

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE/'analysis'))
ROOT = HERE.parents[1]
RESULTS = ROOT/'results'/'revision_2026_12'
PATH_PATTERN = re.compile(r'[A-Za-z]:[\\/]|\\\\|/Users/|/home/')
PYR_GROUPS = ('plan', 'complexity', 'refusals', 'end_to_end', 'throughput_failures', 'stage_failures', 'containment')
TOOLS_GROUPS = ('models', 'analysis')
GIB = 2**30
LABEL = 'Revision-stage, post hoc relative to the original frozen evaluation.'
RETRY_REASON = 'synthetic host restart during the MIRP controller (self-test)'


def check(condition, message):
    if not condition:
        raise SystemExit(f'SELFTEST FAILED: {message}')
    print(f'ok  {message}', flush=True)


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def lines(path):
    return [json.loads(line) for line in Path(path).read_text(encoding='utf-8').splitlines() if line.strip()]


def write_lines(path, rows):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    with Path(path).open('w', encoding='utf-8', newline='\n') as handle:
        for row in rows:
            handle.write(json.dumps(row, sort_keys=True)+'\n')


def no_paths(folder):
    text = ''.join(path.read_text(encoding='utf-8', errors='replace') for path in Path(folder).rglob('*')
                   if path.is_file() and path.suffix in ('.json', '.jsonl', '.md', '.txt'))
    return not PATH_PATTERN.search(text)


def tree_hashes(folder, skip=('technical_retry_',)):
    """{relative path: SHA-256} of every file under folder, leaving out subfolders whose name starts with skip."""
    found = {}
    for path in sorted(Path(folder).rglob('*')):
        parts = path.relative_to(folder).parts
        if path.is_file() and not any(part.startswith(skip) for part in parts):
            found[path.relative_to(folder).as_posix()] = sha(path)
    return found


def type7(values, p):
    values = sorted(values)
    h = (len(values)-1)*p
    low = math.floor(h)
    high = min(low+1, len(values)-1)
    return values[low]+(h-low)*(values[high]-values[low])


class FakeHost:
    """Scripted power states (by call number) and idle fractions (one per 5-s window); sleeps are only counted."""

    def __init__(self, power=None, idle=None):
        self.power, self.idle = dict(power or {}), list(idle or [])
        self.lock = threading.Lock()
        self.calls = self.time_calls = self.idle_time = self.busy_time = 0
        self.sleeps = []

    def power_state(self):
        with self.lock:
            self.calls += 1
            line = self.power.get(self.calls, 'online')
        return {'utc': 'synthetic', 'available': True, 'ac_line': line, 'battery_percent': 50,
                'power_scheme': {'guid': 'synthetic', 'name': 'synthetic'}}

    def system_times(self):
        with self.lock:
            self.time_calls += 1
            if self.time_calls % 2 == 0:
                fraction = self.idle.pop(0) if self.idle else 0.95
                self.idle_time += round(fraction*10**7)
                self.busy_time += 10**7-round(fraction*10**7)
            return self.idle_time, self.idle_time+self.busy_time//2, self.busy_time-self.busy_time//2

    def sleep(self, seconds):
        with self.lock:
            self.sleeps.append(seconds)


class ScriptedTimes:
    """GetSystemTimes replacement for the E4c load sampler: every call adds 0.9 s of idle time in 1 s of processor time."""

    def __init__(self):
        self.lock = threading.Lock()
        self.calls = 0

    def __call__(self):
        with self.lock:
            self.calls += 1
            calls = self.calls
        return 9*10**6*calls, 10**7*calls, 0


class MonitorScript:
    """Exclusive-host check of the mini run: only the host monitor's thread sees an outside Python process, in its
    snapshots 1 to 150 (about 30 s from the start of the timing stage)."""

    def __init__(self):
        self.lock = threading.Lock()
        self.calls = 0

    def __call__(self):
        if threading.current_thread().name != 'e4-host-monitor':
            return []
        with self.lock:
            self.calls += 1
            calls = self.calls
        return [{'pid': 4242, 'image': 'python.exe'}] if calls <= 150 else []


# ================================================================ ENV_PYR groups

def pyr_imports():
    global harness, run_e4, e4_throughput, tm, ea, np
    import revision_harness as harness
    import run_e4
    import e4_throughput
    import timing_model as tm
    import e4_analysis as ea
    import numpy as np


@contextmanager
def fake_host(host):
    saved = harness.power_state, harness.system_times, time.sleep
    harness.power_state, harness.system_times, time.sleep = host.power_state, host.system_times, host.sleep
    try:
        yield host
    finally:
        harness.power_state, harness.system_times, time.sleep = saved


@contextmanager
def public_folder(name):
    """A public folder under results/revision_2026_12/, always removed again."""
    public = RESULTS/f'_selftest_e4_{os.getpid()}_{name}'
    try:
        yield public
    finally:
        shutil.rmtree(public, ignore_errors=True)


def refused_launch(setup, **kwargs):
    """run_e4.launch that must refuse; returns (refused, the newest refusal record or None)."""
    try:
        run_e4.launch(setup, **kwargs)
        refused = False
    except SystemExit:
        refused = True
    records = sorted(setup.refusal_dir.glob('refused_*.json')) if setup.refusal_dir.is_dir() else []
    return refused, json.loads(records[-1].read_text(encoding='utf-8')) if records else None


def plan_group(state):
    source = json.loads(run_e4.SOURCE_PLAN.read_text(encoding='utf-8'))
    check(sha(run_e4.SOURCE_PLAN) == run_e4.SOURCE_PLAN_SHA256, 'the frozen coverage plan has its frozen SHA-256')
    plan = run_e4.build_timing_plan(source, run_e4.SOURCE_PLAN_SHA256, 'protocol/prospective_operational/coverage_plan.json',
                                    run_e4.EXPECTED_SOURCES)
    again = run_e4.build_timing_plan(json.loads(run_e4.SOURCE_PLAN.read_text(encoding='utf-8')), run_e4.SOURCE_PLAN_SHA256,
                                     'protocol/prospective_operational/coverage_plan.json', run_e4.EXPECTED_SOURCES)
    check(run_e4.plan_bytes(plan) == run_e4.plan_bytes(again), 'the E4 timing plan is byte-identical when rebuilt')
    check(plan['inputs'] == source['inputs'] and plan['workflows'] == source['workflows']
          and plan['selected_inputs'] == source['selected_inputs'],
          'inputs, selected inputs and the six workflow configurations are those of the frozen coverage plan')
    check({key: plan[key] for key in run_e4.TIMING_SETTINGS} == run_e4.TIMING_SETTINGS
          and plan['timeout_seconds_per_pair'] == 300 and plan['repeats'] == 2 and plan['warmup_pairs_per_worker'] == 1,
          'mode timing, repeats 2, one warm-up pair, one native thread, 300 s per worker')
    counts = {}
    for item in plan['inputs']:
        counts[item['collection']] = counts.get(item['collection'], 0)+1
    check(counts == {'Task02_Heart': 12, 'Task06_Lung': 12}, '24 frozen crops: 12 Heart and 12 Lung')
    for engine in harness.ENGINES:
        slots = harness.planned_slots(plan, engine)
        cells = {}
        for slot in slots:
            cells.setdefault((slot['input_id'], slot['workflow']), []).append(slot['order'])
        check(len(slots) == 144 and len(cells) == 72 and all(sorted(value) == ['AB', 'BA'] for value in cells.values()),
              f'{engine}: 144 slots, 72 cells, one AB and one BA measured pair per cell')
        check(ea.planned_slots(plan, engine) == slots, f"{engine}: the analysis's slot recomputation equals planned_slots()")
    check(plan['intention_to_evaluate_pairs'] == 288 and plan['native_planned_pairs'] == 288,
          '288 measured pairs (and 288 warm-up pairs) in the plan')
    check(not PATH_PATTERN.search(json.dumps(plan)), 'the plan holds no absolute path')
    throughput = e4_throughput.build_throughput_plan(plan, 'x'*64)
    jobs, runs = throughput['jobs'], throughput['runs']
    check(len(jobs) == 48 and {job['workflow'] for job in jobs} == {'cubic_2_mr', 'cubic_2_ct'}
          and all(job['workflow'] == f"cubic_2_{job['modality']}" for job in jobs)
          and [job['engine'] for job in jobs[:4]] == ['pyradiomics', 'mirp', 'pyradiomics', 'mirp'],
          'E4c: 48 jobs (24 sources x 2 engines) on the cubic 2 mm workflow, PyRadiomics then MIRP per source')
    expected = [(1, w, batch) for w in (1, 2, 4, 8, 12) for batch in ('native_only', 'audited_only')] + \
               [(2, w, batch) for w in (12, 8, 4, 2, 1) for batch in ('audited_only', 'native_only')]
    check([(run['pass'], run['workers'], run['batch']) for run in runs] == expected
          and all(run['arm'] == {'native_only': 'A', 'audited_only': 'B'}[run['batch']] for run in runs),
          'E4c: 20 runs, W ascending then descending, batch order reversed in the second pass')
    check({'job_launch_idle_fraction', 'makespan_validity'} <= set(throughput['session_rules'])
          and throughput['label'] == LABEL, 'E4c plan: the per-job idle-fraction record and the makespan validity rule '
                                            'are stated; the plan carries the label')
    try:
        run_e4.build_timing_plan(source, 'x', 'x', {'Task02_Heart': 12})
        refused = False
    except ValueError:
        refused = True
    check(refused, 'refused: a source plan with other sources than expected')
    missing = [name for name in run_e4.FREEZE_EXTRA_FILES if not (ROOT/name).is_file()]
    check(not missing, f'every file bound by the E4 freeze exists ({len(run_e4.FREEZE_EXTRA_FILES)} files)')
    check(set(ea.CODE_FILES) <= set(run_e4.FREEZE_EXTRA_FILES),
          'every analysis code file the analysis compares with the freeze is bound by the E4 freeze')
    state['plan'] = plan


def complexity_group(state):
    table = json.loads(ea.COMPLEXITY.read_text(encoding='utf-8'))
    result = ea.complexity_check(table)
    check(result['passed'] and result['rows_checked'] == len(table['rows']),
          f"complexity table: {result['rows_checked']} rows, every line reference and file SHA-256 verified, every "
          f"function of operators.py and numerics.py covered")
    from radaccord.legacy import sampling_contracts
    check(table['notation']['block_size'] == sampling_contracts._BLOCK_VOXELS == 131072,
          'complexity table: B equals the frozen block size 131,072')
    broken = deepcopy(table)
    broken['rows'][0]['lines'] = [broken['rows'][0]['lines'][0]+1, broken['rows'][0]['lines'][1]]
    broken['rows'] = broken['rows'][:-4]
    result = ea.complexity_check(broken)
    check(not result['passed'] and result['line_reference_errors'] and result['functions_without_row'],
          'complexity check: a shifted line reference and a missing function are detected')


def write_sources(folder, specs):
    """Synthetic image/mask pairs as NIfTI (MR float32, CT int16); returns plan entries and the manifest path.

    A spec is (identity, collection, modality, seed) or (..., 'one_voxel'), whose mask keeps a single
    ROI voxel (PyRadiomics refuses to extract features from it).
    """
    import SimpleITK as sitk
    folder.mkdir(parents=True, exist_ok=True)
    entries, manifest = [], {}
    for spec in specs:
        identity, collection, modality, seed = spec[:4]
        image, mask = harness.pair_synthetic(seed)
        if spec[4:] == ('one_voxel',):
            values = np.zeros(sitk.GetArrayFromImage(mask).shape, dtype=np.uint8)
            values[tuple(size//2 for size in values.shape)] = 1
            single = sitk.GetImageFromArray(values)
            single.CopyInformation(mask)
            mask = single
        if modality == 'ct':
            values = np.round(sitk.GetArrayFromImage(image)).astype(np.int16)
            converted = sitk.GetImageFromArray(values)
            converted.CopyInformation(image)
            image = converted
        else:
            image = sitk.Cast(image, sitk.sitkFloat32)
        paths = {'image': folder/f'{identity}_image.nii.gz', 'mask': folder/f'{identity}_mask.nii.gz'}
        sitk.WriteImage(image, str(paths['image']))
        sitk.WriteImage(mask, str(paths['mask']))
        rank = 1+sum(entry['collection'] == collection for entry in entries)
        entries.append({'id': identity, 'kind': 'image', 'modality': modality, 'collection': collection,
                        'selection_rank': rank, 'image_sha256': sha(paths['image']), 'mask_sha256': sha(paths['mask'])})
        manifest[identity] = {key: str(value) for key, value in paths.items()}
    path = folder/'manifest.json'
    path.write_text(json.dumps(manifest, indent=2)+'\n', encoding='utf-8')
    return entries, path


def source_plan(entries, manifest, folder):
    frozen = json.loads(run_e4.SOURCE_PLAN.read_text(encoding='utf-8'))
    value = {'schema_version': harness.SCHEMA, 'mode': 'coverage', 'repeats': 1, 'warmup_pairs_per_worker': 0,
             'native_threads': 1, 'timeout_seconds_per_pair': 300, 'inputs': entries,
             'selected_inputs': [{**entry, 'exclusion_reasons': [], 'source_eligible': True,
                                  'status': 'prepared_and_verified'} for entry in entries],
             'workflows': frozen['workflows'], 'selected_volume_slots': len(entries),
             'source_eligible_volume_slots': len(entries), 'prepared_volume_slots': len(entries),
             'provenance': {'private_manifest_sha256': sha(manifest), 'note': 'synthetic self-test source plan'}}
    path = folder/'synthetic_source_plan.json'
    path.write_text(json.dumps(value, indent=2)+'\n', encoding='utf-8')
    return path


def interpreters(roots):
    return {engine: Path(roots['environments'][name]) for engine, name in run_e4.ENVIRONMENTS.items()}


def synthetic_setup(state, work, public, source, manifest, expected, controller=None, pools=(1, 2), host_check=None,
                    e0_record=None, attempt=0, reason=None, clock=None):
    # Other work may run Python on this machine while the self-test runs; the exclusive-host check is
    # replaced here and tested separately (refusals group). The E0 gate reads the real gate record (read only).
    first_public, first_private = public/'E4', work/'E4'
    folder = f'technical_retry_{attempt}'
    return run_e4.Setup(roots_path=state['roots_path'], public_base=first_public/folder if attempt else first_public,
                        private_base=first_private/folder if attempt else first_private,
                        refusal_dir=work/'E4_refused_launches', source_plan=source, source_plan_sha256=None,
                        manifest=manifest, manifest_label='synthetic self-test manifest', expected_sources=expected,
                        interpreters=interpreters(state['roots']), controller_script=controller or HERE/'revision_harness.py',
                        pools=pools, job_timeout=300, host_check=host_check or (lambda: []),
                        e0_record=e0_record or Path(state['roots']['roots']['REVPRIV'])/'replay'/'replay_gate.json',
                        lock_path=work/'E4_attempt.lock', attempt=attempt, first_public_base=first_public,
                        first_private_base=first_private, retry_reason=reason, clock=clock, monitor_seconds=0.2,
                        load_times=ScriptedTimes())


def real_preflight(state):
    if 'preflight' not in state:
        state['preflight'] = run_e4.preflight(state['roots_path'], 'E4', [*run_e4.ENVIRONMENTS.values(), 'ENV_TOOLS'],
                                              required_files=[HERE/name for name in run_e4.CODE_FILES])
    return state['preflight']


def passing_preflight(state):
    passed, public_record, private_record = real_preflight(state)
    stub_public = {**deepcopy(public_record), 'passed': True,
                   'selftest': 'the real preflight ran; its result is replaced so that the synthetic run proceeds'}
    return lambda *args, **kwargs: (True, deepcopy(stub_public), deepcopy(private_record))


def refusals_group(state):
    work = Path(tempfile.mkdtemp(prefix='e4_refusals_', dir=state['scratch']))
    entries, manifest = write_sources(work/'inputs', [('synthetic_heart_01', 'Synthetic_Heart', 'mr', 987654)])
    source = source_plan(entries, manifest, work)
    expected = {'Synthetic_Heart': 1}
    with public_folder('refusals') as public:
        setup = synthetic_setup(state, work, public, source, manifest, expected)
        (setup.public_base).mkdir(parents=True)
        try:
            run_e4.launch(setup)
            refused = False
        except SystemExit:
            refused = True
        check(refused and not setup.private_base.exists() and not setup.refusal_dir.exists()
              and not setup.lock_path.exists(), 'refused: the E4 output folder exists (nothing written)')
        shutil.rmtree(public)
        lock = run_e4.AttemptLock(setup.lock_path)
        check(lock.acquire(), 'the attempt lock can be taken')
        refused, last = refused_launch(setup)
        lock.release()
        check(refused and not public.exists() and not setup.private_base.exists()
              and last['reason'] == 'another_e4_launcher_holds_the_attempt_lock',
              'refused: another E4 launcher holds the attempt lock (private refusal record only)')
        cutoff = run_e4.analysis_cutoff()
        check(cutoff == datetime(2027, 1, 4, 23, 59, tzinfo=timezone.utc), 'analysis cut-off read from the freeze record: '
                                                                           '2027-01-04 23:59 UTC')
        late = synthetic_setup(state, work, public, source, manifest, expected, clock=lambda: cutoff+timedelta(seconds=1))
        refused, last = refused_launch(late)
        check(refused and not public.exists() and not setup.private_base.exists() and last['reason'] == 'analysis_cutoff_passed',
              'refused: the analysis cut-off has passed')
        at_cutoff = synthetic_setup(state, work, public, source, manifest, expected, clock=lambda: cutoff)
        with fake_host(FakeHost(power={1: 'offline'})):
            refused, last = refused_launch(at_cutoff)
        check(refused and last['reason'] == 'ac_line_not_online_at_launch' and not public.exists(),
              'at the cut-off itself the launch is not refused for time (the next check, the AC line, refuses here)')
        with fake_host(FakeHost(power={1: 'offline'})):
            refused, last = refused_launch(setup)
        check(refused and not public.exists() and not setup.private_base.exists()
              and last['reason'] == 'ac_line_not_online_at_launch',
              'refused: AC line not online at launch; only a private refusal record, no E4 folder')
        other = replace(setup, interpreters={**setup.interpreters, 'pyradiomics': setup.interpreters['mirp']})
        with fake_host(FakeHost()):
            refused, last = refused_launch(other)
        check(refused and not public.exists() and last['reason'] == 'launcher_not_in_a_frozen_engine_environment',
              'refused: the launcher does not run in ENV_PYR')
        gate = run_e4.e0_gate(setup.e0_record)
        check(gate['passed'] and all(gate['checks'].values()),
              'E0 gate: the freeze record shows PASS with 144/144 slots and the gate record has its frozen SHA-256')
        tampered_gate = work/'replay_gate_copy.json'
        tampered_gate.write_bytes(Path(setup.e0_record).read_bytes()+b' ')
        no_e0 = synthetic_setup(state, work, public, source, manifest, expected, e0_record=tampered_gate)
        with fake_host(FakeHost()):
            refused, last = refused_launch(no_e0)
        check(refused and not public.exists() and not setup.private_base.exists() and last['reason'] == 'e0_gate_failed'
              and last['e0_gate']['checks'] == {'verdict_pass': True, 'slots_144_of_144': True,
                                                'record_sha256_equals_freeze': False},
              'refused: the E0 gate record differs from the one bound in the freeze')
        passed, public_record, private_record = real_preflight(state)
        failing = {**deepcopy(public_record), 'passed': False}
        with fake_host(FakeHost()):
            refused, last = refused_launch(setup, preflight_function=lambda *a, **k: (False, failing, deepcopy(private_record)))
        failed = sorted(key for key, value in public_record['checks'].items() if not value)
        check(refused and not public.exists() and not setup.private_base.exists() and last['reason'] == 'preflight_failed',
              'refused: preflight failed (the E4 folders are not created; a private refusal record is written)')
        print(f"--  the real preflight now: passed {passed}; failing checks: {', '.join(failed) or 'none'}", flush=True)
        stub = passing_preflight(state)
        busy = synthetic_setup(state, work, public, source, manifest, expected,
                               host_check=lambda: [{'pid': 4242, 'image': 'python.exe'}])
        with fake_host(FakeHost()):
            refused, last = refused_launch(busy, preflight_function=stub)
        check(refused and not public.exists() and not setup.private_base.exists()
              and last['reason'] == 'other_python_processes_running' and last['processes'] == [{'pid': 4242, 'image': 'python.exe'}],
              'refused: another Python process runs on the host (exclusive-host rule); only a private refusal record')
        def failing_snapshot():
            raise OSError('synthetic')
        broken = synthetic_setup(state, work, public, source, manifest, expected, host_check=failing_snapshot)
        with fake_host(FakeHost()):
            refused, last = refused_launch(broken, preflight_function=stub)
        check(refused and not public.exists() and last['reason'] == 'process_snapshot_failed',
              'refused: the process snapshot of the exclusive-host check fails')
        tampered = work/'manifest_differs.json'
        tampered.write_bytes(manifest.read_bytes()+b' ')
        differing = synthetic_setup(state, work, public, source, tampered, expected)
        with fake_host(FakeHost()):
            refused, last = refused_launch(differing, preflight_function=stub)
        check(refused and not public.exists() and not setup.private_base.exists() and last['reason'] == 'pre_start_check_failed'
              and last['message'] == 'The private manifest differs from the one bound in the source plan.',
              'refused before any E4 folder exists: a pre-start check fails (the private manifest differs from the one '
              'bound in the source plan)')
        no_first = synthetic_setup(state, work, public, source, manifest, expected, attempt=1, reason=RETRY_REASON)
        with fake_host(FakeHost()):
            refused, last = refused_launch(no_first, preflight_function=stub)
        check(refused and not public.exists() and last['reason'] == 'technical_retry_first_attempt_records_missing',
              'technical retry refused: there is no first attempt')
        for reason in (None, 'short', 'host restart; see run/logs for details'):
            unexplained = synthetic_setup(state, work, public, source, manifest, expected, attempt=1, reason=reason)
            with fake_host(FakeHost()):
                refused, last = refused_launch(unexplained, preflight_function=stub)
            check(refused and last['reason'] == 'technical_retry_reason_missing_or_not_plain_text',
                  f'technical retry refused: reason {reason!r} is missing or not plain text without a path')
        # A first attempt whose timing plan differs from the plan rebuilt now.
        first_plan = public/'E4'/'plan'
        first_plan.mkdir(parents=True)
        (work/'E4').mkdir()
        for name in ('timing_plan.json', 'timing_freeze.json', 'throughput_plan.json', 'plan_record.json'):
            (first_plan/name).write_text('{"synthetic": "%s"}\n' % name, encoding='utf-8')
        for name in ('preflight.json', 'run_record_start.json'):
            (public/'E4'/name).write_text('{}\n', encoding='utf-8')
        planned = synthetic_setup(state, work, public, source, manifest, expected, attempt=1, reason=RETRY_REASON)
        with fake_host(FakeHost()):
            refused, last = refused_launch(planned, preflight_function=stub)
        check(refused and last['reason'] == 'pre_start_check_failed'
              and last['message'] == "The timing plan rebuilt now differs from the first attempt's timing plan."
              and not planned.public_base.exists() and not planned.private_base.exists(),
              'technical retry refused: the plan rebuilt now differs from the first attempt\'s (no retry folder written)')
    table = {4: (0, 'System'), 90: (80, 'python.exe'), 100: (90, 'bash.exe'), 101: (100, 'python.exe'),
             102: (101, 'python.exe'), 103: (102, 'python.exe'), 104: (103, 'python.exe'), 105: (104, 'conhost.exe'),
             200: (4, 'python.exe'), 201: (200, 'pythonw.exe'), 300: (4, 'notepad.exe'), 400: (999, 'Python3.13.exe'),
             500: (500, 'python.exe')}
    found = run_e4.foreign_python_processes(table, own=102, redirector=101)
    check([item['pid'] for item in found] == [90, 200, 201, 400, 500],
          'exclusive-host rule: the launcher, its descendants and its venv redirector are excluded; a Python ancestor '
          'above the shell counts, as do other python*.exe processes (also with a missing parent or a self-parented '
          'entry); other images do not')
    found = run_e4.foreign_python_processes(table, own=102, redirector=None)
    check([item['pid'] for item in found] == [90, 101, 200, 201, 400, 500],
          'exclusive-host rule: without a recognised redirector the Python parent counts as well')
    mirp = str(interpreters(state['roots'])['mirp'])
    check(run_e4.launcher_redirector(table, 102, interpreter=sys.executable, path_of=lambda pid: sys.executable) == 101
          and run_e4.launcher_redirector(table, 102, interpreter=sys.executable, path_of=lambda pid: mirp) is None
          and run_e4.launcher_redirector(table, 102, interpreter=sys.executable, path_of=lambda pid: None) is None
          and run_e4.launcher_redirector(table, 101, interpreter=sys.executable, path_of=lambda pid: sys.executable) is None,
          'redirector: the parent counts as the launcher\'s redirector only if it is a python image whose path is the '
          'same file as sys.executable')
    live = run_e4.process_table()
    check(run_e4.launcher_redirector(live, os.getpid()) is not None,
          'redirector: this process\'s ENV_PYR virtual-environment interpreter is recognised from its image path')
    real = run_e4.foreign_python_processes()
    check(isinstance(real, list) and all(set(item) == {'pid', 'image'} for item in real),
          f'exclusive-host rule on this host now: {len(real)} other Python process(es) (informational)')


WRAPPER = '''"""Self-test controller: the revision harness with scripted power states (private scratch file)."""
import json
import sys
import threading
import time
sys.path.insert(0, {code!r})
import revision_harness as harness
SCRIPTS = {scripts!r}


{host}


engine = sys.argv[sys.argv.index('--engine')+1]
host = FakeHost(**SCRIPTS[engine])
harness.power_state, harness.system_times, time.sleep = host.power_state, host.system_times, host.sleep
try:
    harness.main(sys.argv[1:])
except Exception as error:
    print(json.dumps({{'completed': False, 'reason_code': 'benchmark_preflight_failed',
                      'exception_type': type(error).__name__}}), flush=True)
    raise SystemExit(2)
'''


def scripted_controller(work, scripts):
    controller = work/'scripted_controller.py'
    controller.write_text(WRAPPER.format(code=str(HERE), scripts=scripts, host=inspect.getsource(FakeHost)), encoding='utf-8')
    return controller


def end_to_end_group(state):
    work = Path(tempfile.mkdtemp(prefix='e4_end_to_end_', dir=state['scratch']))
    specs = [('synthetic_heart_01', 'Synthetic_Heart', 'mr', 987654), ('synthetic_lung_01', 'Synthetic_Lung', 'ct', 24680)]
    entries, manifest = write_sources(work/'inputs', specs)
    source = source_plan(entries, manifest, work)
    controller = scripted_controller(work, {'pyradiomics': {'power': {1: 'offline', 11: 'offline'}, 'idle': [0.95]+[0.5]*13},
                                            'mirp': {'power': {}, 'idle': []}})
    passed, public_preflight, private_preflight = real_preflight(state)
    stub = passing_preflight(state)
    host = FakeHost(power={5: 'offline', 11: 'offline'}, idle=[0.95]+[0.5]*13)
    with public_folder('end_to_end') as public:
        setup = synthetic_setup(state, work, public, source, manifest, {'Synthetic_Heart': 1, 'Synthetic_Lung': 1},
                                controller=controller, host_check=MonitorScript())
        started = time.perf_counter()
        with fake_host(host):
            record = run_e4.launch(setup, preflight_function=stub)
        state['end_to_end_seconds'] = time.perf_counter()-started
        copy = work/'public_copy'
        shutil.copytree(setup.public_base, copy)
        refused, last = refused_launch(synthetic_setup(state, work, public, source, manifest,
                                                       {'Synthetic_Heart': 1, 'Synthetic_Lung': 1}, attempt=1,
                                                       reason=RETRY_REASON), preflight_function=stub)
        check(refused and last['reason'] == 'technical_retry_previous_attempt_completed'
              and not (setup.public_base/'technical_retry_1').exists(),
              'technical retry refused: the first attempt completed')
    check(not public.exists(), 'the public self-test folder was removed from results/revision_2026_12/')
    check(record['status'] == 'completed' and record['stray_files_in_working_directory'] == 0,
          f"mini E4 completed in {state['end_to_end_seconds']:.0f} s with no stray file in the working directory")
    counts = record['exclusive_host']['python_processes_outside_this_run']
    check(record['system_sleep_prevented'] is True and record['refused_launches_before_this_launch'] == []
          and record['e0_gate']['passed'] is True and record['attempt'] == 'first attempt'
          and record['interpreter_flags'] == {'isolated': True, 'dont_write_bytecode': True, 'utf8_mode': True}
          and counts == {'at_launch': 0, 'before_timing_pyradiomics': 0, 'before_timing_mirp': 0, 'before_throughput': 0,
                         'at_finish': 0},
          'run record: E0 gate passed; sleep prevention requested; interpreter flags -I -B -X utf8; no earlier refusal; '
          'outside-process counts before every stage')
    check(record['containment']['created'] and record['containment']['processes_assigned'] == 2+32
          and record['containment']['errors'] == []
          and all(value['assigned_to_job_object'] for value in record['timing'].values()),
          'job object: both controllers and all 32 E4c jobs were assigned to the launcher\'s kill-on-close job object')
    for name in ('preflight.json', 'run_record_start.json', 'run_record.json', 'host_monitor.jsonl', 'plan/plan_record.json',
                 'plan/timing_plan.json', 'plan/timing_freeze.json', 'plan/throughput_plan.json', 'throughput/jobs.jsonl',
                 'throughput/runs.jsonl', 'throughput/job_starts.jsonl', 'throughput/summary.json'):
        check((copy/name).is_file(), f'public output present: {name}')
    plan_record = json.loads((copy/'plan'/'plan_record.json').read_text(encoding='utf-8'))
    start_record = json.loads((copy/'run_record_start.json').read_text(encoding='utf-8'))
    plan_path, freeze_path = copy/'plan'/'timing_plan.json', copy/'plan'/'timing_freeze.json'
    check(plan_record['timing_plan_sha256'] == sha(plan_path) and plan_record['timing_freeze_sha256'] == sha(freeze_path)
          and plan_record['throughput_plan_sha256'] == sha(copy/'plan'/'throughput_plan.json')
          and plan_record['private_manifest_sha256'] == sha(manifest) and plan_record['attempt'] == 'first attempt'
          and 'carries no label' in plan_record['freeze_format_note'],
          'plan record binds the plans, the freeze and the manifest; it states that the frozen-format freeze carries no '
          'label')
    check(start_record['status'] == 'started' and start_record['label'] == LABEL and start_record['plans'] == plan_record
          and start_record['e0_gate']['passed'] and start_record['attempt'] == 'first attempt',
          'start record written before the first worker: status started, label, plans and E0 gate')
    freeze = json.loads(freeze_path.read_text(encoding='utf-8'))
    check(freeze['plan_sha256'] == sha(plan_path) and freeze['private_inputs_sha256'] == sha(manifest)
          and set(run_e4.FREEZE_EXTRA_FILES) <= set(freeze['files'])
          and freeze['environments']['pyradiomics']['inventory_sha256']
          == private_preflight['inventories']['ENV_PYR']['inventory_sha256'],
          'the freeze binds the plan, the private manifest, the E4 code and the re-recorded inventories')
    plan = json.loads(plan_path.read_text(encoding='utf-8'))
    first_start = {}
    rows = {}
    for engine in harness.ENGINES:
        folder = copy/'timing'/engine
        rows[engine] = lines(folder/'cases.jsonl')
        starts = lines(folder/'attempt_starts.jsonl')
        first_start[engine] = starts[0]['attempt_started_utc']
        metadata = json.loads((folder/'run_metadata.json').read_text(encoding='utf-8'))
        slots = harness.planned_slots(plan, engine)
        check(len(rows[engine]) == len(slots) == 12 and all(row['completed'] and row['native_values_unchanged']
                                                            and row['warmup_comparison']['native_values_unchanged']
                                                            for row in rows[engine]),
              f'{engine}: 12 slots completed; exact preservation on warm-up and measured pairs')
        check([{key: row[key] for key in slots[0]} for row in rows[engine]] == slots,
              f'{engine}: ledger order and descriptors equal planned_slots()')
        check(metadata['revision']['options']['e4_session'] is True and 'e4_host' in metadata['revision']
              and all('revision_e4_session' in row for row in rows[engine]),
              f'{engine}: E4 session rules active, host recorded, every pair carries its session record')
        check(all(row['native_vectors']['completed'] and all(arm['digest_equals_record'] for arm in row['native_vectors']['arms'].values())
                  for row in rows[engine]), f'{engine}: native vectors kept privately and reproduce the ledger digests')
    check(plan_record['written_utc'] < first_start['pyradiomics'] and start_record['started_utc'] < first_start['pyradiomics'],
          'plan record and start record written before the first worker')
    check(record['timing']['pyradiomics']['finished_utc'] <= record['timing']['mirp']['started_utc']
          and record['timing']['mirp']['finished_utc'] <= record['throughput']['started_utc'],
          'serial order: PyRadiomics controller, then MIRP controller, then E4c')
    first, second = (row['revision_e4_session'] for row in rows['pyradiomics'][:2])
    check(first['battery_refusals'] == 1 and first['power_waited_seconds'] == 150 and not first['power_compromised']
          and second['background_load_flagged'] and second['load_waited_seconds'] == 120 and second['power_compromised']
          and not any(row['revision_e4_session']['power_compromised'] or row['revision_e4_session']['battery_refusals']
                      for row in rows['pyradiomics'][2:]+rows['mirp']),
          'timing: refused launch (30 s + 120 s), load-flagged and power_compromised pairs recorded where scripted')
    runs = lines(copy/'throughput'/'runs.jsonl')
    jobs = lines(copy/'throughput'/'jobs.jsonl')
    job_starts = lines(copy/'throughput'/'job_starts.jsonl')
    summary = json.loads((copy/'throughput'/'summary.json').read_text(encoding='utf-8'))
    expected = [(1, 1, 'native_only'), (1, 1, 'audited_only'), (1, 2, 'native_only'), (1, 2, 'audited_only'),
                (2, 2, 'audited_only'), (2, 2, 'native_only'), (2, 1, 'audited_only'), (2, 1, 'native_only')]
    check([(run['pass'], run['workers'], run['batch']) for run in runs] == expected
          and all(run['completed_jobs'] == 4 for run in runs) and len(jobs) == 32,
          'E4c: 8 runs in the planned order, 4 of 4 jobs completed in each')
    check(all(item['label'] == LABEL and item['attempt'] == 'first attempt' for item in runs+jobs+job_starts+[summary]),
          'E4c: every line of jobs.jsonl, runs.jsonl and job_starts.jsonl, and the summary, carry the label and the attempt')
    check(all(tm.max_concurrency([job for job in jobs if job['run'] == run['run']]) <= run['workers'] for run in runs)
          and any(run['max_concurrent_jobs'] == 2 for run in runs if run['workers'] == 2)
          and all(run['max_concurrent_jobs'] == 1 for run in runs if run['workers'] == 1),
          'E4c: never more than W jobs at once; W = 2 runs two jobs at once')
    processors = os.cpu_count()
    loads = [job['load_before_launch'] for job in jobs]
    check(all(load['idle_fraction'] == 0.9 and load['jobs_running'] <= job['workers']-1
              and load['busy_fraction_of_running_jobs'] == load['jobs_running']/processors
              and abs(load['busy_fraction_beyond_running_jobs']-(0.1-load['jobs_running']/processors)) < 1e-12
              and load['below_threshold'] is False and load['window_seconds'] > 0 for job, load in zip(jobs, loads))
          and any(load['jobs_running'] == 1 for load in loads),
          'E4c: the idle fraction over the 5 s before every job launch is recorded (scripted 0.9), with the jobs '
          'running and their share of the logical processors')
    run0, run1 = runs[0], runs[1]
    job1 = next(job for job in jobs if job['run'] == 0 and job['job'] == 1)
    wait = run0['mid_batch_waits'][0] if run0['mid_batch_waits'] else {}
    check(run0['mid_batch_launch_refusals'] == 1 and run0['mid_batch_power_waited_seconds'] == 150
          and run0['power_compromised'] and job1['launch_gate']['battery_wait_steps'] == 1
          and job1['launch_gate']['settle_wait_steps'] == 4 and job1['power_compromised']
          and len(run0['mid_batch_waits']) == 1 and wait['job'] == 1 and wait['recorded_wait_seconds'] == 150
          and 0 <= wait['start_offset_seconds'] <= wait['end_offset_seconds'] and run0['makespan_valid_for_T'] is False
          and abs(run0['makespan_seconds_excluding_mid_batch_waits']-(run0['makespan_seconds']-wait['seconds'])) < 1e-9
          and all(run['makespan_valid_for_T'] for run in runs[1:]) and summary['runs_with_invalid_makespan'] == [0],
          'E4c: a job launch refused on battery waits 30 s + 120 s; the wait and its place in the batch are recorded, '
          'the job and its batch are power_compromised and the batch makespan is not a valid T(W)')
    check(run1['background_load_flagged'] and run1['session_gate']['load_waited_seconds'] == 120
          and not any(run['power_compromised'] or run['background_load_flagged'] for run in runs[2:]),
          'E4c: a batch launched after 120 s of background load is flagged; later batches are clean')
    check(all(run['python_processes_outside_this_run_before_batch'] == 0 for run in runs),
          'E4c: the outside-process count is recorded before every batch')
    check(all(job['final_state'] == 'completed' and 0 < job['seconds'] < job['wall_seconds'] and job['peak_memory_bytes'] > 0
              and all(job['gates'].values()) and job['launch_gate']['assigned_to_job_object'] for job in jobs),
          'E4c: each job passed its gates; timer-scope time below wall time; peak memory recorded')
    agree = True
    for job in jobs:
        cubic = [row for row in rows[job['engine']] if row['input_id'] == job['input_id'] and row['workflow'] == job['workflow']]
        digest = cubic[0]['baseline_values'] if job['arm'] == 'A' else cubic[0]['observed_values']
        agree &= len(cubic) == 2 and job['output_digest'] == digest
        if job['arm'] == 'B':
            report = cubic[0]['report']
            job_grid = sum(math.prod(item['candidate_shape']) for item in job['report']['checkpoints'] if item['candidate_shape'])
            agree &= job['report']['status'] == report['status'] and job_grid == tm.grid_voxels(report)['n_g']
    check(agree, 'E4c: every job digest equals the timing ledger digest of the same source, engine and arm; '
                 'audited reports agree in state and N_g')
    monitor = lines(copy/'host_monitor.jsonl')
    states = [row for row in monitor if not row.get('final')]
    final = [row for row in monitor if row.get('final')]
    check(len(states) == 3 and states[0]['outside_python_processes'] == [] and states[0]['snapshot'] == 1
          and states[1]['outside_python_processes'] == [{'pid': 4242, 'image': 'python.exe'}]
          and states[2]['outside_python_processes'] == [] and len(final) == 1 and final[0]['snapshots'] > 150
          and final[0]['snapshots_with_outside_python_processes'] == 150 and final[0]['failed_snapshots'] == 0
          and all(row['label'] == LABEL and row['attempt'] == 'first attempt' for row in monitor)
          and record['exclusive_host']['monitor']['sha256'] == sha(copy/'host_monitor.jsonl'),
          'host monitor: the scripted outside Python process is recorded where it appears and where it ends; the final '
          'line counts the snapshots; the run record binds the file')
    check(no_paths(copy), 'mini E4: public outputs contain no absolute path')
    state['mini_run'] = copy


class TrackingWatchdog:
    """Wraps the harness watchdog used for process-tree functions and records the terminated trees."""
    terminated, original = [], None

    def __init__(self, cap):
        self.inner = TrackingWatchdog.original(cap)

    def tree(self, root):
        return self.inner.tree(root)

    def terminate(self, process):
        TrackingWatchdog.terminated.append(self.inner.tree(process.pid))
        self.inner.terminate(process)


def alive(pid):
    import ctypes
    kernel = ctypes.WinDLL('kernel32', use_last_error=True)
    handle = kernel.OpenProcess(0x1000, False, pid)
    if not handle:
        return False
    try:
        code = ctypes.c_ulong()
        kernel.GetExitCodeProcess(handle, ctypes.byref(code))
        return code.value == 259
    finally:
        kernel.CloseHandle(handle)


def failure_stage(state, work, name, plan_path, freeze_path, throughput, manifest, interpreter_map=None):
    path = work/f'{name}_throughput_plan.json'
    path.write_text(json.dumps(throughput, indent=2)+'\n', encoding='utf-8')
    stage = e4_throughput.ThroughputStage(plan_path=plan_path, freeze_path=freeze_path, throughput_plan_path=path,
                                          manifest=manifest, interpreters=interpreter_map or interpreters(state['roots']),
                                          public_dir=work/f'{name}_public', private_dir=work/f'{name}_private',
                                          cwd=work/'cwd', notify=lambda record: None, load_times=ScriptedTimes())
    with fake_host(FakeHost()):
        summary = stage.run()
    jobs = lines(work/f'{name}_public'/'jobs.jsonl') if (work/f'{name}_public'/'jobs.jsonl').is_file() else []
    return summary, jobs


def throughput_failures_group(state):
    work = Path(tempfile.mkdtemp(prefix='e4_failures_', dir=state['scratch']))
    (work/'cwd').mkdir()
    specs = [('synthetic_good', 'Synthetic_Heart', 'mr', 987654), ('synthetic_bad', 'Synthetic_Heart', 'mr', 24680),
             ('synthetic_onevoxel', 'Synthetic_Heart', 'mr', 13579, 'one_voxel')]
    entries, manifest = write_sources(work/'inputs', specs)
    source = json.loads(source_plan(entries, manifest, work).read_text(encoding='utf-8'))
    plan = run_e4.build_timing_plan(source, sha(work/'synthetic_source_plan.json'), 'synthetic', {'Synthetic_Heart': 3})
    plan_path, freeze_path = work/'timing_plan.json', work/'timing_freeze.json'
    plan_path.write_bytes(run_e4.plan_bytes(plan))
    harness.create_freeze(plan_path, run_e4.environment_specs(real_preflight(state)[2]['inventories']), freeze_path,
                          private_inputs=manifest, extra_files=run_e4.FREEZE_EXTRA_FILES)
    base = e4_throughput.build_throughput_plan(plan, sha(plan_path), pools=(2,))
    bad_image = Path(json.loads(manifest.read_text(encoding='utf-8'))['synthetic_bad']['image'])
    bad_image.write_bytes(bad_image.read_bytes()+b'\0')
    throughput = {**base, 'jobs': [job for job in base['jobs'] if job['engine'] == 'pyradiomics'],
                  'runs': [run for run in base['runs'] if run['batch'] == 'audited_only'][:1]}
    summary, jobs = failure_stage(state, work, 'hash', plan_path, freeze_path, throughput, manifest)
    states = {job['input_id']: (job['final_state'], job.get('reason_code')) for job in jobs}
    single = next((job for job in jobs if job['input_id'] == 'synthetic_onevoxel'), {})
    check(summary['status'] == 'completed' and states == {'synthetic_good': ('completed', None),
                                                          'synthetic_bad': ('failed', 'input_load_failed'),
                                                          'synthetic_onevoxel': ('failed', 'native_arm_failed')}
          and single.get('exception_type') == 'ValueError' and single.get('exit_code') == 0
          and single.get('peak_memory_bytes', 0) > 0
          and next(job for job in jobs if job['input_id'] == 'synthetic_bad').get('peak_memory_bytes') is None
          and summary['job_executions'] == {'completed': 1, 'failed': 2, 'timeout': 0, 'unstarted': 0}
          and all(job['label'] == LABEL and job['attempt'] == 'first attempt' for job in jobs),
          'E4c: an input failing its frozen hash (input_load_failed) and a native arm that raises (native_arm_failed, '
          'its peak kept) are failed jobs that keep their records; the other job completes')
    tampered = work/'manifest_tampered.json'
    tampered.write_bytes(manifest.read_bytes()+b' ')
    throughput = {**base, 'jobs': base['jobs'][:1], 'runs': base['runs'][:1]}
    summary, jobs = failure_stage(state, work, 'manifest', plan_path, freeze_path, throughput, tampered)
    check(len(jobs) == 1 and jobs[0]['final_state'] == 'failed' and jobs[0]['reason_code'] == 'job_preflight_failed'
          and jobs[0]['exit_code'] == 2, 'E4c: a private manifest that differs from the freeze stops the job at its preflight')
    throughput = {**base, 'jobs': [job for job in base['jobs'] if job['input_id'] == 'synthetic_good'],
                  'runs': base['runs'][:1], 'timeout_seconds_per_job': 0.2}
    saved, TrackingWatchdog.terminated = harness.MemoryWatchdog, []
    TrackingWatchdog.original = saved
    harness.MemoryWatchdog = TrackingWatchdog
    try:
        summary, jobs = failure_stage(state, work, 'timeout', plan_path, freeze_path, throughput, manifest)
    finally:
        harness.MemoryWatchdog = saved
    trees = TrackingWatchdog.terminated
    check(len(jobs) == 2 and all(job['final_state'] == 'timeout' and job['reason_code'] == 'job_timeout' for job in jobs)
          and len(trees) == 2 and not any(alive(pid) for tree in trees for pid in tree),
          f'E4c: jobs over the timeout are terminated with their process trees ({sum(len(tree) for tree in trees)} '
          f'processes) and recorded as timeout')
    peaks = [job.get('peak_memory_bytes_observed_by_controller') for job in jobs]
    check(all(isinstance(value, int) and value > 0 for value in peaks),
          f'E4c: the process-tree peak of a timed-out job is read before termination ({", ".join(str(value//2**20) for value in peaks)} MiB)')
    wrong = {'pyradiomics': interpreters(state['roots'])['mirp'], 'mirp': interpreters(state['roots'])['mirp']}
    summary, jobs = failure_stage(state, work, 'gate', plan_path, freeze_path, {**base, 'runs': base['runs'][:1]}, manifest,
                                  interpreter_map=wrong)
    check(summary['status'] == 'not_started_stage_gate_failed' and not jobs and summary['unstarted_runs'] == [0]
          and not summary['stage_gates']['environments']['pyradiomics']['equal_to_freeze'],
          'E4c: a stage whose environment inventory differs from the freeze starts no job; its runs stay unstarted')
    check(not any((work/'cwd').iterdir()), 'E4c: no stray file in the jobs\' working directory')


def stage_failures_group(state):
    """A mini E4 whose MIRP interpreter cannot be started, then a technical retry with identical plans."""
    work = Path(tempfile.mkdtemp(prefix='e4_stage_failures_', dir=state['scratch']))
    entries, manifest = write_sources(work/'inputs', [('synthetic_heart_01', 'Synthetic_Heart', 'mr', 987654)])
    source = source_plan(entries, manifest, work)
    controller = scripted_controller(work, {'pyradiomics': {'power': {}, 'idle': []}, 'mirp': {'power': {}, 'idle': []}})
    stub = passing_preflight(state)
    expected = {'Synthetic_Heart': 1}
    with public_folder('stage_failures') as public:
        setup = synthetic_setup(state, work, public, source, manifest, expected, controller=controller)
        setup.interpreters = {**setup.interpreters, 'mirp': work/'missing'/'python.exe'}
        with fake_host(FakeHost()):
            record = run_e4.launch(setup, preflight_function=stub)
        copy = work/'public_copy'
        shutil.copytree(setup.public_base, copy)
        before = (tree_hashes(setup.public_base), tree_hashes(setup.private_base))
        refused, last = refused_launch(synthetic_setup(state, work, public, source, manifest, expected, controller=controller,
                                                       attempt=1), preflight_function=stub)
        check(refused and last['reason'] == 'technical_retry_reason_missing_or_not_plain_text'
              and not (setup.public_base/'technical_retry_1').exists(), 'technical retry refused without a reason')
        refused, last = refused_launch(synthetic_setup(state, work, public, source, manifest, expected, controller=controller,
                                                       attempt=2, reason=RETRY_REASON), preflight_function=stub)
        check(refused and last['reason'] == 'technical_retry_earlier_retry_missing' and last['missing_retry'] == 1,
              'technical retry 2 refused before retry 1 exists')
        retry = synthetic_setup(state, work, public, source, manifest, expected, controller=controller, attempt=1,
                                reason=RETRY_REASON)
        started = time.perf_counter()
        with fake_host(FakeHost()):
            retry_record = run_e4.launch(retry, preflight_function=stub)
        seconds = time.perf_counter()-started
        after = (tree_hashes(setup.public_base), tree_hashes(setup.private_base))
        retry_copy = work/'retry_public_copy'
        shutil.copytree(retry.public_base, retry_copy)
        refused, last = refused_launch(synthetic_setup(state, work, public, source, manifest, expected, controller=controller,
                                                       attempt=2, reason=RETRY_REASON), preflight_function=stub)
        check(refused and last['reason'] == 'technical_retry_previous_attempt_completed'
              and last['previous_attempt'] == 'technical retry 1',
              'technical retry 2 refused: technical retry 1 completed')
    check(not public.exists(), 'the public self-test folder was removed from results/revision_2026_12/')
    timing = record['timing']
    check(record['status'] == 'completed_with_stage_failures' and timing['pyradiomics']['exit_code'] == 0
          and timing['pyradiomics']['launch_error'] is None and timing['mirp']['exit_code'] is None
          and timing['mirp']['launch_error'] == 'FileNotFoundError'
          and record['throughput']['status'] == 'not_started_stage_gate_failed'
          and record['throughput']['stage_gates'] == {'passed': False, 'exception_type': 'FileNotFoundError'},
          'a timing controller that cannot be started is recorded and the remaining stages still run; the E4c stage '
          'gate exception is recorded; run status completed_with_stage_failures')
    summary = json.loads((copy/'throughput'/'summary.json').read_text(encoding='utf-8'))
    check(summary['status'] == 'not_started_stage_gate_failed' and summary['unstarted_runs'] == list(range(8))
          and not (copy/'timing'/'mirp').exists() and len(lines(copy/'timing'/'pyradiomics'/'cases.jsonl')) == 6
          and json.loads((copy/'run_record.json').read_text(encoding='utf-8'))['status'] == 'completed_with_stage_failures',
          'partial run: E4c summary written with its 8 runs unstarted; no MIRP timing output; PyRadiomics timing has 6 pairs')
    check(no_paths(copy), 'partial run: public outputs contain no absolute path')
    state['partial_run'] = copy
    check(before == after, 'technical retry: every file of the first attempt (public and private) is unchanged')
    check(retry_record['status'] == 'completed' and retry_record['attempt'] == 'technical retry 1'
          and retry_record['technical_retry']['number'] == 1 and retry_record['technical_retry']['reason'] == RETRY_REASON
          and retry_record['technical_retry']['previous_attempt'] == 'first attempt'
          and retry_record['technical_retry']['previous_attempt_status'] == 'completed_with_stage_failures'
          and retry_record['technical_retry']['first_attempt']['timing_plan_sha256'] == sha(copy/'plan'/'timing_plan.json'),
          f'technical retry 1 completed in {seconds:.0f} s and records its reason and the first attempt it repeats')
    check(all((retry_copy/'plan'/name).read_bytes() == (copy/'plan'/name).read_bytes()
              for name in ('timing_plan.json', 'timing_freeze.json', 'throughput_plan.json')),
          'technical retry: the plans and the freeze are byte-identical to the first attempt\'s')
    retry_lines = lines(retry_copy/'throughput'/'jobs.jsonl')+lines(retry_copy/'throughput'/'runs.jsonl') + \
        lines(retry_copy/'throughput'/'job_starts.jsonl')+lines(retry_copy/'host_monitor.jsonl')
    retry_records = [json.loads((retry_copy/name).read_text(encoding='utf-8'))
                     for name in ('run_record_start.json', 'run_record.json', 'plan/plan_record.json', 'throughput/summary.json')]
    check(all(item['attempt'] == 'technical retry 1' and item['label'] == LABEL for item in retry_lines+retry_records)
          and len(lines(retry_copy/'timing'/'mirp'/'cases.jsonl')) == 6
          and len(lines(retry_copy/'throughput'/'jobs.jsonl')) == 16,
          'technical retry: every record it writes carries the label and \'technical retry 1\'; MIRP timing and E4c ran')
    check(no_paths(retry_copy), 'technical retry: public outputs contain no absolute path')
    state['retry_run'] = retry_copy


CHILD = '''import json, os, subprocess, sys, time
out = sys.argv[1]
if sys.argv[2] == 'child':
    grand = subprocess.Popen([sys.executable, '-I', '-B', __file__, out+'.grand', 'grand'])
    open(out, 'w').write(json.dumps({'base': os.getpid(), 'grand_redirector': grand.pid}))
else:
    open(out, 'w').write(json.dumps({'base': os.getpid()}))
time.sleep(60)
'''


def containment_group(state):
    """The job object ends a venv child's whole process tree when its handle closes; the real load sampler works."""
    work = Path(tempfile.mkdtemp(prefix='e4_containment_', dir=state['scratch']))
    script = work/'child.py'
    script.write_text(CHILD, encoding='utf-8')
    python = str(interpreters(state['roots'])['mirp'])
    results = {}
    for use_job in (True, False):
        out = work/f'pids_{use_job}.json'
        job = e4_throughput.KillOnCloseJob() if use_job else None
        process = subprocess.Popen([python, '-I', '-B', str(script), str(out), 'child'], cwd=work,
                                   env=e4_throughput.child_environment())
        assigned = job.assign(process) if job else None
        for _ in range(200):
            if out.is_file() and Path(str(out)+'.grand').is_file():
                break
            time.sleep(0.1)
        time.sleep(0.5)
        pids = json.loads(out.read_text(encoding='utf-8'))
        tree = {'redirector': process.pid, 'base': pids['base'], 'grand_redirector': pids['grand_redirector'],
                'grand_base': json.loads(Path(str(out)+'.grand').read_text(encoding='utf-8'))['base']}
        if job:
            job.close()
        else:
            process.kill()
        time.sleep(1.5)
        results[use_job] = ({name: alive(pid) for name, pid in tree.items()}, assigned, job.record() if job else None)
        for pid in tree.values():
            if alive(pid):
                import ctypes
                kernel = ctypes.WinDLL('kernel32', use_last_error=True)
                handle = kernel.OpenProcess(0x0001, False, pid)
                kernel.TerminateProcess(handle, 1)
                kernel.CloseHandle(handle)
        process.wait()
    with_job, without = results[True], results[False]
    check(with_job[1] is True and not any(with_job[0].values()) and with_job[2]['processes_assigned'] == 1,
          'job object: closing the handle ends the venv child, its base interpreter and the processes it started')
    check(without[0]['grand_redirector'] and without[0]['grand_base'] and not without[0]['redirector'],
          'without the job object, ending the venv child leaves the processes its base interpreter started running '
          '(why every child is assigned)')
    sampler = e4_throughput.LoadSampler().start()
    time.sleep(1.2)
    load = sampler.before_launch()
    sampler.stop()
    check(load['idle_fraction'] is not None and 0. <= load['idle_fraction'] <= 1. and 1.0 <= load['window_seconds'] <= 2.5
          and sampler.record()['failed_samples'] == 0,
          f"load sampler on the real GetSystemTimes: idle fraction {load['idle_fraction']:.3f} over "
          f"{load['window_seconds']:.2f} s (the window is shorter than 5 s while the history is short)")


def run_tools_part(state):
    tools = state['roots']['environments']['ENV_TOOLS']
    environment = {key: value for key, value in os.environ.items() if not key.upper().startswith('PYTHON')}
    environment['PYTHONDONTWRITEBYTECODE'] = '1'
    command = [tools, '-I', '-B', '-X', 'utf8', str(Path(__file__).resolve()), '--tools', '--scratch', str(state['scratch']),
               '--roots', str(state['roots_path'])]
    for key, option in (('mini_run', '--mini-run'), ('partial_run', '--partial-run'), ('retry_run', '--retry-run')):
        if state.get(key):
            command += [option, str(state[key])]
    if state.get('only_tools'):
        command += ['--only', ','.join(state['only_tools'])]
    process = subprocess.run(command, env=environment, cwd=state['scratch'])
    check(process.returncode == 0, 'ENV_TOOLS part (models and analysis) passed')


def cleanup_checks():
    caches = [path for path in ROOT.rglob('__pycache__') if '.git' not in path.parts]
    check(not caches, 'no __pycache__ anywhere in the repository')
    leftovers = list(RESULTS.glob('_selftest_e4_*')) if RESULTS.exists() else []
    check(not leftovers, 'no self-test folder left under results/revision_2026_12/')


# ================================================================ ENV_TOOLS groups

def tools_imports():
    global tm, ea, np, run_e4, e4_throughput
    import numpy as np
    import timing_model as tm
    import e4_analysis as ea
    import run_e4
    import e4_throughput


def simulate(sources, beta=None, sigma=(0.1, 0.4, 0.05), seed=1):
    """Pair rows with known group effects and variance components (source, source x cell, repeat)."""
    rng = np.random.default_rng(seed)
    cells = [(engine, kind) for engine in ('pyradiomics', 'mirp') for kind in ('identity', 'linear_1p5', 'cubic_2')]
    collections = (('Task02_Heart', 'mr'), ('Task06_Lung', 'ct'))
    beta = beta or {(collection, engine, kind): float(rng.normal(1, 1)) for collection, _ in collections
                    for engine, kind in cells}
    records = []
    for collection, modality in collections:
        for index in range(sources):
            source = f'{collection}_{index:03d}'
            u = rng.normal(0, sigma[0])
            for engine, kind in cells:
                v = rng.normal(0, sigma[1])
                for repeat in range(2):
                    native = float(rng.uniform(0.2, 4.))
                    ratio = math.exp(beta[(collection, engine, kind)]+u+v+rng.normal(0, sigma[2]))
                    audited = native*ratio
                    records.append(record(source, collection, engine, f'{kind}_{modality}', repeat, native, audited))
    return tm.pair_rows(records), beta


def record(source, collection, engine, workflow, repeat, native, audited, state='satisfied', n_g=1000, n_r=100,
           compromised=False):
    return {'slot': 0, 'input_id': source, 'collection': collection, 'engine': engine, 'workflow': workflow,
            'repeat': repeat, 'order': 'AB' if repeat == 0 else 'BA', 'completed': True,
            'baseline_seconds': native, 'audited_seconds': audited, 'absolute_overhead_seconds': audited-native,
            'paired_log_ratio': math.log(audited/native), 'native_values_unchanged': True,
            'warmup_comparison': {'completed': True, 'native_values_unchanged': True},
            'report': {'status': state, 'source': {'selected_voxels': n_r},
                       'checkpoints': [{'checkpoint': 'a', 'status': state, 'contract': {'candidate_shape': [n_g, 1, 1]}}]},
            'pair_peak_memory_after': {'bytes': 200*2**20},
            'revision_e4_session': {'power_compromised': compromised, 'background_load_flagged': False}}


def models_group(state):
    import statsmodels.api as sm
    from types import SimpleNamespace
    rng = np.random.default_rng(11)
    values = [float(value) for value in rng.normal(size=17)]
    result = tm.summary(values+[None, float('nan')])
    check(result['n'] == 17 and result['n_missing_or_nonfinite'] == 2
          and all(abs(result[key]-type7(values, p)) < 1e-14 for key, p in (('q1', .25), ('median', .5), ('q3', .75)))
          and result['minimum'] == min(values) and result['maximum'] == max(values),
          'summary: type-7 quartiles and median, range, missing and nonfinite values counted')
    check((tm.workflow_kind('identity_mr'), tm.workflow_kind('linear_1p5_ct'), tm.workflow_kind('cubic_2_mr'))
          == ('identity', 'linear_1p5', 'cubic_2'), 'workflow kinds without the modality suffix')
    report = {'checkpoints': [{'contract': {'candidate_shape': [2, 3, 4]}}, {'contract': {'candidate_shape': [2, 3, 4]}},
                              {'checkpoint': 'feature_input:original', 'status': 'unavailable', 'reason_code': 'x'},
                              {'contract': {'candidate_shape': [1, 1, 5]}}]}
    check(tm.grid_voxels(report) == {'n_g': 53, 'verified_checkpoints': 3, 'checkpoints_without_contract': 1},
          'N_g sums the declared candidate grids of the verified checkpoints only')
    rows, beta = simulate(12, seed=3)
    frame = tm.mixed_frame(rows)
    fitted, attempts = tm.fit_mixed(frame)
    model = fitted.model
    check(fitted is not None and attempts[0]['method'] == 'lbfgs' and attempts[0]['converged']
          and model.exog_names == [f'C(group)[{group}]' for group in sorted(frame['group'].unique())]
          and model.k_re == 1 and model.exog_vc.names == ['cell'] and fitted.method == 'REML',
          'mixed model: 12 group effects without intercept, a source intercept, the source x cell component, REML, lbfgs first')
    estimates = tm.mixed_estimates(fitted)
    means = frame.groupby('group')['log_ratio'].mean()
    check(max(abs(estimates['estimates'][group]['beta']-means[group]) for group in means.index) < 1e-8,
          'mixed model: in the balanced design the fixed effects equal the group means exactly (GLS = OLS)')
    conf = np.exp(fitted.conf_int(alpha=0.05).loc[model.exog_names].to_numpy())
    check(np.allclose([estimates['estimates'][name[9:-1]]['wald_ci'] for name in model.exog_names], conf, rtol=1e-10, atol=0),
          'mixed model: Wald CIs equal exp of statsmodels conf_int')
    errors = [abs(estimates['estimates'][f"{collection}|{engine}|{kind}_{'mr' if collection == 'Task02_Heart' else 'ct'}"]['beta']
                  -value)/estimates['estimates'][f"{collection}|{engine}|{kind}_{'mr' if collection == 'Task02_Heart' else 'ct'}"]['se']
              for (collection, engine, kind), value in beta.items()]
    check(max(errors) < 4, f'mixed model, 12 sources per collection: every group effect within 4 SE of the truth '
                           f'(largest {max(errors):.2f} SE)')
    rows_large, beta_large = simulate(150, sigma=(0.2, 0.4, 0.05), seed=4)
    large = tm.mixed_estimates(tm.fit_mixed(tm.mixed_frame(rows_large))[0])
    worst = max(abs(large['estimates'][f"{c}|{e}|{k}_{'mr' if c == 'Task02_Heart' else 'ct'}"]['beta']-value)
                for (c, e, k), value in beta_large.items())
    components = large['variance_components']
    check(worst < 0.15 and abs(components['source_intercept']/0.04-1) < 0.4
          and abs(components['source_engine_workflow']/0.16-1) < 0.2 and abs(components['residual_repeat']/0.0025-1) < 0.2,
          f'mixed model, 150 sources per collection: effects within 0.15 of the truth (largest {worst:.3f}); variance '
          f"components {components['source_intercept']:.4f}/{components['source_engine_workflow']:.3f}/"
          f"{components['residual_repeat']:.5f} recover 0.04/0.16/0.0025")
    def failing(methods):
        def fit(model, method):
            if method in methods:
                raise np.linalg.LinAlgError('synthetic')
            return tm.default_fit(model, method)
        return fit
    _, attempts = tm.fit_mixed(frame, fit=failing({'lbfgs'}))
    check([(item['method'], item['converged'], item['exception_type']) for item in attempts]
          == [('lbfgs', False, 'LinAlgError'), ('powell', True, None)], 'fallback: lbfgs fails, powell is used; both recorded')
    _, attempts = tm.fit_mixed(frame, fit=failing({'lbfgs', 'powell'}))
    check([item['method'] for item in attempts] == ['lbfgs', 'powell', 'nm'] and attempts[-1]['converged'],
          'fallback: lbfgs and powell fail, nm is used')
    result, attempts = tm.fit_mixed(frame, fit=failing({'lbfgs', 'powell', 'nm'}))
    check(result is None and len(attempts) == 3, 'fallback: all three fail; no estimate and three recorded attempts')
    def unconverged(model, method):
        fitted = tm.default_fit(model, method)
        return SimpleNamespace(converged=False, fe_params=fitted.fe_params) if method == 'lbfgs' else fitted
    _, attempts = tm.fit_mixed(frame, fit=unconverged)
    check([item['method'] for item in attempts] == ['lbfgs', 'powell'] and not attempts[0]['converged'],
          'fallback: a fit reporting converged = False switches to the next optimiser')
    small_rows, _ = simulate(5, seed=8)
    small = tm.mixed_frame(small_rows)
    groups = sorted(small['group'].unique())
    first, record_first = tm.bootstrap_mixed(small, groups, replicates=12, seed=tm.MIXED_BOOTSTRAP_SEED)
    second, _ = tm.bootstrap_mixed(small, groups, replicates=12, seed=tm.MIXED_BOOTSTRAP_SEED)
    other, _ = tm.bootstrap_mixed(small, groups, replicates=12, seed=7)
    check(np.array_equal(first, second, equal_nan=True) and not np.array_equal(first, other, equal_nan=True)
          and record_first['seed'] == 20261201 and record_first['converged_replicates'] == 12,
          'cluster bootstrap: identical replicates with the same seed, different with another seed')
    strata, parts = tm.bootstrap_strata(small)
    sample = tm.resample_sources(small, np.random.default_rng(1), strata, parts)
    per = sample.groupby('collection')['source'].nunique().to_dict()
    check(per == {collection: len(sources) for collection, sources in strata.items()}
          and len(sample) == sum(len(parts[label.split('|')[2]]) for label in sample['source'].unique()),
          'cluster bootstrap (mixed model): sources drawn within collection, each draw a new cluster with all its pairs')
    def flaky(every):
        counter = {'replicate': 0}
        def fit(model, method):
            replicate = '|' in str(model.group_labels[0])
            if replicate and method == 'lbfgs':
                counter['replicate'] += 1
            if replicate and counter['replicate'] % every == 0:
                raise np.linalg.LinAlgError('synthetic')
            return tm.default_fit(model, method)
        return fit
    result = tm.mixed_model(small_rows, replicates=30, fit=flaky(2))
    check(result['bootstrap']['failed_replicates'] == 15 and result['primary_ci'] == 'wald'
          and 'Wald CI is primary' in result['primary_ci_statement'],
          'cluster bootstrap: 15 of 30 failed refits are excluded and counted; above 10 % the Wald CI is primary')
    result = tm.mixed_model(small_rows, replicates=30, fit=flaky(15))
    check(result['bootstrap']['failed_replicates'] == 2 and result['primary_ci'] == 'bootstrap'
          and all(value['bootstrap_estimates'] == 28 for value in result['estimates'].values()),
          'cluster bootstrap: 2 of 30 failed (6.7 %): the bootstrap CI stays primary, from the 28 converged refits')
    def units(slope, noise=0., seed=2, sources=12):
        generator = np.random.default_rng(seed)
        out = []
        for collection, effect in (('Task02_Heart', 0.), ('Task06_Lung', 0.4)):
            for index in range(sources):
                n_g = float(generator.uniform(1e4, 1e6))
                n_r = n_g/float(generator.uniform(3., 9.))
                added = math.exp(-12.+slope*math.log(n_g)+effect+noise*generator.normal())
                out.append({'source': f'{collection}_{index}', 'collection': collection, 'added_median': added,
                            'n_g': n_g, 'n_r': n_r, 'n_g_values': 1, 'n_r_values': 1, 'pairs': 2})
        return out
    for slope, expected in ((1.0, 'consistent_with_linear_cost'), (1.5, 'departure_above_linear'),
                            (0.6, 'departure_below_linear')):
        fit = tm.scaling_fit(units(slope, noise=0.05), ('n_g',), replicates=300)
        check(fit['slopes']['n_g']['classification'] == expected and abs(fit['slopes']['n_g']['slope']-slope) < 0.05,
              f"scaling: slope {fit['slopes']['n_g']['slope']:.3f} for a true {slope}: {expected}")
    exact = tm.scaling_fit(units(1.3), ('n_g',), replicates=50)
    joint = tm.scaling_fit(units(1.3), ('n_g', 'n_r'), replicates=50)
    check(abs(exact['slopes']['n_g']['slope']-1.3) < 1e-9 and abs(exact['collection_effects']['collection[Task06_Lung]']-0.4) < 1e-9
          and abs(joint['slopes']['n_g']['slope']-1.3) < 1e-8 and abs(joint['slopes']['n_r']['slope']) < 1e-8,
          'scaling: an exact power law with a collection effect is recovered exactly (alone and jointly)')
    noisy = units(1.1, noise=0.3, seed=5)
    fit = tm.scaling_fit(noisy, ('n_g', 'n_r'), replicates=100)
    X, y = tm.design(noisy, ('n_g', 'n_r'), sorted({unit['collection'] for unit in noisy}))
    reference = sm.OLS(y, X).fit()
    check(np.allclose([fit['slopes']['n_g']['t_ci'], fit['slopes']['n_r']['t_ci']], reference.conf_int(0.05)[1:3],
                      rtol=1e-10, atol=1e-12) and np.allclose([fit['slopes']['n_g']['se'], fit['slopes']['n_r']['se']],
                                                               reference.bse[1:3], rtol=1e-10),
          'scaling: slopes, standard errors and t-based CIs equal statsmodels OLS')
    again = tm.scaling_fit(noisy, ('n_g', 'n_r'), replicates=100)
    other = tm.scaling_fit(noisy, ('n_g', 'n_r'), replicates=100, seed=99)
    check(again['slopes'] == fit['slopes'] and other['slopes']['n_g']['bootstrap_ci'] != fit['slopes']['n_g']['bootstrap_ci']
          and fit['bootstrap']['seed'] == 20261202, 'scaling bootstrap: deterministic with seed 20261202')
    generator = np.random.default_rng(1)
    heart = [sum(noisy[index]['collection'] == 'Task02_Heart' for index in tm.bootstrap_indices(noisy, generator))
             for _ in range(50)]
    generator = np.random.default_rng(1)
    within = [sum(noisy[index]['collection'] == 'Task02_Heart'
                  for index in tm.bootstrap_indices(noisy, generator, within_collection=True)) for _ in range(50)]
    check(len(set(heart)) > 3 and set(within) == {12},
          'scaling bootstrap: the primary replicate draws 24 of all 24 sources (the collection counts vary); the '
          'secondary keeps 12 per collection')
    rng = np.random.default_rng(tm.SCALING_BOOTSTRAP_SEED)
    reference_draws = []
    for _ in range(100):
        picked = [int(index) for index in rng.integers(0, len(noisy), size=len(noisy))]
        refit = tm.ols(y[picked], X[picked])
        if refit is not None:
            reference_draws.append(float(refit['beta'][1]))
    check(fit['slopes']['n_g']['bootstrap_ci'] == [float(value) for value in tm.percentile(reference_draws, (2.5, 97.5))]
          and fit['slopes']['n_g']['bootstrap_ci'] != fit['slopes']['n_g']['bootstrap_ci_within_collection']
          and fit['bootstrap']['secondary_within_collection']['used_replicates'] == 100
          and fit['slopes']['n_g']['classification'] == tm.classify_both(fit['slopes']['n_g']['bootstrap_ci'],
                                                                         fit['slopes']['n_g']['t_ci']),
          'scaling bootstrap: the CI equals an independent unstratified source bootstrap with the same seed; the '
          'within-collection CI is reported apart and does not enter the classification')
    tiny = units(1.0, noise=0.1, seed=3, sources=2)
    fit_tiny = tm.scaling_fit(tiny, ('n_g',), replicates=400)
    boot = fit_tiny['bootstrap']
    check(boot['degenerate_replicates'] > 0 and boot['degenerate_replicates']+boot['used_replicates'] == 400
          and boot['secondary_within_collection']['used_replicates'] < 400,
          f"scaling bootstrap: rank-deficient replicates (for example one collection only) are counted as degenerate "
          f"({boot['degenerate_replicates']} of 400 with 2 + 2 sources)")
    correlation = tm.correlation(noisy)
    check(abs(correlation['pearson']-np.corrcoef(np.log([u['n_g'] for u in noisy]), np.log([u['n_r'] for u in noisy]))[0, 1]) < 1e-12,
          'scaling: the log N_g / log N_r correlation equals numpy corrcoef')
    rows_scaling = []
    for index in range(6):
        for repeat in range(2):
            native = 1.0
            audited = native-0.2 if index == 0 else native+0.1*(index+1)*(1.1 if repeat else 0.9)
            rows_scaling.append(record(f'Task02_Heart_{index}', 'Task02_Heart', 'mirp', 'identity_mr', repeat, native, audited,
                                       n_g=1000*(index+1), n_r=100*(index+2)))
    cells = tm.scaling(tm.pair_rows(rows_scaling), replicates=20)
    cell = next(item for item in cells if (item['engine'], item['workflow_kind']) == ('mirp', 'identity'))
    check(cell['excluded']['non_positive_median_added_time'] == 1 and cell['sources_fitted'] == 5
          and cell['excluded_sources'] == ['Task02_Heart_0'], 'scaling: a source with a non-positive median added time is '
                                                               'excluded from the log fits and counted')
    check([(item['engine'], item['workflow_kind']) for item in cells]
          == [(engine, kind) for engine in tm.ENGINE_ORDER for kind in tm.WORKFLOW_ORDER]
          and all(not model['estimable'] for item in cells if item['sources_with_pairs'] == 0
                  for model in item['models'].values()),
          'scaling: all six design cells are listed; a cell without sources is not estimable')
    groups = tm.group_summaries(tm.pair_rows(rows_scaling),
                                [{'group': f'Task02_Heart|{engine}|identity_mr', 'final_state': 'unstarted'}
                                 for engine in ('pyradiomics',) for _ in range(2)]
                                + [{'group': 'Task02_Heart|mirp|identity_mr', 'final_state': 'completed'}]*12)
    empty = next(item for item in groups if item['engine'] == 'pyradiomics')
    check([item['engine'] for item in groups] == ['pyradiomics', 'mirp'] and empty['recorded_pairs'] == 0
          and empty['planned_pairs'] == 2 and empty['final_states']['unstarted'] == 2
          and empty['source_medians']['added']['n'] == 0 and empty['source_medians']['added']['median'] is None,
          'Table 4 summaries: a planned group without any record is listed with its final states and no values')
    check(tm.classify([0.9, 1.1]) == 'consistent_with_linear_cost' and tm.classify([1.01, 1.2]) == 'departure_above_linear'
          and tm.classify([0.5, 0.99]) == 'departure_below_linear' and tm.classify(None) == 'not_estimable'
          and tm.classify([1.0, 1.5]) == 'consistent_with_linear_cost', 'interpretation rule: a CI including 1 is consistent '
                                                                        'with linear cost; otherwise a departure')
    check(tm.classify_both([0.9, 1.1], [0.95, 1.05]) == 'consistent_with_linear_cost'
          and tm.classify_both([0.9, 1.1], [1.01, 1.2]) == 'departure_above_linear'
          and tm.classify_both([0.5, 0.99], [0.8, 1.2]) == 'departure_below_linear'
          and tm.classify_both(None, [0.9, 1.1]) == 'not_estimable'
          and tm.classify_both(None, [1.1, 1.3]) == 'departure_above_linear'
          and tm.classify_both([1.1, 1.2], [0.5, 0.9]) == 'departure_conflicting',
          'stricter rule over both CIs: consistent only if both include 1; a departure if either excludes 1')
    disagreeing = units(1.08, noise=0.05, seed=6)
    fit = tm.scaling_fit(disagreeing, ('n_g',), replicates=300)
    slope = fit['slopes']['n_g']
    check(slope['classification'] == tm.classify_both(slope['bootstrap_ci'], slope['t_ci'])
          and slope['classification_bootstrap_ci'] == tm.classify(slope['bootstrap_ci'])
          and slope['classification_t_ci'] == tm.classify(slope['t_ci'])
          and slope['classifications_agree'] == (slope['classification_bootstrap_ci'] == slope['classification_t_ci']),
          f"scaling: the reported classification combines both CIs ({slope['classification']}; bootstrap "
          f"{slope['classification_bootstrap_ci']}, t {slope['classification_t_ci']})")
    check(tm.memory_feasible_workers(2.6*GIB) == 9 and tm.memory_feasible_workers(0.5*GIB) == 12
          and tm.memory_feasible_workers(None) is None and tm.memory_feasible_workers(30*GIB) == 0,
          'W_mem = floor(0.8 x 31.12 GiB / peak), capped at 12 (2.6 GiB: 9; 0.5 GiB: 12; 30 GiB: 0)')
    runs = [{'run': i, 'batch': 'audited_only', 'workers': w, 'pass': p, 'makespan_seconds': 100./w*(1 if p == 1 else 1.1),
             'planned_jobs': 48, 'completed_jobs': 48} for i, (w, p) in enumerate((w, p) for p in (1, 2) for w in (1, 2, 4))]
    speed = tm.speedups(runs, (1, 2, 4), batches=('audited_only',))['audited_only']
    check(abs(speed[2]['T_seconds']-25*1.05) < 1e-12 and abs(speed[2]['S']-4.) < 1e-12 and speed[0]['S'] == 1.
          and abs(speed[1]['jobs_per_hour']-48*3600/(50*1.05)) < 1e-9 and abs(speed[2]['S_by_pass']['pass_2']-4.) < 1e-12,
          'speedup: T(W) = median of the passes, S(W) = T(1)/T(W), throughput in jobs per hour')
    invalid = [dict(run) for run in runs]
    invalid[4].update(makespan_seconds=999., makespan_valid_for_T=False)
    speed_invalid = tm.speedups(invalid, (1, 2, 4), batches=('audited_only',))['audited_only']
    check(speed_invalid[1]['T_seconds'] == 50. and speed_invalid[1]['runs_invalid_makespan'] == [4]
          and speed_invalid[1]['passes_invalid_makespan'] == ['pass_2'] and speed_invalid[1]['runs_used'] == 1
          and speed_invalid[1]['makespan_seconds_by_pass_all_recorded']['pass_2'] == 999.
          and abs(speed_invalid[1]['S']-105./50.) < 1e-12,
          'speedup: a makespan holding a mid-batch AC wait is recorded but not used for T(W)')
    check(tm.projection_workers(9, speed) == 4 and tm.projection_workers(1, speed) == 1 and tm.projection_workers(0, speed) is None,
          'projection pool: the largest measured W not above W_mem')
    group = {'group': 'g', 'collection': 'c', 'engine': 'e', 'workflow': 'cubic_2_mr',
             'source_medians': {'added': {'median': 18., 'minimum': 9., 'maximum': 36.},
                                'audited': {'median': 36., 'minimum': 18., 'maximum': 72.}}}
    projection = tm.projections([group], speed, 9)
    row = projection['rows'][0]
    check(abs(row['added']['serial_hours']-5.) < 1e-12 and row['added']['serial_hours_range'] == [2.5, 10.]
          and abs(row['audited']['parallel_hours']-2.5) < 1e-12 and projection['projection_workers'] == 4,
          'projections: 1,000 x the group median, range from the source medians, divided by S(W) at the projection pool')
    jobs = [{'launch_offset_seconds': 0., 'end_offset_seconds': 2., 'peak_memory_bytes': 1},
            {'launch_offset_seconds': 1., 'end_offset_seconds': 3., 'peak_memory_bytes': 2},
            {'launch_offset_seconds': 2., 'end_offset_seconds': 4., 'peak_memory_bytes': 4}]
    check(tm.max_concurrency(jobs) == 2 and tm.concurrent_peak_bound(jobs) == 6,
          'concurrency: overlapping intervals counted, a job ending as another starts does not overlap it')


def cell_digest(input_id, engine, workflow, salt=''):
    return {'count': 107, 'nonfinite_count': 0,
            'sha256': hashlib.sha256(f'{input_id}|{engine}|{workflow}{salt}'.encode()).hexdigest()}


def fabricate_e0b(folder, plan, differing):
    """E0b-like coverage ledgers with the digests of fabricate(), except for the cells in differing."""
    for engine in ('pyradiomics', 'mirp'):
        (folder/engine).mkdir(parents=True)
        rows = []
        for slot in ea.planned_slots({**plan, 'mode': 'coverage', 'repeats': 1}, engine):
            salt = 'differs' if (engine, slot['input_id'], slot['workflow']) in differing else ''
            digest = cell_digest(slot['input_id'], engine, slot['workflow'], salt=salt)
            rows.append({**slot, 'completed': True, 'baseline_values': digest, 'observed_values': digest})
        (folder/engine/'cases.jsonl').write_text(''.join(json.dumps(row, sort_keys=True)+'\n' for row in rows),
                                                 encoding='utf-8')


def rebind_throughput(folder):
    """After a deliberate change of the E4c ledgers, bind them to the summary again (an interrupted stage writes so)."""
    value = json.loads((folder/'summary.json').read_text(encoding='utf-8'))
    value.update({f'{name}_sha256': sha(folder/f'{name}.jsonl') for name in ('jobs', 'runs', 'job_starts')})
    (folder/'summary.json').write_text(json.dumps(value), encoding='utf-8')
    return value


def fabricate(folder, plan, throughput_plan, compromised=(), compromised_runs=(), invalid_runs=(), code_hash_wrong=False):
    """Full-size E4 public records with known answers."""
    plan_dir = folder/'plan'
    plan_dir.mkdir(parents=True)
    (plan_dir/'timing_plan.json').write_bytes(run_e4.plan_bytes(plan))
    plan_sha = sha(plan_dir/'timing_plan.json')
    files = {name: sha(ROOT/name) for name in ea.CODE_FILES}
    if code_hash_wrong:
        files['scripts/revision_2026_12/analysis/e4_analysis.py'] = '0'*64
    (plan_dir/'timing_freeze.json').write_text(json.dumps({'plan_sha256': plan_sha, 'schema_version': 'operational-benchmark-1',
                                                           'files': files}), encoding='utf-8')
    freeze_sha = sha(plan_dir/'timing_freeze.json')
    throughput_plan = {**throughput_plan, 'timing_plan_sha256': plan_sha}
    (plan_dir/'throughput_plan.json').write_bytes(run_e4.plan_bytes(throughput_plan))
    slopes = {('pyradiomics', 'identity'): 1.0, ('pyradiomics', 'linear_1p5'): 1.0, ('pyradiomics', 'cubic_2'): 1.5,
              ('mirp', 'identity'): 0.6, ('mirp', 'linear_1p5'): 1.0, ('mirp', 'cubic_2'): 1.0}
    truth = {'added': {}, 'native': {}, 'slopes': slopes, 'log_ratio_rows': {}}
    inputs = {item['id']: index for index, item in enumerate(plan['inputs'])}
    sizes = {item['id']: (20000+997*index, int((20000+997*index)*(3+(index*7 % 11)/3.)))
             for index, item in enumerate(plan['inputs'])}
    lung_of = {item['id']: item['collection'] == 'Task06_Lung' for item in plan['inputs']}
    order = [item['id'] for item in plan['inputs']]
    X = np.column_stack([np.ones(len(order)), np.log([sizes[name][1] for name in order]),
                         [float(lung_of[name]) for name in order]])
    noise = np.random.default_rng(20)
    noise_by_unit = {}
    for cell in slopes:
        # Noise orthogonal to the design: the OLS slope equals the fabricated slope; residual variance > 0.
        raw = noise.normal(size=len(order))
        residual = raw-X@np.linalg.lstsq(X, raw, rcond=None)[0]
        residual *= 0.02/residual.std()
        for name, value in zip(order, residual):
            noise_by_unit[(name, *cell)] = float(np.exp(value))
    for engine in ('pyradiomics', 'mirp'):
        folder_engine = folder/'timing'/engine
        folder_engine.mkdir(parents=True)
        slots = ea.planned_slots(plan, engine)
        records = []
        for slot in slots:
            index = inputs[slot['input_id']]
            kind = tm.workflow_kind(slot['workflow'])
            lung = slot['collection'] == 'Task06_Lung'
            n_r, n_g = sizes[slot['input_id']]
            key = (slot['input_id'], engine, kind)
            added = 1e-4*n_g**slopes[(engine, kind)]/(1e-4*20000**slopes[(engine, kind)])*(1.3 if lung else 1.)*noise_by_unit[key]
            native = 0.2+0.01*index+(0.5 if kind == 'cubic_2' else 0.)
            factor = (1.1, 0.9)[slot['repeat']]
            native_r, added_r = native*(1.05, 0.95)[slot['repeat']], added*factor
            status = 'unavailable' if engine == 'pyradiomics' and kind != 'identity' and not lung else 'satisfied'
            checkpoints = [{'checkpoint': 'loaded_input', 'status': 'satisfied', 'contract': {'candidate_shape': [n_g-1000, 1, 1]}},
                           {'checkpoint': 'shape_dispatch', 'status': 'satisfied', 'contract': {'candidate_shape': [1000, 1, 1]}},
                           {'checkpoint': 'feature_input:original', 'status': 'unavailable', 'reason_code': 'x'}]
            digest = cell_digest(slot['input_id'], engine, slot['workflow'])
            row = {**slot, 'completed': True, 'baseline_seconds': native_r, 'audited_seconds': native_r+added_r,
                   'absolute_overhead_seconds': (native_r+added_r)-native_r,
                   'paired_log_ratio': math.log((native_r+added_r)/native_r), 'native_values_unchanged': True,
                   'baseline_values': digest, 'observed_values': digest,
                   'warmup_comparison': {'completed': True, 'native_values_unchanged': True, 'baseline_values': digest,
                                         'observed_values': digest},
                   'report': {'status': status, 'source': {'selected_voxels': n_r}, 'checkpoints': checkpoints},
                   'pair_peak_memory_after': {'bytes': (150 if engine == 'pyradiomics' else 500)*2**20},
                   'revision_e4_session': {'power_compromised': (engine, slot['slot']) in compromised,
                                           'background_load_flagged': False},
                   'revision_worker_window': {'power_before': {'ac_line': 'online'}, 'power_after': {'ac_line': 'online'}},
                   'worker_wall_seconds': 2.0}
            records.append(row)
            group = f"{slot['collection']}|{engine}|{slot['workflow']}"
            truth['added'].setdefault(group, {}).setdefault(slot['input_id'], []).append(row['absolute_overhead_seconds'])
            truth['native'].setdefault(group, {}).setdefault(slot['input_id'], []).append(native_r)
            truth['log_ratio_rows'].setdefault(group, []).append((row['paired_log_ratio'], (engine, slot['slot']) in compromised))
        with (folder_engine/'cases.jsonl').open('w', encoding='utf-8', newline='\n') as handle:
            for row in records:
                handle.write(json.dumps(row, sort_keys=True)+'\n')
        with (folder_engine/'attempt_starts.jsonl').open('w', encoding='utf-8', newline='\n') as handle:
            for slot in slots:
                handle.write(json.dumps({**slot, 'attempt_started_utc': 'synthetic'})+'\n')
        (folder_engine/'planned_slots.json').write_text(json.dumps(slots, indent=2)+'\n', encoding='utf-8')
        (folder_engine/'run_metadata.json').write_text(json.dumps({
            'plan_sha256': plan_sha, 'freeze_sha256': freeze_sha,
            'revision': {'options': {'e4_session': True}, 'e4_host': {'os': 'synthetic'}}}), encoding='utf-8')
        (folder_engine/'summary.json').write_text(json.dumps({'records_sha256': sha(folder_engine/'cases.jsonl')}),
                                                  encoding='utf-8')
    def span(batch, workers, number):
        base = 1000.*workers**-0.8 if batch == 'audited_only' else 300.*workers**-0.9
        return base*(1. if number == 1 else (1.04 if batch == 'audited_only' else 0.98))
    throughput = folder/'throughput'
    throughput.mkdir()
    runs, jobs, starts = [], [], []
    labels = {'label': LABEL, 'attempt': 'first attempt'}
    for run in throughput_plan['runs']:
        total = span(run['batch'], run['workers'], run['pass'])
        rounds = math.ceil(len(throughput_plan['jobs'])/run['workers'])
        duration = total/rounds
        for job in throughput_plan['jobs']:
            launch, end = (job['job']//run['workers'])*duration, (job['job']//run['workers']+1)*duration
            peak = (2.6*GIB if job['job'] == 1 else 600*2**20) if job['engine'] == 'mirp' else 300*2**20
            running = min(job['job'] % run['workers'], len(throughput_plan['jobs']))
            jobs.append({**labels, **{key: run[key] for key in ('run', 'pass', 'workers', 'batch', 'arm')},
                         **{key: job[key] for key in e4_throughput.JOB_FIELDS}, 'final_state': 'completed',
                         'launch_offset_seconds': launch, 'end_offset_seconds': end, 'wall_seconds': duration,
                         'seconds': 0.8*duration, 'peak_memory_bytes': peak,
                         'output_digest': {'sha256': hashlib.sha256(f"{job['input_id']}|{job['engine']}".encode()).hexdigest()},
                         'load_before_launch': {'idle_fraction': 0.95-running/24., 'jobs_running': running,
                                                'busy_fraction_beyond_running_jobs': 0.05},
                         'power_compromised': False})
            starts.append({**labels, **{key: run[key] for key in ('run', 'pass', 'workers', 'batch', 'arm')},
                           **{key: job[key] for key in e4_throughput.JOB_FIELDS}})
        makespan = max(job['end_offset_seconds'] for job in jobs if job['run'] == run['run'])
        invalid = run['run'] in invalid_runs
        runs.append({**labels, **run, 'planned_jobs': len(throughput_plan['jobs']), 'completed_jobs': len(throughput_plan['jobs']),
                     'makespan_seconds': makespan+(150. if invalid else 0.), 'makespan_valid_for_T': not invalid,
                     'mid_batch_launch_refusals': int(invalid), 'mid_batch_power_waited_seconds': 150 if invalid else 0,
                     'power_compromised': invalid or run['run'] in compromised_runs, 'background_load_flagged': False,
                     'max_concurrent_jobs': run['workers']})
    for name, rows in (('jobs.jsonl', jobs), ('runs.jsonl', runs), ('job_starts.jsonl', starts)):
        write_lines(throughput/name, rows)
    (plan_dir/'plan_record.json').write_text(json.dumps({
        'timing_plan_sha256': plan_sha, 'timing_freeze_sha256': freeze_sha, 'attempt': 'first attempt',
        'throughput_plan_sha256': sha(plan_dir/'throughput_plan.json')}), encoding='utf-8')
    (throughput/'summary.json').write_text(json.dumps({
        'status': 'completed', 'attempt': 'first attempt', 'label': LABEL,
        'throughput_plan_sha256': sha(plan_dir/'throughput_plan.json'), 'timing_plan_sha256': plan_sha,
        'freeze_sha256': freeze_sha, **{f'{name}_sha256': sha(throughput/f'{name}.jsonl')
                                        for name in ('jobs', 'runs', 'job_starts')}}), encoding='utf-8')
    (folder/'run_record.json').write_text(json.dumps({'status': 'completed', 'label': LABEL, 'attempt': 'first attempt'}),
                                          encoding='utf-8')
    truth['span'] = span
    return truth


def e2_row(input_id, collection, workflow, seconds, ac='online'):
    return {'input_id': input_id, 'engine': 'pyradiomics', 'collection': collection, 'workflow': workflow, 'completed': True,
            'report': {'elapsed_seconds': seconds, 'checkpoints': [{'contract': {'candidate_shape': [10**7, 1, 1]}}]},
            'worker_wall_seconds': seconds+5, 'pair_peak_memory_after': {'bytes': 3*GIB},
            'revision_worker_window': {'power_before': {'ac_line': 'online'}, 'power_after': {'ac_line': ac}}}


def fabricate_e2(root):
    """E2a Heart full volumes (one record on battery); E2c with the 30-mm context series, a full-volume plan holding one
    record that is not a full volume, and a separately labelled retry folder. Only first-attempt full-volume records
    of the full-volume plans may be read."""
    write_lines(root/'E2a'/'E2a_heart_pyradiomics'/'cases.jsonl',
                [e2_row(f'Task02_Heart_la_{index:03d}_full', 'Task02_Heart', 'identity_mr', seconds, ac)
                 for index, (seconds, ac) in enumerate(((10., 'online'), (20., 'online'), (40., 'online'), (1000., 'offline')))])
    write_lines(root/'E2c'/'E2c_ctx30_pyradiomics'/'cases.jsonl',
                [e2_row('Task06_Lung_lung_037_ctx30', 'Task06_Lung', 'cubic_2_ct', 5.)])
    write_lines(root/'E2c'/'E2c_full_pyradiomics'/'cases.jsonl',
                [e2_row('Task06_Lung_lung_037_full', 'Task06_Lung', 'cubic_2_ct', 30.),
                 e2_row('Task06_Lung_lung_038_ctx60', 'Task06_Lung', 'cubic_2_ct', 6.)])
    write_lines(root/'E2c'/'E2c_full_pyradiomics_technical_retry_1'/'cases.jsonl',
                [e2_row('Task06_Lung_lung_037_full', 'Task06_Lung', 'cubic_2_ct', 31.)])
    write_lines(root/'E2c'/'technical_retry_1'/'E2c_full_pyradiomics'/'cases.jsonl',
                [e2_row('Task06_Lung_lung_037_full', 'Task06_Lung', 'cubic_2_ct', 32.)])


def analyse_quick(folder, output, **kwargs):
    return ea.analyse(folder, output, e2_dirs=[], mixed_replicates=2, scaling_replicates=2, e0b_dir=None, **kwargs)


def tables_say_checks_failed(output):
    return all('Checks failed:' in (output/f'T-E4.{index}.md').read_text(encoding='utf-8') for index in range(1, 7)) and \
        'Checks failed:' in (output/'F-E4_caption.txt').read_text(encoding='utf-8')


def analysis_group(state):
    scratch = Path(tempfile.mkdtemp(prefix='e4_analysis_', dir=state['scratch']))
    source = json.loads(run_e4.SOURCE_PLAN.read_text(encoding='utf-8'))
    plan = run_e4.build_timing_plan(source, run_e4.SOURCE_PLAN_SHA256, 'protocol/prospective_operational/coverage_plan.json',
                                    run_e4.EXPECTED_SOURCES)
    throughput_plan = e4_throughput.build_throughput_plan(plan, 'x'*64)
    truth = fabricate(scratch/'E4', plan, throughput_plan)
    fabricate_e2(scratch)
    first_cubic = next(workflow['id'] for workflow in plan['workflows']
                       if plan['inputs'][0]['modality'] in workflow['modalities'] and workflow['id'].startswith('cubic'))
    fabricate_e0b(scratch/'E0b', plan, {('pyradiomics', plan['inputs'][0]['id'], first_cubic)})
    started = time.perf_counter()
    summary = ea.analyse(scratch/'E4', scratch/'analysis', e2_dirs=[scratch/'E2a', scratch/'E2c'], mixed_replicates=40,
                         scaling_replicates=300, e0b_dir=scratch/'E0b')
    seconds = time.perf_counter()-started
    output = scratch/'analysis'
    check(summary['checks_passed'] and summary['integrity_checks_passed'] and summary['run_complete']
          and all(summary['checks']['integrity'].values()) and all(summary['checks']['completeness'].values())
          and all(summary['analysis_code_against_e4_freeze'].values()) and summary['checks_statement'] is None,
          f'analysis of fabricated full-size records: every integrity and completeness check passed, the analysis code '
          f'equals the E4 freeze ({seconds:.0f} s)')
    agreement = summary['e0b_digest_agreement']
    check(agreement['e0b_present']
          and agreement['per_engine'] == {'pyradiomics': {'compared': 144, 'measured_equal': 142, 'warmup_equal': 142,
                                                          'not_in_e0b': 0},
                                          'mirp': {'compared': 144, 'measured_equal': 144, 'warmup_equal': 144,
                                                   'not_in_e0b': 0}}
          and len(agreement['differing']) == 2
          and 'measured 142/144' in (output/'T-E4.1.md').read_text(encoding='utf-8'),
          'E0b digest agreement (descriptive): the two pairs of the one differing cell are found and listed')
    check(ea.COMPLEXITY_MARKDOWN.read_text(encoding='utf-8') == ea.complexity_markdown()
          and json.loads((output/'analysis_record.json').read_text(encoding='utf-8'))['complexity_markdown_equals_rendering']
          and summary['checks']['integrity']['complexity_markdown_equals_rendering'],
          'analysis/e4_complexity.md equals the rendering of analysis/e4_complexity.json (an integrity check)')
    results = {name: json.loads((output/f'{name}.json').read_text(encoding='utf-8'))
               for name in ('T-E4.1', 'T-E4.2', 'T-E4.3', 'T-E4.4', 'T-E4.5', 'T-E4.6')}
    groups = results['T-E4.1']['groups']
    good = len(groups) == 12
    for group in groups:
        medians = [type7(values, .5) for values in truth['added'][group['group']].values()]
        natives = [type7(values, .5) for values in truth['native'][group['group']].values()]
        stats, native = group['source_medians']['added'], group['source_medians']['native']
        good &= stats['n'] == 12 and abs(stats['median']-type7(medians, .5)) < 1e-12 and abs(stats['q1']-type7(medians, .25)) < 1e-12 \
            and abs(stats['maximum']-max(medians)) < 1e-12 and abs(native['median']-type7(natives, .5)) < 1e-12 \
            and group['final_states']['completed'] == 24 and group['exact_preservation_warmup'] == 24 \
            and group['outside_python_overlap_pairs'] is None
    check(good, 'T-E4.1: 12 groups; source-median summaries equal the known values; 24 of 24 pairs completed per group; '
                'no host monitor record: the overlap count is n/a')
    states = results['T-E4.1']['states']
    check(any(item['category'] == 'unresolved' and item['pairs'] == 24 for item in states
              if item['engine'] == 'pyradiomics' and item['workflow_kind'] == 'cubic_2'),
          'T-E4.1: times of unresolved and satisfied executions are separated within each engine x workflow')
    estimates = results['T-E4.2']['estimates']
    means = {group: sum(value for value, _ in rows)/len(rows) for group, rows in truth['log_ratio_rows'].items()}
    check(len(estimates) == 12 and max(abs(estimates[group]['beta']-means[group]) for group in means) < 1e-8
          and results['T-E4.2']['primary_ci'] == 'bootstrap' and results['T-E4.2']['bootstrap']['replicates'] == 40,
          'T-E4.2: fixed effects equal the known group means; bootstrap CI primary')
    expected = {('pyradiomics', 'identity'): 'consistent_with_linear_cost', ('pyradiomics', 'cubic_2'): 'departure_above_linear',
                ('mirp', 'identity'): 'departure_below_linear', ('mirp', 'cubic_2'): 'consistent_with_linear_cost'}
    found = {(cell['engine'], cell['workflow_kind']): cell['models']['n_g']['slopes']['n_g'] for cell in results['T-E4.3']['cells']}
    check(all(found[key]['classification'] == value and abs(found[key]['slope']-truth['slopes'][key]) < 1e-9
              for key, value in expected.items())
          and all(found[key]['bootstrap_ci_within_collection'] is not None for key in expected)
          and 'within collection (secondary)' in (output/'T-E4.3.md').read_text(encoding='utf-8'),
          'T-E4.3: the fabricated slopes 1.0, 1.5 and 0.6 are recovered and classified by the interpretation rule; the '
          'within-collection CI is shown as secondary')
    throughput = results['T-E4.6']
    audited = {row['workers']: row for row in throughput['rows'] if row['batch'] == 'audited_only'}
    t_one = (truth['span']('audited_only', 1, 1)+truth['span']('audited_only', 1, 2))/2
    t_eight = (truth['span']('audited_only', 8, 1)+truth['span']('audited_only', 8, 2))/2
    check(abs(audited[8]['S']-t_one/t_eight) < 1e-9 and throughput['memory_feasible_workers'] == 9
          and throughput['output_agreement']['identical_output_in_every_execution'] == 48
          and throughput['records']['checks']['concurrency_within_pool']
          and all(row['final_states'] == {'completed': 96, 'failed': 0, 'timeout': 0, 'started_without_record': 0,
                                          'unstarted': 0} and row['planned_jobs_total'] == 96 for row in throughput['rows'])
          and abs(audited[1]['idle_fraction_before_job_launches']['median']-0.95) < 1e-12
          and throughput['jobs_without_observable_peak'] == {'completed': 0, 'failed': 0, 'timeout': 0},
          f"T-E4.6: S(8) = {audited[8]['S']:.3f} as fabricated; W_mem = 9 from the 2.6 GiB peak; outputs agree 48/48; "
          f"96 of 96 planned jobs completed per row; the idle fraction before job launches summarised")
    projection = results['T-E4.5']
    row = next(item for item in projection['rows'] if item['group'] == groups[0]['group'])
    check(projection['projection_workers'] == 8 and abs(row['added']['serial_hours']-1000*groups[0]['source_medians']['added']['median']/3600) < 1e-12
          and abs(row['added']['parallel_hours']-row['added']['serial_hours']/audited[8]['S']) < 1e-12,
          'T-E4.5: serial 1,000 x the group median; parallel divided by S(8), the largest measured pool not above W_mem = 9')
    by_pool = row['audited']['parallel_hours_by_pool']
    check([item['workers'] for item in by_pool] == [1, 2, 4, 8, 12]
          and [item['memory_feasible'] for item in by_pool] == [True, True, True, True, False]
          and all(abs(item['hours']-row['audited']['serial_hours']/audited[item['workers']]['S']) < 1e-12 for item in by_pool),
          'T-E4.5: the arithmetic for every measured pool is kept, with W = 12 marked not memory-feasible (W_mem = 9)')
    full = projection['full_volume']
    e2 = summary['e2_full_volume_records']
    folders = {entry['arm']: entry for entry in e2['folders']}
    check(projection['e2_records']['excluded_on_battery'] == 1 and full['memory_feasible_workers'] == 8
          and len(full['rows']) == 1 and abs(full['rows'][0]['serial_hours']-1000*20/3600) < 1e-12
          and full['rows'][0]['arms'] == ['E2a'],
          'T-E4.5: full-volume Heart rows from single-run E2 records; the record on battery is excluded; W_mem = 8')
    check(e2['usable'] == 4 and e2['usable_by_arm'] == {'E2a': 3, 'E2c': 1}
          and folders['E2c']['ledgers_read'] == ['E2c_full_pyradiomics/cases.jsonl']
          and folders['E2a']['ledgers_read'] == ['E2a_heart_pyradiomics/cases.jsonl'],
          'E2 records: the full-volume plan ledgers read, named relative to their arm folder, counted per arm')
    read = [Path(path).parent.name for path in folders['E2c']['ledgers_read']]
    not_read = sorted(Path(path).parent.name for path in folders['E2c']['ledgers_not_read'])
    caption = (output/'F-E4_caption.txt').read_text(encoding='utf-8')
    check(read == ['E2c_full_pyradiomics'] and not_read == ['E2c_ctx30_pyradiomics', 'E2c_full_pyradiomics',
                                                            'E2c_full_pyradiomics_technical_retry_1']
          and folders['E2c']['records_not_full_volume'] == 1 and folders['E2c']['usable'] == 1
          and folders['E2a']['usable'] == 3 and folders['E2a']['excluded_on_battery'] == 1
          and 'E2a 3, E2c 1' in caption,
          'E2 full-volume series: E2c is read, but only its first-attempt full-volume plan and records with a _full id; the '
          'context series and retry folders are listed and not read; per-arm counts in analysis.json and the caption')
    check(results['T-E4.4']['check']['passed'], 'T-E4.4: the complexity table is rendered with its verified line references')
    figure = summary['figure']
    check(abs(figure['width_mm']-174) < 0.5 and figure['minimum_font_pt'] >= 8 and figure['caption_first_sentence_is_label']
          and figure['mathtext_texts'] == [] and figure['engine_distinguishable_without_colour']
          and figure['engine_encodings']['pyradiomics']['line_widths'] != figure['engine_encodings']['mirp']['line_widths']
          and all((output/name).is_file() for name in figure['files']),
          f"F-E4: {figure['width_mm']:.1f} mm wide, smallest lettering {figure['minimum_font_pt']} pt with no mathtext, "
          f"engine shown by marker family and line width as well as colour, caption opens with the label")
    footnote = summary['footnote']
    check(all(footnote in (output/f'T-E4.{index}.md').read_text(encoding='utf-8') for index in range(1, 7))
          and footnote.startswith('Revision-stage, post hoc relative to the original frozen evaluation'),
          'every table carries the label in a footnote')
    check(all('no pair was flagged power_compromised' in (output/f'T-E4.{index}.md').read_text(encoding='utf-8')
              for index in (1, 2, 3, 5))
          and 'no E4c batch was flagged power_compromised' in (output/'T-E4.6.md').read_text(encoding='utf-8'),
          'sensitivity analysis: with nothing flagged, the tables say that it equals the primary analysis')
    check(no_paths(output), 'analysis outputs contain no absolute path')
    record = json.loads((output/'analysis_record.json').read_text(encoding='utf-8'))
    check(record['environment']['equal_to_freeze'] and record['protocol_replicates'] is False
          and record['bootstrap']['mixed_model']['seed'] == 20261201 and record['bootstrap']['scaling']['seed'] == 20261202
          and record['interpreter_flags'] == {'isolated': True, 'dont_write_bytecode': True, 'utf8_mode': True},
          'analysis record: ENV_TOOLS inventory equal to the freeze; seeds recorded; reduced replicates flagged; '
          'interpreter flags -I -B -X utf8')
    check(not (scratch/'analysis.partial').exists()
          and set(record['outputs_sha256']) | {'analysis_record.json'} == {path.name for path in output.iterdir()}
          and all(b'\r\n' not in path.read_bytes() for path in output.iterdir() if path.suffix in ('.json', '.md', '.txt')),
          'analysis outputs: the staging folder was renamed with every output hashed in the record; LF line endings')
    try:
        ea.analyse(scratch/'E4', output, e2_dirs=[], mixed_replicates=2, scaling_replicates=2, e0b_dir=None)
        refused = False
    except SystemExit:
        refused = True
    check(refused, 'refused: an existing analysis output folder')
    (scratch/'analysis_unfinished.partial').mkdir()
    try:
        ea.analyse(scratch/'E4', scratch/'analysis_unfinished', e2_dirs=[], mixed_replicates=2, scaling_replicates=2,
                   e0b_dir=None)
        refused = False
    except SystemExit:
        refused = True
    check(refused and not (scratch/'analysis_unfinished').exists(), 'refused: an unfinished .partial analysis folder exists')
    try:
        ea.attempt_folder(scratch/'E4')
        refused = False
    except SystemExit:
        refused = True
    check(refused and ea.attempt_folder(ea.E4) == ea.E4.resolve()
          and ea.attempt_folder(ea.E4/'technical_retry_2') == (ea.E4/'technical_retry_2').resolve(),
          '--e4-dir accepts only results/revision_2026_12/E4 and its technical_retry_N folders')
    # Records changed after their summaries, and analysis code that differs from the E4 freeze.
    tampering = {'timing': ('timing/mirp/cases.jsonl', 'timing_ledgers_consistent'),
                 'jobs': ('throughput/jobs.jsonl', 'throughput_ledgers_consistent'),
                 'runs': ('throughput/runs.jsonl', 'throughput_ledgers_consistent'),
                 'starts': ('throughput/job_starts.jsonl', 'throughput_ledgers_consistent')}
    for name, (path, flag) in tampering.items():
        tampered = scratch/f'E4_tampered_{name}'
        shutil.copytree(scratch/'E4', tampered)
        rows = (tampered/path).read_text(encoding='utf-8').splitlines()
        (tampered/path).write_text('\n'.join(rows[1:] if name != 'timing' else rows+[''])+'\n', encoding='utf-8')
        summary = analyse_quick(tampered, scratch/f'analysis_tampered_{name}')
        throughput_checks = summary['throughput_records']['checks']
        binding = {'jobs': 'summary_binds_jobs', 'runs': 'summary_binds_runs', 'starts': 'summary_binds_job_starts'}
        check(not summary['checks_passed'] and not summary['integrity_checks_passed'] and summary['run_complete']
              and not summary['checks']['integrity'][flag]
              and (name == 'timing' or not throughput_checks[binding[name]])
              and tables_say_checks_failed(scratch/f'analysis_tampered_{name}'),
              f'{path} changed after its summary: {flag} false, checks_passed false, every table and the caption say so')
    stale = scratch/'E4_code_differs'
    fabricate(stale, plan, throughput_plan, code_hash_wrong=True)
    summary = analyse_quick(stale, scratch/'analysis_code_differs')
    check(not summary['checks_passed'] and not summary['checks']['integrity']['analysis_code_equals_e4_freeze']
          and summary['analysis_code_against_e4_freeze']['scripts/revision_2026_12/analysis/e4_analysis.py'] is False
          and tables_say_checks_failed(scratch/'analysis_code_differs'),
          'analysis code that differs from the SHA-256 bound by the E4 freeze: checks_passed false')
    # W_mem from every observed peak: a failed job's peak and a timed-out job's process-tree peak count.
    peaks = scratch/'E4_peaks'
    fabricate(peaks, plan, throughput_plan)
    rows = lines(peaks/'throughput'/'jobs.jsonl')
    rows[3].update(final_state='failed', reason_code='native_arm_failed', peak_memory_bytes=6*GIB, seconds=None)
    rows[5].update(final_state='timeout', reason_code='job_timeout', peak_memory_bytes_observed_by_controller=7*GIB)
    del rows[5]['peak_memory_bytes'], rows[5]['seconds']
    rows[7].update(final_state='failed', reason_code='job_preflight_failed')
    del rows[7]['peak_memory_bytes'], rows[7]['seconds']
    write_lines(peaks/'throughput'/'jobs.jsonl', rows)
    rebind_throughput(peaks/'throughput')
    summary = analyse_quick(peaks, scratch/'analysis_peaks')
    t6 = json.loads((scratch/'analysis_peaks'/'T-E4.6.json').read_text(encoding='utf-8'))
    check(t6['max_job_peak_bytes'] == 7*GIB and t6['memory_feasible_workers'] == 3
          and t6['jobs_without_observable_peak'] == {'completed': 0, 'failed': 1, 'timeout': 0}
          and t6['peaks_observed'] == {'completed': 957, 'failed': 1, 'timeout': 1} and summary['integrity_checks_passed'],
          'W_mem from the largest observed per-job peak, failed and timed-out jobs included (7 GiB: W_mem = 3); a job '
          'without an observable peak is counted')
    # An interrupted E4c stage: the last batch has no run record and only 10 of its 48 jobs ended (3 failed).
    interrupted = scratch/'E4_interrupted'
    fabricate(interrupted, plan, throughput_plan)
    folder = interrupted/'throughput'
    runs = lines(folder/'runs.jsonl')
    jobs = lines(folder/'jobs.jsonl')
    last = runs[-1]['run']
    kept = [job for job in jobs if job['run'] != last] + \
        [dict(job, final_state='failed') if job['job'] < 3 else job for job in jobs if job['run'] == last and job['job'] < 10]
    write_lines(folder/'runs.jsonl', runs[:-1])
    write_lines(folder/'jobs.jsonl', kept)
    value = rebind_throughput(folder)
    value['status'] = 'interrupted'
    (folder/'summary.json').write_text(json.dumps(value), encoding='utf-8')
    (interrupted/'run_record.json').write_text(json.dumps({'status': 'interrupted_or_failed'}), encoding='utf-8')
    summary = analyse_quick(interrupted, scratch/'analysis_interrupted')
    t6 = json.loads((scratch/'analysis_interrupted'/'T-E4.6.json').read_text(encoding='utf-8'))
    row = next(item for item in t6['rows'] if item['batch'] == 'native_only' and item['workers'] == 1)
    text = (scratch/'analysis_interrupted'/'T-E4.6.md').read_text(encoding='utf-8')
    check(row['final_states'] == {'completed': 55, 'failed': 3, 'timeout': 0, 'started_without_record': 38, 'unstarted': 0}
          and row['planned_jobs_total'] == 96 and row['runs_started_without_record'] == [last]
          and '| native-only | 1 |' in text and '55/96 | 3; 0; 38; 0' in text
          and 'E4c stage status: interrupted' in text and f'started without a run record: [{last}]' in text
          and summary['integrity_checks_passed'] and not summary['run_complete'] and not summary['checks_passed']
          and summary['checks']['completeness']['throughput_stage_completed'] is False,
          'interrupted E4c stage: T-E4.6 counts 55 of 96 jobs completed, 3 failed and 38 started without record for the '
          'interrupted pool, names the batch and the stage status; completeness fails')
    # A batch whose makespan holds a mid-batch AC wait is not a valid T(W); it stays listed.
    invalid_run = next(run['run'] for run in throughput_plan['runs']
                       if run['batch'] == 'audited_only' and run['workers'] == 8 and run['pass'] == 2)
    invalid = scratch/'E4_invalid'
    truth_invalid = fabricate(invalid, plan, throughput_plan, invalid_runs={invalid_run})
    summary = analyse_quick(invalid, scratch/'analysis_invalid')
    t6 = json.loads((scratch/'analysis_invalid'/'T-E4.6.json').read_text(encoding='utf-8'))
    eight = next(item for item in t6['rows'] if item['batch'] == 'audited_only' and item['workers'] == 8)
    primary_eight = next(item for item in t6['speedups']['audited_only'] if item['workers'] == 8)
    sensitive_eight = next(item for item in t6['sensitivity_power_compromised']['rows']
                           if item['batch'] == 'audited_only' and item['workers'] == 8)
    check(abs(eight['T_seconds']-truth_invalid['span']('audited_only', 8, 1)) < 1e-9 and eight['runs_used'] == 1
          and primary_eight['runs_invalid_makespan'] == [invalid_run] and eight['batches_with_mid_batch_wait'] == 1
          and eight['mid_batch_waited_seconds'] == 150 and sensitive_eight['planned_runs'] == 1
          and '(not valid)' in (scratch/'analysis_invalid'/'T-E4.6.md').read_text(encoding='utf-8'),
          'a batch with a mid-batch AC wait: its makespan is shown as not valid and T(8) uses the other pass; the batch, '
          'power_compromised, leaves the sensitivity analysis')
    # power_compromised pairs and batches: primary keeps them; the sensitivity sections are rendered.
    compromised = {('pyradiomics', 0), ('pyradiomics', 7), ('mirp', 3)}
    truth = fabricate(scratch/'E4_power', plan, throughput_plan, compromised=compromised, compromised_runs={2})
    summary = ea.analyse(scratch/'E4_power', scratch/'analysis_power', e2_dirs=[], mixed_replicates=5, scaling_replicates=20, e0b_dir=None)
    sensitivity = summary['sensitivity_power_compromised']
    estimates = sensitivity['timing']['mixed']['estimates']
    lung = {group: sum(value for value, _ in rows)/len(rows) for group, rows in truth['log_ratio_rows'].items()
            if group.startswith('Task06_Lung')}
    primary = json.loads((scratch/'analysis_power'/'T-E4.1.json').read_text(encoding='utf-8'))['groups']
    direct = tm.mixed_estimates(tm.fit_mixed(tm.mixed_frame([row for row in tm.pair_rows(
        lines(scratch/'E4_power'/'timing'/'pyradiomics'/'cases.jsonl')+lines(scratch/'E4_power'/'timing'/'mirp'/'cases.jsonl'))
        if row['power_compromised'] is not True]))[0])['estimates']
    check(sensitivity['excluded_pairs'] == 3 and sum(group['analysed_pairs'] for group in primary) == 288
          and sum(group['analysed_pairs'] for group in sensitivity['timing']['groups']) == 285
          and max(abs(estimates[group]['beta']-direct[group]['beta']) for group in direct) < 1e-10
          and max(abs(estimates[group]['beta']-value) for group, value in lung.items()) < 1e-8,
          'sensitivity: the 3 power_compromised pairs stay in the primary analysis (288) and are excluded in the '
          'sensitivity analysis (285), with T-E4.1 to T-E4.3 recomputed')
    texts = {index: (scratch/'analysis_power'/f'T-E4.{index}.md').read_text(encoding='utf-8') for index in range(1, 7)}
    t6 = json.loads((scratch/'analysis_power'/'T-E4.6.json').read_text(encoding='utf-8'))
    check(all('sensitivity analysis without the 3 pairs flagged power_compromised' in texts[index] for index in (1, 2, 3))
          and 'sensitivity analysis without the 3 pairs and 1 E4c batches flagged power_compromised' in texts[5]
          and 'sensitivity analysis without the 1 batches flagged power_compromised' in texts[6]
          and t6['sensitivity_power_compromised']['excluded_runs'] == [2]
          and 'sensitivity_power_compromised' in json.loads((scratch/'analysis_power'/'T-E4.2.json').read_text(encoding='utf-8')),
          'sensitivity analysis rendered as labelled sections of T-E4.1, T-E4.2, T-E4.3, T-E4.5 and T-E4.6 (and in their JSON)')
    if state.get('mini_run'):
        mini = Path(state['mini_run'])
        # The default E0b folder holds the real public E0b ledgers; the synthetic sources are not in them.
        summary = ea.analyse(mini, scratch/'analysis_mini', e2_dirs=[], mixed_replicates=5, scaling_replicates=20)
        check(summary['checks_passed'] and all((scratch/'analysis_mini'/f'T-E4.{index}.md').is_file() for index in range(1, 7))
              and (scratch/'analysis_mini'/'F-E4.pdf').is_file() and no_paths(scratch/'analysis_mini')
              and all(summary['run_record_binding'].values()) and len(summary['run_record_binding']) >= 12,
              'analysis of the synthetic mini E4 of group 4: every check passed (the run record binds every ledger); all '
              'tables and the figure written')
        agreement = summary['e0b_digest_agreement']
        check(agreement['e0b_present'] and all(value['not_in_e0b'] == 12 and value['compared'] == 0
                                               for value in agreement['per_engine'].values())
              and set(agreement['per_engine']) == {'pyradiomics', 'mirp'},
              'the public E0b ledgers are read; the synthetic sources of the mini run are not in them (12 per engine)')
        monitor = lines(mini/'host_monitor.jsonl')
        states = [row for row in monitor if not row.get('final')]
        final = next(row for row in monitor if row.get('final'))
        index = next(position for position, row in enumerate(states) if row['outside_python_processes'])
        begin = datetime.fromisoformat(states[index]['utc'])-timedelta(seconds=states[index]['interval_seconds'])
        end = datetime.fromisoformat((states[index+1] if index+1 < len(states) else final)['utc'])
        flagged = 0
        for engine in ('pyradiomics', 'mirp'):
            starts = {row['slot']: datetime.fromisoformat(row['attempt_started_utc'])
                      for row in lines(mini/'timing'/engine/'attempt_starts.jsonl')}
            for row in lines(mini/'timing'/engine/'cases.jsonl'):
                opened = starts[row['slot']]
                flagged += opened <= end and opened+timedelta(seconds=row['worker_wall_seconds']) >= begin
        t1 = json.loads((scratch/'analysis_mini'/'T-E4.1.json').read_text(encoding='utf-8'))
        t6 = json.loads((scratch/'analysis_mini'/'T-E4.6.json').read_text(encoding='utf-8'))
        counted = sum(group['outside_python_overlap_pairs'] for group in t1['groups'])
        check(counted == flagged and 1 <= flagged < 24 and len(summary['host_monitor']['intervals_with_outside_python_processes']) == 1
              and all(row['batches_outside_python_overlap'] == 0 for row in t6['rows']),
              f'host monitor: {flagged} of 24 timing pairs meet the scripted outside Python process, as recomputed '
              f'independently from the monitor lines, the attempt starts and the worker wall times; no E4c batch does')
        loads = [row['idle_fraction_before_job_launches'] for row in t6['rows']]
        check(all(item['n'] == 8 and item['median'] == 0.9 for item in loads)
              and 'not valid' in (scratch/'analysis_mini'/'T-E4.6.md').read_text(encoding='utf-8'),
              'mini run: T-E4.6 summarises the idle fraction recorded before every job launch and marks the makespan '
              'with a mid-batch wait as not valid')
    if state.get('partial_run'):
        output = scratch/'analysis_partial_run'
        summary = ea.analyse(Path(state['partial_run']), output, e2_dirs=[], mixed_replicates=5, scaling_replicates=20,
                             e0b_dir=None)
        groups = json.loads((output/'T-E4.1.json').read_text(encoding='utf-8'))['groups']
        missing = [group for group in groups if group['engine'] == 'mirp']
        present = [group for group in groups if group['engine'] == 'pyradiomics']
        t6 = json.loads((output/'T-E4.6.json').read_text(encoding='utf-8'))
        check(summary['integrity_checks_passed'] and not summary['run_complete'] and not summary['checks_passed']
              and summary['checks']['completeness'] == {'run_record_status_completed': False, 'timing_ledgers_complete': False,
                                                        'throughput_stage_completed': False}
              and summary['run_status'] == 'completed_with_stage_failures'
              and len(groups) == 6 and len(missing) == 3
              and all(group['final_states']['unstarted'] == 2 and group['completed_pairs'] == 0 for group in missing)
              and all(group['final_states']['completed'] == 2 for group in present)
              and summary['timing_ledgers']['mirp']['present'] is False and len(t6['rows']) == 4
              and all(row['final_states']['unstarted'] == 4 and row['final_states']['completed'] == 0 for row in t6['rows'])
              and summary['throughput_records']['stage_status'] == 'not_started_stage_gate_failed'
              and summary['throughput_records']['checks']['stage_not_started_without_ledgers']
              and all((output/name).is_file() for name in ('T-E4.2.md', 'T-E4.3.md', 'T-E4.5.md', 'F-E4.pdf')),
              'analysis of the partial run: integrity passes and completeness fails; the MIRP groups are listed with 2 '
              'unstarted pairs each, every E4c job is unstarted, and every table and the figure are written')
        text = (output/'T-E4.1.md').read_text(encoding='utf-8')
        check('Synthetic_Heart MIRP identity | 0/2' in text and 'unstarted 6' in text and tables_say_checks_failed(output),
              'T-E4.1 of the partial run shows the unstarted MIRP groups and counts their pairs; every table says that '
              'the completeness checks failed')
    if state.get('retry_run'):
        output = scratch/'analysis_retry_run'
        summary = ea.analyse(Path(state['retry_run']), output, e2_dirs=[], mixed_replicates=5, scaling_replicates=20,
                             e0b_dir=None)
        check(summary['checks_passed'] and summary['attempt'] == 'technical retry 1' and summary['run_status'] == 'completed',
              'analysis of the technical retry: every check passed; the attempt is reported')


# ================================================================ main

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--roots', required=True, type=Path)
    parser.add_argument('--scratch', required=True, type=Path)
    parser.add_argument('--only', help='comma-separated subset of: '+', '.join(PYR_GROUPS+TOOLS_GROUPS))
    parser.add_argument('--tools', action='store_true', help=argparse.SUPPRESS)
    parser.add_argument('--mini-run', type=Path, help=argparse.SUPPRESS)
    parser.add_argument('--partial-run', type=Path, help=argparse.SUPPRESS)
    parser.add_argument('--retry-run', type=Path, help=argparse.SUPPRESS)
    args = parser.parse_args()
    roots = json.loads(args.roots.read_text(encoding='utf-8'))
    scratch = args.scratch.resolve()
    allowed = (Path(roots['roots']['REVPRIV'])/'selftest').resolve()
    if allowed not in scratch.parents:
        raise SystemExit('Use a scratch folder under REVPRIV/selftest/ (never REVPRIV/E4, a read-only root or the '
                         'repository).')
    scratch.mkdir(parents=True, exist_ok=True)
    selected = tuple(args.only.split(',')) if args.only else PYR_GROUPS+TOOLS_GROUPS
    if set(selected)-set(PYR_GROUPS+TOOLS_GROUPS):
        raise SystemExit('Unknown self-test group.')
    state = {'roots_path': args.roots.resolve(), 'roots': roots, 'scratch': scratch, 'mini_run': args.mini_run,
             'partial_run': args.partial_run, 'retry_run': args.retry_run}
    started = time.perf_counter()
    if args.tools:
        tools_imports()
        print(f'E4 self-test, ENV_TOOLS part: Python {sys.version.split()[0]}', flush=True)
        for group in [group for group in selected if group in TOOLS_GROUPS]:
            print(f'== {group}', flush=True)
            {'models': models_group, 'analysis': analysis_group}[group](state)
        print(f'ENV_TOOLS PART PASSED ({time.perf_counter()-started:.0f} s)', flush=True)
        return
    pyr_imports()
    print(f'E4 self-test: Python {sys.version.split()[0]}, groups {selected}', flush=True)
    tests = {'plan': plan_group, 'complexity': complexity_group, 'refusals': refusals_group,
             'end_to_end': end_to_end_group, 'throughput_failures': throughput_failures_group,
             'stage_failures': stage_failures_group, 'containment': containment_group}
    try:
        for group in [group for group in selected if group in PYR_GROUPS]:
            print(f'== {group}', flush=True)
            tests[group](state)
    finally:
        for path in RESULTS.glob(f'_selftest_e4_{os.getpid()}_*') if RESULTS.exists() else []:
            shutil.rmtree(path, ignore_errors=True)
    state['only_tools'] = [group for group in selected if group in TOOLS_GROUPS]
    if state['only_tools']:
        print('== ENV_TOOLS part: '+', '.join(state['only_tools']), flush=True)
        run_tools_part(state)
    cleanup_checks()
    print(f'SELFTEST PASSED (E4; groups {", ".join(selected)}; {time.perf_counter()-started:.0f} s); private outputs kept '
          f'in the scratch folder')


if __name__ == '__main__':
    main()
