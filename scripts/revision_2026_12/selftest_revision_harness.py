"""Self-test of the revision harness on synthetic inputs only; no study image is opened.

For the engine installed in the running interpreter it checks:
  1. storage: lossless storage of native outputs; the digest recomputed from a stored output
     equals the digest of the original, including non-finite values, 0-d arrays, integers and,
     when pandas is installed, MIRP-style tables;
  2. end_to_end: one synthetic coverage slot through the controller: the worker passes the
     revision gates (checker files, Appendix C.1 scripts, inventory, import locations), keeps
     both arms' outputs, the stored outputs reproduce the ledger digests, and the run metadata
     and summary carry the Section 0.2 label; refusals of public output outside
     results/revision_2026_12/, private logs inside the repository, an altered revision freeze
     record, and an interpreter that does not meet Section 1.2 (another PYTHON* variable, no
     PYTHONDONTWRITEBYTECODE, no -I, no -X utf8; the -B condition is checked in process and the
     gate is checked to precede every repository import, so that no test can write __pycache__);
  3. invariance: the frozen scripts/run_operational_benchmark.py and the revision harness run the
     same synthetic coverage plan (two synthetic MR sources, an MR image source and a CT image
     source with integral float32 HU, anisotropic spacing and flipped axes, in the six frozen
     workflows) and a timing plan (repeats 2); the ledger records are identical once run-specific
     leaves and revision-only fields are removed, also with --label 1, and no record field is
     added without an option;
  4. hooks: the P0 hook control reproduces the records and stored native outputs without hooks;
     each perturbation (P1a-P6; P7 for PyRadiomics) on one MR and one CT source in their three
     workflows is active in both arms with equal counts, the feature-input checkpoint is violated
     at the decidable identity slots while the loaded-input and shape-dispatch checkpoints
     (PyRadiomics) or the export checkpoint (MIRP) equal those of P0, preservation is still
     compared within the pair, the feature impact falls where the injection point puts it, and
     the feature-input grid and the voxels lost at its edge (P1b, P4) equal independent counts
     (PyRadiomics: the ROI bounding box; MIRP: the full grid);
  5. partner: P5 placement, the grid-edge counts and the ROI operations against brute-force
     definitions; P5 end to end on synthetic image files in the identity and both resampled
     workflows (MR, and CT partners of different spacing), with the partner and current spacings
     and their ratio recorded per placement; not_constructible slots (no partner, empty placed
     ROI); a partner whose file fails its hash check; a worker that refuses a partner map whose
     SHA-256 differs from the one its controller recorded;
  6. failures: a P2 offset that the integer storage type cannot hold is not_constructible; an
     exception raised by the perturbation code is perturbation_hook_failed; a native failure
     under a perturbation (P3 emptying a one-voxel-thick ROI) is recorded in both arms and the
     slot stays in the ledger;
  7. memory: the watchdog terminates a test-only allocating worker with its process tree; a
     worker below the cap completes with its child interpreter measured; the timeout terminates
     the tree; an excursion just before the worker exits is recorded as a cap exceedance; older
     and foreign processes presented as children are neither sampled nor terminated; the
     worker's own reported peak is checked; a real slot above a test cap (controller in process)
     is recorded as memory_cap; the 12,288 MiB cap leaves the records unchanged;
  8. timeout: --timeout-seconds overrides the plan, with and without the watchdog, and an
     exceeded timeout is recorded as worker_timeout with no worker left running;
  9. e4: the E4 session rules in process, with power_state, system_times and time.sleep
     replaced: refusal on battery, 30-s steps, the further 120 s, recorded waits,
     power_compromised, the background-load steps (a 5-s pause and a 5-s idle window, at most
     120 s) and flag, the host record, and a timing run through the controller;
 10. label: --label 2 on a synthetic two-label mask (PyRadiomics native label; MIRP binary mask
     from mask == 2; constructed tasks), checked against direct native extractions; every record
     carries revision_label 2, and label 1 adds no field;
 11. options: refusals of invalid or inapplicable options.
Public output that the harness must write under results/revision_2026_12/ is copied to the private
scratch folder and removed from the repository. The self-test fails if any of it remains, if any
__pycache__ exists in the repository at the end, or if a tested file changed during the run; the
SHA-256 of the tested files are printed at the start and at the end.

    python -I -B -X utf8 scripts/revision_2026_12/selftest_revision_harness.py --engine E
        --roots <private roots manifest> --scratch <folder under REVPRIV/selftest>
"""
import sys

if __name__ == '__main__' and not (sys.flags.isolated and sys.flags.dont_write_bytecode and sys.flags.utf8_mode):
    # Checked before the harness, and with it any repository module, is imported.
    raise SystemExit('Run the self-test with python -I -B -X utf8 (Section 1.2).')

import argparse  # noqa: E402
import ast  # noqa: E402
from contextlib import contextmanager  # noqa: E402
from copy import deepcopy  # noqa: E402
import hashlib  # noqa: E402
import importlib.util  # noqa: E402
import json  # noqa: E402
import os  # noqa: E402
from pathlib import Path  # noqa: E402
import platform  # noqa: E402
import re  # noqa: E402
import shutil  # noqa: E402
import subprocess  # noqa: E402
import tempfile  # noqa: E402
import time  # noqa: E402
from types import SimpleNamespace  # noqa: E402

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import revision_harness as harness  # noqa: E402  (inserts the repository root)
import numpy as np  # noqa: E402

PATH_PATTERN = re.compile(r'[A-Za-z]:[\\/]|\\\\|/Users/|/home/')
RESULTS = harness.ROOT/'results'/'revision_2026_12'
GROUPS = ('storage', 'end_to_end', 'invariance', 'hooks', 'partner', 'failures', 'memory', 'timeout', 'e4', 'label',
          'options')
MR_WORKFLOWS = ('identity_mr', 'linear_1p5_mr', 'cubic_2_mr')
CT_WORKFLOWS = ('identity_ct', 'linear_1p5_ct', 'cubic_2_ct')
ALL_WORKFLOWS = MR_WORKFLOWS+CT_WORKFLOWS
TESTED_FILES = ('revision_harness.py', 'revision_harness.diff', 'selftest_revision_harness.py')
RUN_SPECIFIC = ('worker_wall_seconds', 'baseline_seconds', 'audited_seconds', 'absolute_overhead_seconds',
                'paired_log_ratio')
REVISION_FIELDS = ('revision_environment', 'revision_imports', 'revision_worker_window', 'native_vectors',
                   'revision_perturbation', 'revision_memory_watchdog', 'revision_e4_session', 'revision_label')
BASE_REVISION_FIELDS = {'revision_environment', 'revision_imports', 'revision_worker_window'}
FEATURE_INPUT = {'pyradiomics': 'feature_input:original', 'mirp': 'original_feature_input'}
UNAFFECTED = {'pyradiomics': ('loaded_input', 'shape_dispatch'), 'mirp': ('original_image_export_after_extraction',)}
SOURCE_A = {'id': 'synthetic_a', 'kind': 'synthetic', 'seed': 987654, 'modality': 'mr', 'collection': 'synthetic'}
SOURCE_B = {'id': 'synthetic_b', 'kind': 'synthetic', 'seed': 24680, 'modality': 'mr', 'collection': 'synthetic'}
FLIPPED = (-1., 0., 0., 0., -1., 0., 0., 0., 1.)
# Synthetic CT sources: seed, ROI radii and centre (x, y, z voxels), spacing (mm).
CT_SOURCES = {'synth_ct_a': (11, (9.5, 8.2, 3.4), (21.3, 19.1, 6.6), (0.703125, 0.703125, 2.5)),
              'synth_ct_b': (12, (6.5, 11.1, 2.6), (23.4, 18.2, 7.1), (0.6, 0.6, 2.0))}


def check(condition, message):
    if not condition:
        raise SystemExit(f'SELFTEST FAILED: {message}')
    print(f'ok  {message}', flush=True)


def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


# ---------------------------------------------------------------- shared helpers

def plan():
    return {'schema_version': harness.SCHEMA, 'mode': 'coverage', 'repeats': 1, 'warmup_pairs_per_worker': 0,
            'native_threads': 1, 'timeout_seconds_per_pair': 300,
            'inputs': [{'id': 'synthetic_selftest', 'kind': 'synthetic', 'seed': 987654, 'modality': 'mr'}],
            'workflows': [{'id': 'identity', 'modalities': ['mr'], 'configs': {
                'pyradiomics': {'setting': {'binCount': 16}, 'imageType': {'Original': {}},
                                'featureClass': {'firstorder': ['Mean'], 'shape': ['VoxelVolume']}},
                'mirp': {'base_feature_families': ['statistics']}}}]}


def frozen_workflows(identifiers=MR_WORKFLOWS):
    """The frozen workflows of protocol/prospective_operational/coverage_plan.json."""
    frozen = json.loads((harness.ROOT/'protocol'/'prospective_operational'/'coverage_plan.json')
                        .read_text(encoding='utf-8'))
    return [workflow for workflow in frozen['workflows'] if workflow['id'] in identifiers]


def synthetic_plan(inputs, mode='coverage', workflows=MR_WORKFLOWS):
    return {'schema_version': harness.SCHEMA, 'mode': mode, 'repeats': 1 if mode == 'coverage' else 2,
            'warmup_pairs_per_worker': 0 if mode == 'coverage' else 1, 'native_threads': 1,
            'timeout_seconds_per_pair': 600, 'inputs': inputs, 'workflows': frozen_workflows(workflows)}


def environments(engine):
    """Environment entries that let the frozen verify_environment pass in the running interpreter."""
    from importlib.metadata import version
    own = {'python': platform.python_version(),
           'packages': {engine: version(engine), 'numpy': version('numpy'), 'SimpleITK': version('SimpleITK')}}
    unused = {'python': 'not used here', 'packages': {'numpy': 'not used', 'SimpleITK': 'not used'}}
    return {name: own if name == engine else {**unused, 'packages': {**unused['packages'], name: 'not used'}}
            for name in harness.ENGINES}


def frozen_module():
    spec = importlib.util.spec_from_file_location('frozen_operational_benchmark',
                                                  harness.ROOT/'scripts'/'run_operational_benchmark.py')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def write_plan(work, engine, name, value, private_inputs=None, creator=None):
    plan_path, freeze_path = work/f'{name}_plan.json', work/f'{name}_freeze.json'
    plan_path.write_text(json.dumps(value, indent=2)+'\n', encoding='utf-8')
    (creator or harness).create_freeze(plan_path, environments(engine), freeze_path, private_inputs=private_inputs)
    return plan_path, freeze_path


def clean_env():
    """The environment of every child process: no PYTHON* variable except PYTHONDONTWRITEBYTECODE=1."""
    environment = {key: value for key, value in os.environ.items() if not key.upper().startswith('PYTHON')}
    environment['PYTHONDONTWRITEBYTECODE'] = '1'
    return environment


def run(command, cwd, environment=None):
    process = subprocess.run(command, cwd=cwd, env=clean_env() if environment is None else environment,
                             capture_output=True, text=True, encoding='utf-8', timeout=3600)
    if process.returncode not in (0, 2):
        print(process.stdout[-3000:], process.stderr[-3000:], sep='\n', flush=True)
    return process


@contextmanager
def clean_environment():
    """Child processes started in this process inherit no PYTHON* variable except PYTHONDONTWRITEBYTECODE=1."""
    saved = dict(os.environ)
    for key in [key for key in os.environ if key.upper().startswith('PYTHON')]:
        del os.environ[key]
    os.environ['PYTHONDONTWRITEBYTECODE'] = '1'
    try:
        yield
    finally:
        os.environ.clear()
        os.environ.update(saved)


@contextmanager
def working_directory(path):
    """In-process controller runs: their workers start in the private work folder, never in the repository."""
    saved = Path.cwd()
    os.chdir(path)
    try:
        yield
    finally:
        os.chdir(saved)


class Run:
    """Copied public output, private logs and native vectors of one controller run."""

    def __init__(self, public, logs, vectors):
        self.public, self.logs, self.vectors = public, logs, vectors
        self.rows = [json.loads(line) for line in (public/'cases.jsonl').read_text(encoding='utf-8').splitlines()
                     if line.strip()]
        self.metadata = json.loads((public/'run_metadata.json').read_text(encoding='utf-8'))
        self.summary = json.loads((public/'summary.json').read_text(encoding='utf-8'))

    def by_cell(self):
        return {(row['input_id'], row['workflow']): row for row in self.rows}

    def features(self, row, arm='B'):
        """Stored native output of one arm as {name: value}."""
        body = json.loads((self.vectors/row['native_vectors']['file']).read_text(encoding='utf-8'))['arms'][arm]
        if body['kind'] == 'mapping':
            return {key: harness.decode_value(value) for key, value in body['entries']}
        return {name: harness.decode_value(value) for name, value in zip(body['columns'], body['rows'][0])}


@contextmanager
def public_output(engine, name):
    """A public output folder under results/revision_2026_12/, removed again afterwards."""
    created = not RESULTS.exists()
    public = RESULTS/f'_selftest_{engine}_{os.getpid()}_{name}'
    try:
        yield public
    finally:
        shutil.rmtree(public, ignore_errors=True)
        if public.exists():
            raise SystemExit(f'SELFTEST FAILED: the public self-test folder {public.name} could not be removed')
        if created and RESULTS.exists() and not any(RESULTS.iterdir()):
            RESULTS.rmdir()


def revision_run(engine, work, name, plan_path, freeze_path, *options, private_inputs=None, vectors=True):
    """Run the revision harness controller; return the copied outputs."""
    copy, logs = work/name, work/f'{name}_logs'
    vector_dir = work/f'{name}_vectors' if vectors else None
    with public_output(engine, name) as public:
        command = [sys.executable, '-I', '-X', 'utf8', '-B', str(HERE/'revision_harness.py'), '--engine', engine,
                   '--plan', str(plan_path), '--freeze', str(freeze_path), '--output', str(public),
                   '--private-log-dir', str(logs)]
        if private_inputs is not None:
            command += ['--private-inputs', str(private_inputs)]
        if vector_dir is not None:
            command += ['--vector-dir', str(vector_dir)]
        process = run(command+[str(option) for option in options], work)
        if public.exists():
            shutil.copytree(public, copy)
    if process.returncode != 0:
        print(process.stdout[-3000:], process.stderr[-3000:], sep='\n', flush=True)
    check(process.returncode == 0, f'{name}: controller finished with exit code 0 (got {process.returncode})')
    text = ''.join(path.read_text(encoding='utf-8') for path in copy.iterdir())
    check(not PATH_PATTERN.search(text), f'{name}: public outputs contain no absolute path')
    return Run(copy, logs, vector_dir)


def in_process_run(engine, work, name, plan_path, freeze_path, *options, private_inputs=None):
    """The controller in this process (harness.main), its workers in the private work folder."""
    logs = work/f'{name}_logs'
    with public_output(engine, name) as public, clean_environment(), working_directory(work):
        arguments = ['--engine', engine, '--plan', str(plan_path), '--freeze', str(freeze_path), '--output', str(public),
                     '--private-log-dir', str(logs)]
        if private_inputs is not None:
            arguments += ['--private-inputs', str(private_inputs)]
        harness.main(arguments+[str(option) for option in options])
        shutil.copytree(public, work/name)
    return Run(work/name, logs, None)


def frozen_run(engine, work, name, plan_path, freeze_path, private_inputs=None):
    """Run the frozen harness unchanged; it accepts any output folder."""
    command = [sys.executable, '-I', '-X', 'utf8', '-B', str(harness.ROOT/'scripts'/'run_operational_benchmark.py'),
               '--engine', engine, '--plan', str(plan_path), '--freeze', str(freeze_path),
               '--output', str(work/name), '--private-log-dir', str(work/f'{name}_logs')]
    if private_inputs is not None:
        command += ['--private-inputs', str(private_inputs)]
    process = run(command, work)
    check(process.returncode == 0, f'{name}: frozen harness finished with exit code 0 (got {process.returncode})')
    return Run(work/name, work/f'{name}_logs', None)


def refused(engine, work, name, plan_path, freeze_path, *options, flags=('-I', '-X', 'utf8', '-B'), environment=None):
    """(True if the controller refuses before creating any output, its stdout)."""
    with public_output(engine, name) as public:
        command = [sys.executable, *flags, str(HERE/'revision_harness.py'), '--engine', engine,
                   '--plan', str(plan_path), '--freeze', str(freeze_path), '--output', str(public),
                   '--private-log-dir', str(work/f'{name}_logs')]
        process = run(command+[str(option) for option in options], work, environment)
        created = public.exists() or (work/f'{name}_logs').exists()
    return process.returncode == 2 and not created, process.stdout


def comparable(record):
    """A record without run-specific leaves and revision-only fields."""
    record = json.loads(json.dumps(record))
    for key in RUN_SPECIFIC+REVISION_FIELDS:
        record.pop(key, None)
    if isinstance(record.get('report'), dict):
        record['report'].pop('elapsed_seconds', None)
    for key in ('pair_peak_memory_before', 'pair_peak_memory_after'):
        if isinstance(record.get(key), dict):
            record[key].pop('bytes', None)
    for phase in ('warmup', 'measured'):
        for arm in record.get(phase, {}).values():
            arm.pop('seconds', None)
    return record


def difference(first, second):
    """None if the record lists are equal after comparable(); otherwise where they differ."""
    first, second = [comparable(row) for row in first], [comparable(row) for row in second]
    if len(first) != len(second):
        return f'{len(first)} versus {len(second)} records'
    for index, (one, other) in enumerate(zip(first, second)):
        if one != other:
            return f'slot {index}: fields {sorted(key for key in set(one) | set(other) if one.get(key) != other.get(key))}'
    return None


def checkpoints(row):
    return {item['checkpoint']: item for item in row.get('report', {}).get('checkpoints', [])}


def write_pair(folder, name, image, mask, modality='mr', collection='synthetic'):
    """Write a synthetic image/mask pair as NIfTI; return the plan entry and the manifest entry."""
    import SimpleITK as sitk
    folder.mkdir(parents=True, exist_ok=True)
    paths = {'image': folder/f'{name}_image.nii.gz', 'mask': folder/f'{name}_mask.nii.gz'}
    sitk.WriteImage(image, str(paths['image']))
    sitk.WriteImage(mask, str(paths['mask']))
    entry = {'id': name, 'kind': 'image', 'modality': modality, 'collection': collection,
             'image_sha256': harness.digest(paths['image']), 'mask_sha256': harness.digest(paths['mask'])}
    return entry, {key: str(value) for key, value in paths.items()}


def axis_aligned(values, mask):
    import SimpleITK as sitk
    image, label = sitk.GetImageFromArray(values), sitk.GetImageFromArray(mask.astype(np.uint8))
    for item in (image, label):
        item.SetSpacing((1., 1., 1.)); item.SetOrigin((0., 0., 0.))
    return image, label


def ties_source(work):
    """Axis-aligned 1-mm source stored as float32: 2-mm PyRadiomics resampling samples on ties."""
    rng = np.random.default_rng(7)
    z, y, x = np.indices((26, 28, 30), dtype=float)
    roi = ((x-14.3)/8.5)**2+((y-13.1)/7.2)**2+((z-12.4)/6.1)**2 < 1
    values = (200+30*np.sin(x/4)+20*np.cos(y/5)+10*z/26+rng.normal(0, 4, roi.shape)).astype(np.float32)
    return write_pair(work/'inputs', 'synth_ties', *axis_aligned(values, roi))


def ct_arrays(name):
    """Integral float32 HU (the storage of the frozen Lung crops) and the ROI, in NumPy order (z, y, x)."""
    seed, radii, centre, _ = CT_SOURCES[name]
    rng = np.random.default_rng(seed)
    z, y, x = np.indices((14, 40, 44), dtype=float)
    roi = ((x-centre[0])/radii[0])**2+((y-centre[1])/radii[1])**2+((z-centre[2])/radii[2])**2 < 1
    values = np.round(-650+120*np.sin(x/5)+80*np.cos(y/6)+rng.normal(0, 30, roi.shape)+300*roi).astype(np.float32)
    return values, roi


def ct_source(work, name):
    """A synthetic CT pair on an anisotropic grid with flipped x and y axes, written as NIfTI."""
    import SimpleITK as sitk
    values, roi = ct_arrays(name)
    image, mask = sitk.GetImageFromArray(values), sitk.GetImageFromArray(roi.astype(np.uint8))
    for item in (image, mask):
        item.SetSpacing(CT_SOURCES[name][3]); item.SetOrigin((-180.0, -165.5, -310.0)); item.SetDirection(FLIPPED)
    return write_pair(work/'inputs', name, image, mask, modality='ct', collection='synthetic_ct')


def write_manifest(path, entries):
    path.write_text(json.dumps(entries, indent=2)+'\n', encoding='utf-8')
    return path


def alive(pid):
    api = harness.windows_process_api()
    kernel, ctypes = api['kernel'], api['ctypes']
    handle = kernel.OpenProcess(0x1000, False, pid)
    if not handle:
        return False
    try:
        code = api['wintypes'].DWORD()
        return bool(kernel.GetExitCodeProcess(handle, ctypes.byref(code))) and code.value == 259
    finally:
        kernel.CloseHandle(handle)


# ---------------------------------------------------------------- 1, 2: storage and end to end

def storage_checks():
    mapping = {'array0d': np.asarray(1.25), 'nan': np.float64('nan'), 'inf': float('inf'), 'ninf': -float('inf'),
               'int64': np.int64(7), 'int': 3, 'vector': np.asarray([1.0, float('nan')]), 'sum': 0.1+0.2,
               'float32': np.float32(1/3), 'flag': np.bool_(True)}
    stored = json.loads(json.dumps(harness.native_output_payload(mapping), allow_nan=False))
    check(harness.payload_digest(stored) == harness.feature_digest(mapping), 'mapping: stored values reproduce the digest')
    check(dict(stored['entries'])['sum'] == 0.1+0.2, 'mapping: finite floats are stored exactly')
    check(dict(stored['entries'])['nan'] == {'nonfinite': 'nan'} and dict(stored['entries'])['ninf'] == {'nonfinite': '-inf'},
          'mapping: non-finite values keep their kind')
    try:
        import pandas as pd
    except ImportError:
        print('--  pandas is not installed here; table storage is checked in the MIRP environment')
        return
    table = pd.DataFrame({'sample_name': ['x'], 'morph_volume': [12.5], 'stat_mean': [float('nan')],
                          'count': [np.int64(3)], 'flag': [True], 'ratio': [np.float32(0.1)]})
    stored = json.loads(json.dumps(harness.native_output_payload(table), allow_nan=False))
    numeric = table.select_dtypes(include=np.number)
    expected = harness.feature_digest({str(column): numeric[column].iloc[0] for column in numeric})
    check(harness.payload_digest(stored) == expected, 'table: stored values reproduce the frozen record() digest')
    check(stored['columns'] == [str(column) for column in table.columns], 'table: column names and order are kept')


def interpreter_checks(engine, work, plan_path, freeze_path):
    """Section 1.2 interpreter gate. Every refused run keeps -B or PYTHONDONTWRITEBYTECODE, so none can write
    __pycache__; the -B condition itself is checked in process."""
    flags = SimpleNamespace(isolated=1, dont_write_bytecode=1, utf8_mode=1)
    good = {'PYTHONDONTWRITEBYTECODE': '1', 'PATH': 'x'}
    check(harness.interpreter_gate(flags, good) == [], 'interpreter gate: -I -B -X utf8 with PYTHONDONTWRITEBYTECODE=1 passes')
    cases = [(SimpleNamespace(isolated=1, dont_write_bytecode=0, utf8_mode=1), good, ['-B']),
             (SimpleNamespace(isolated=0, dont_write_bytecode=1, utf8_mode=1), good, ['-I']),
             (SimpleNamespace(isolated=1, dont_write_bytecode=1, utf8_mode=0), good, ['-X utf8']),
             (flags, {'PATH': 'x'}, ['PYTHONDONTWRITEBYTECODE=1']),
             (flags, {**good, 'PYTHONDONTWRITEBYTECODE': '0'}, ['PYTHONDONTWRITEBYTECODE=1']),
             (flags, {**good, 'PYTHONPATH': 'x'}, ['no other PYTHON* variable']),
             (flags, {**good, 'pythonhome': 'x'}, ['no other PYTHON* variable'])]
    check(all(harness.interpreter_gate(case, environ) == expected for case, environ, expected in cases),
          'interpreter gate: each unmet condition is named (no -B, no -I, no -X utf8, PYTHONDONTWRITEBYTECODE '
          'missing or not 1, another PYTHON* variable in any case)')
    tree = ast.parse((HERE/'revision_harness.py').read_text(encoding='utf-8'))
    gate = first_import = None
    for position, node in enumerate(tree.body):
        if gate is None and isinstance(node, ast.If) and 'interpreter_gate' in ast.dump(node.test) and \
                '__main__' in ast.dump(node.test):
            gate = position
        if first_import is None and isinstance(node, ast.ImportFrom) and node.module in ('run_native_study', 'radaccord.evidence'):
            first_import = position
    check(gate is not None and first_import is not None and gate < first_import,
          'interpreter gate: run as a script, the harness checks the interpreter before its first repository import')
    base = clean_env()
    runs = [('another PYTHON* variable', ('-I', '-X', 'utf8', '-B'), {**base, 'PYTHONPATH': str(work)}),
            ('no PYTHONDONTWRITEBYTECODE', ('-I', '-X', 'utf8', '-B'),
             {key: value for key, value in base.items() if key != 'PYTHONDONTWRITEBYTECODE'}),
            ('no -I', ('-X', 'utf8', '-B'), base), ('no -X utf8', ('-I', '-B'), base)]
    for name, interpreter_flags, environment in runs:
        ok, output = refused(engine, work, 'interpreter_'+name.replace(' ', '_').replace('*', ''), plan_path, freeze_path,
                             flags=interpreter_flags, environment=environment)
        check(ok and 'InterpreterGate' in output, f'refused before any output and before any repository import: {name}')


def end_to_end(engine, scratch):
    work = Path(tempfile.mkdtemp(prefix=f'selftest_{engine}_', dir=scratch))
    plan_path, freeze_path = work/'plan.json', work/'freeze.json'
    plan_path.write_text(json.dumps(plan(), indent=2)+'\n', encoding='utf-8')
    placeholder = {'python': platform.python_version(), 'packages': {'numpy': 'x', 'SimpleITK': 'x'}}
    harness.create_freeze(plan_path, {name: {**placeholder, 'packages': {**placeholder['packages'], name: 'x'}}
                                      for name in harness.ENGINES}, freeze_path)
    script = str(HERE/'revision_harness.py')
    base = [sys.executable, '-I', '-X', 'utf8', '-B', script, '--engine', engine, '--plan', str(plan_path),
            '--freeze', str(freeze_path)]
    logs, vectors = work/'logs', work/'vectors'
    with public_output(engine, 'end_to_end') as public:
        process = run(base+['--output', str(public), '--private-log-dir', str(logs), '--vector-dir', str(vectors)], work)
        check(process.returncode == 0, f'controller finished with exit code 0 (got {process.returncode})')
        shutil.copytree(public, work/'public_copy')
    public = work/'public_copy'
    rows = [json.loads(line) for line in (public/'cases.jsonl').read_text(encoding='utf-8').splitlines() if line.strip()]
    metadata = json.loads((public/'run_metadata.json').read_text(encoding='utf-8'))
    summary = json.loads((public/'summary.json').read_text(encoding='utf-8'))
    check(len(rows) == 1, 'one planned slot, one ledger record')
    row = rows[0]
    check(row.get('completed') is True and row.get('native_values_unchanged') is True,
          'pair completed with exact output preservation')
    check(row.get('report', {}).get('status') in harness.STATES, f"pair state recorded ({row.get('report', {}).get('status')})")
    vectors_record = row.get('native_vectors', {})
    check(vectors_record.get('completed') is True and set(vectors_record.get('arms', {})) == {'A', 'B'},
          'both arms kept in the private vector file')
    check(all(arm['digest_equals_record'] is True for arm in vectors_record['arms'].values()),
          'stored values of both arms reproduce the ledger digests')
    data = (vectors/vectors_record['file']).read_bytes()
    check(hashlib.sha256(data).hexdigest() == vectors_record['sha256'], 'vector file SHA-256 equals the ledger value')
    check(row['revision_environment']['environment'] == harness.ENGINE_ENVIRONMENTS[engine]
          and row['revision_environment']['python'] == platform.python_version(), 'environment gate recorded')
    check(all(value['inside_repository'] for value in row['revision_imports'].values()),
          'radaccord and the frozen helpers imported from the repository')
    window = row['revision_worker_window']
    check(window['power_before']['available'] and 'ac_line' in window['power_after'],
          f"power state recorded (AC line {window['power_before'].get('ac_line')}, "
          f"scheme {window['power_before'].get('power_scheme', {}).get('name')}, "
          f"mode {window['power_before'].get('power_mode_overlay', {}).get('name')})")
    check('constructed_tasks' in row and len(row['constructed_tasks']) == 2, 'constructed tasks ran on the first slot')
    check(metadata['revision']['harness'] == 'scripts/revision_2026_12/revision_harness.py'
          and metadata['revision']['checker']['all_equal'] is True, 'run metadata records the harness and checker gate')
    check(metadata['revision']['frozen_helpers'] == {'files_checked': 3, 'all_equal': True,
                                                     'reference': metadata['revision']['frozen_helpers']['reference']}
          and set(harness.FROZEN_HELPERS) == {'scripts/run_operational_benchmark.py', 'scripts/run_native_study.py',
                                              'scripts/run_sampling_study.py'},
          'run metadata: the frozen scripts the harness imports or copies equal Appendix C.1')
    check(metadata['revision']['label'] == summary['revision']['label'] == harness.REVISION_LABEL
          == 'Revision-stage, post hoc relative to the original frozen evaluation.',
          'run metadata and summary carry the Section 0.2 label')
    check(metadata['revision']['options'] == {'label': 1, 'memory_cap_mib': None, 'e4_session': False,
                                              'perturbation': None, 'partner_map_sha256': None},
          'run metadata records that no Section 1.4 option was active')
    check(summary['revision']['native_vector_arms_reproducing_record_digest'] == 2, 'summary counts both arms')
    public_text = ''.join(path.read_text(encoding='utf-8') for path in public.iterdir())
    check(not PATH_PATTERN.search(public_text), 'public outputs contain no absolute path')

    outside = run(base+['--output', str(work/'outside'), '--private-log-dir', str(work/'logs_2')], work)
    check(outside.returncode == 2 and not (work/'outside').exists(),
          'refused: public output outside results/revision_2026_12/')
    with public_output(engine, 'refusal') as target:
        inside = run(base+['--output', str(target), '--private-log-dir',
                           str(harness.ROOT/'work'/f'_selftest_logs_{os.getpid()}')], work)
        check(inside.returncode == 2 and not (harness.ROOT/'work'/f'_selftest_logs_{os.getpid()}').exists()
              and not target.exists(), 'refused: private logs inside the repository')
    altered = work/'revision_freeze_altered.json'
    altered.write_bytes(harness.REVISION_FREEZE.read_bytes()+b' ')
    tampered = run(base+['--revision-freeze', str(altered), '--output', str(work/'never'),
                         '--private-log-dir', str(work/'logs_3')], work)
    check(tampered.returncode == 2 and not (work/'never').exists(), 'refused: altered revision freeze record')
    interpreter_checks(engine, work, plan_path, freeze_path)
    return work


# ---------------------------------------------------------------- 3: invariance against the frozen harness

def invariance(engine, scratch, state):
    work = Path(tempfile.mkdtemp(prefix=f'invariance_{engine}_', dir=scratch))
    frozen = frozen_module()
    check(frozen.ROOT == harness.ROOT, 'the frozen harness resolves the same repository root')
    ties, ties_paths = ties_source(work)
    ct, ct_paths = ct_source(work, 'synth_ct_a')
    manifest = write_manifest(work/'manifest.json', {'synth_ties': ties_paths, 'synth_ct_a': ct_paths})
    coverage = write_plan(work, engine, 'coverage', synthetic_plan([SOURCE_A, SOURCE_B, ties, ct], workflows=ALL_WORKFLOWS),
                          private_inputs=manifest, creator=frozen)
    reference = frozen_run(engine, work, 'frozen_coverage', *coverage, private_inputs=manifest)
    revised = revision_run(engine, work, 'revision_coverage', *coverage, private_inputs=manifest)
    label_one = revision_run(engine, work, 'revision_coverage_label_1', *coverage, '--label', 1, private_inputs=manifest,
                             vectors=False)
    check(len(reference.rows) == 12 and all(row.get('completed') and row.get('native_values_unchanged')
                                           for row in reference.rows)
          and sorted({row['workflow'] for row in reference.rows if row['modality'] == 'ct'}) == sorted(CT_WORKFLOWS),
          'frozen harness: 12 synthetic coverage slots (9 MR, 3 CT) completed with exact preservation')
    states = sorted({checkpoint['status'] for row in reference.rows for checkpoint in checkpoints(row).values()})
    pairs = sorted({row['report']['status'] for row in reference.rows})
    print(f'--  synthetic coverage slots: checkpoint states {states}, pair states {pairs}')
    result = difference(reference.rows, revised.rows)
    check(result is None, f"coverage: revision records equal the frozen harness records ({result or 'identical'})")
    result = difference(reference.rows, label_one.rows)
    check(result is None, f"coverage: --label 1 records equal the frozen harness records ({result or 'identical'})")
    added = {key for new, old in zip(revised.rows, reference.rows) for key in set(new)-set(old)}
    check(added == BASE_REVISION_FIELDS | {'native_vectors'}, f'no record field is added without an option ({sorted(added)})')
    added = {key for new, old in zip(label_one.rows, reference.rows) for key in set(new)-set(old)}
    check(added == BASE_REVISION_FIELDS, f'--label 1 adds no record field ({sorted(added)})')
    check(sum('constructed_tasks' in row for row in revised.rows) == 4, 'constructed tasks ran on the first slot of each source')
    check(label_one.metadata['revision']['options']['label'] == 1, 'run metadata records the label')

    timing = write_plan(work, engine, 'timing', synthetic_plan([SOURCE_A], 'timing', ('identity_mr',)), creator=frozen)
    reference_timing = frozen_run(engine, work, 'frozen_timing', *timing)
    revised_timing = revision_run(engine, work, 'revision_timing', *timing, vectors=False)
    check(len(reference_timing.rows) == 2 and sorted(row['order'] for row in reference_timing.rows) == ['AB', 'BA']
          and all(row.get('completed') and row.get('warmup_comparison', {}).get('native_values_unchanged')
                  for row in reference_timing.rows),
          'frozen harness: timing pairs AB and BA completed, warm-up and measured pairs preserved')
    result = difference(reference_timing.rows, revised_timing.rows)
    check(result is None, f"timing: revision records equal the frozen harness records ({result or 'identical'})")
    state.update(work=work, coverage=coverage, manifest=manifest, revised=revised, timing=timing,
                 revised_timing=revised_timing, ct_entry=ct, ct_paths=ct_paths)


# ---------------------------------------------------------------- 4: hook control and perturbations

def calls_in(record):
    return [(arm, call) for arm in 'AB' for call in record['arms'][arm]['calls']]


def brute_neighbours(roi, inside):
    """Brute force: the 6-neighbours of ROI voxels that are outside the region inside(index), as a set."""
    found = set()
    for index in np.argwhere(roi):
        for axis in range(3):
            for step in (-1, 1):
                neighbour = index.copy(); neighbour[axis] += step
                if not inside(neighbour):
                    found.add(tuple(int(value) for value in neighbour))
    return found


def expected_edge_counts(engine, roi):
    """Independent P1b and P4 grid-edge counts and the grid size (x, y, z) of the identity feature input.

    PyRadiomics: the ROI bounding box (cropToTumorMask, padDistance 0); MIRP: the full source grid.
    """
    points = np.argwhere(roi)
    if engine == 'pyradiomics':
        lower, upper = points.min(axis=0), points.max(axis=0)
    else:
        lower, upper = np.zeros(3, dtype=int), np.asarray(roi.shape)-1
    inside = lambda index: bool(np.all(index >= lower) and np.all(index <= upper))  # noqa: E731
    return {'roi_voxels_shifted_off_grid': int(sum(point[2] == upper[2] for point in points)),
            'dilation_voxels_off_grid': len(brute_neighbours(roi, inside)),
            'grid_size_xyz': [int(value) for value in (upper-lower+1)[::-1]]}


def source_roi(state, input_id):
    import SimpleITK as sitk
    if input_id == SOURCE_A['id']:
        return sitk.GetArrayFromImage(harness.pair_synthetic(SOURCE_A['seed'])[1]) == 1
    return sitk.GetArrayFromImage(sitk.ReadImage(state['ct_paths']['mask'])) == 1


def hooks(engine, scratch, state):
    if 'revised' not in state:
        invariance(engine, scratch, state)
    work, coverage, revised = state['work'], state['coverage'], state['revised']
    control = revision_run(engine, work, 'p0', *coverage, '--perturbation', 'P0', private_inputs=state['manifest'])
    result = difference(revised.rows, control.rows)
    check(result is None, f"P0: records equal the records without hooks, MR and CT ({result or 'identical'})")
    check(all(new['native_vectors']['sha256'] == old['native_vectors']['sha256']
              for new, old in zip(control.rows, revised.rows)),
          'P0: stored native outputs of both arms are byte-identical to those without hooks')
    points = ['internal_shape_crop', 'feature_input'] if engine == 'pyradiomics' else ['feature_input']
    for row in control.rows:
        record = row['revision_perturbation']
        arms = record['arms']
        if not (record['id'] == 'P0' and record['constructible'] and record['active'] is False
                and record['hook_failure'] is None
                and all([call['point'] for call in arms[arm]['calls']] == points for arm in 'AB')
                and arms['A']['calls'] == arms['B']['calls']
                and all(call['image_elements_changed'] == 0 and call['mask_elements_changed'] == 0
                        and not call['geometry_fields_changed'] for _, call in calls_in(record))):
            check(False, f"P0 record of slot {row['slot']}: {record}")
    check(True, f'P0: every arm passed through the hooks at {points}, all inactive with zero counts')
    check(control.metadata['revision']['options']['perturbation'] == 'P0'
          and control.metadata['revision']['options']['feature_input_grid'] == harness.FEATURE_INPUT_GRIDS[engine]
          and control.summary['revision']['perturbation_slots']['active'] == 0
          and control.summary['revision']['perturbation_slots']['hook_failed'] == 0,
          'P0: run metadata (definition and feature-input grid) and summary')

    plan_path, freeze_path = write_plan(work, engine, 'perturbation',
                                        synthetic_plan([SOURCE_A, state['ct_entry']], workflows=ALL_WORKFLOWS),
                                        private_inputs=state['manifest'])
    reference = control.by_cell()
    rois = {input_id: source_roi(state, input_id) for input_id in (SOURCE_A['id'], state['ct_entry']['id'])}
    identifiers = ['P1a', 'P1b', 'P2', 'P3', 'P4', 'P6']+(['P7'] if engine == 'pyradiomics' else [])
    for identifier in identifiers:
        result = revision_run(engine, work, identifier.lower(), plan_path, freeze_path, '--perturbation', identifier,
                              private_inputs=state['manifest'])
        check(len(result.rows) == 6, f'{identifier}: 6 slots (one MR and one CT source, three workflows each)')
        for row in result.rows:
            cell = f"{identifier} {row['input_id']} {row['workflow']}"
            base = reference[(row['input_id'], row['workflow'])]
            record = row['revision_perturbation']
            check(row.get('completed') is True and row.get('native_values_unchanged') is True
                  and row['baseline_values'] == row['observed_values'],
                  f'{cell}: pair completed; preservation compared within the pair and exact')
            pairs = calls_in(record)
            expected_point = 'internal_shape_crop' if identifier == 'P7' else 'feature_input'
            check(record['active'] and all(record['arms'][arm]['active'] for arm in 'AB')
                  and [arm for arm, _ in pairs] == ['A', 'B'] and all(call['point'] == expected_point for _, call in pairs)
                  and record['arms']['A']['calls'] == record['arms']['B']['calls'],
                  f'{cell}: active in both arms at {expected_point}, identical counts in both arms')
            call = pairs[0][1]
            expectation = perturbation_counts(identifier, engine, call)
            check(expectation is None, f'{cell}: activity counts {summary_of(call)} ({expectation or "as defined"})')
            if identifier in ('P1b', 'P4') and row['workflow'].startswith('identity'):
                expected = expected_edge_counts(engine, rois[row['input_id']])
                key = 'roi_voxels_shifted_off_grid' if identifier == 'P1b' else 'dilation_voxels_off_grid'
                check(call[key] == expected[key] and call['grid_size_xyz'] == expected['grid_size_xyz'],
                      f"{cell}: feature-input grid {call['grid_size_xyz']} "
                      f"({'ROI bounding box' if engine == 'pyradiomics' else 'full grid'}) and {key} {call[key]} equal "
                      f'independent counts')
            states, base_states = checkpoints(row), checkpoints(base)
            state_name = FEATURE_INPUT[engine]
            status = states[state_name]['status']
            check(status in harness.STATES, f'{cell}: audited feature-input checkpoint recorded ({status}; '
                                            f"P0 {base_states[state_name]['status']})")
            if identifier == 'P7':
                check(states[state_name] == base_states[state_name],
                      f'{cell}: feature-input checkpoint equals P0 (the shape crop is not observed)')
            elif row['workflow'].startswith('identity'):
                check(base_states[state_name]['status'] == 'satisfied' and status == 'violated',
                      f'{cell}: decidable feature-input checkpoint satisfied under P0 and violated under {identifier}')
            for name in UNAFFECTED[engine]:
                check(states[name] == base_states[name], f'{cell}: {name} checkpoint equals P0 (status {states[name]["status"]})')
            impact = feature_impact(identifier, engine, result.features(row), control.features(base))
            check(impact is None, f'{cell}: feature impact where the injection point puts it ({impact or "as expected"})')


def summary_of(call):
    return {key: call[key] for key in ('image_elements_changed', 'mask_elements_changed', 'roi_voxels_before',
                                       'roi_voxels_after', 'geometry_fields_changed', 'roi_voxels_shifted_off_grid',
                                       'dilation_voxels_off_grid') if key in call}


def perturbation_counts(identifier, engine, call):
    """None if the activity counts match the definition of the perturbation, else a description."""
    voxels = int(np.prod(call['grid_size_xyz']))
    roi_before, roi_after = call['roi_voxels_before'], call['roi_voxels_after']
    changed_image, changed_mask, fields = call['image_elements_changed'], call['mask_elements_changed'], \
        call['geometry_fields_changed']
    masks = ['mask'] if engine == 'pyradiomics' else list(harness.MIRP_MASK_COMPONENTS)
    edge = set(call) & {'roi_voxels_shifted_off_grid', 'dilation_voxels_off_grid'}
    if identifier in ('P1a', 'P6'):
        name = 'origin' if identifier == 'P1a' else 'spacing'
        ok = changed_image == 0 and changed_mask == 0 and fields == [f'{role}.{name}' for role in ['image']+masks] \
            and not edge
    elif identifier == 'P2':
        ok = changed_image == voxels and changed_mask == 0 and not fields and not edge
    elif identifier in ('P3', 'P7'):
        ok = changed_image == 0 and not fields and 0 < changed_mask == roi_before-roi_after and not edge
    elif identifier == 'P4':
        lost = call.get('dilation_voxels_off_grid')
        ok = changed_image == 0 and not fields and 0 < changed_mask == roi_after-roi_before and \
            edge == {'dilation_voxels_off_grid'} and (lost > 0 if engine == 'pyradiomics' else lost >= 0)
    elif identifier == 'P1b':
        lost = call.get('roi_voxels_shifted_off_grid')
        ok = changed_image == 0 and not fields and changed_mask > 0 and edge == {'roi_voxels_shifted_off_grid'} and \
            roi_after == roi_before-lost and (lost > 0 if engine == 'pyradiomics' else lost >= 0)
    else:
        ok = False
    if engine == 'mirp' and identifier in ('P1b', 'P3', 'P4'):
        ok = ok and len(set(call['mask_component_elements_changed'].values())) == 1
    return None if ok else 'unexpected counts'


def feature_impact(identifier, engine, perturbed, control):
    """None if the stored features change where the perturbation acts, else a description."""
    if engine == 'pyradiomics':
        shape = {key for key in control if '_shape_' in key}
        other = set(control)-shape
        changed = {key for key in control if not np.array_equal(np.asarray(control[key], dtype=float),
                                                                 np.asarray(perturbed[key], dtype=float), equal_nan=True)}
        if identifier == 'P1a':
            return None if not changed else f'{len(changed)} features changed under a geometry-only shift'
        if identifier == 'P7':
            return None if changed and changed <= shape and \
                perturbed['original_shape_VoxelVolume'] < control['original_shape_VoxelVolume'] else \
                f'changed {sorted(changed)[:5]}'
        if changed & shape:
            return f'shape features changed although the shape crop was not perturbed: {sorted(changed & shape)[:5]}'
        if identifier == 'P2':
            delta = perturbed['original_firstorder_Mean']-control['original_firstorder_Mean']
            return None if abs(delta-2.) < 1e-6 else f'mean changed by {delta}'
        if identifier in ('P1b', 'P3', 'P4'):
            return None if changed & other else 'no feature changed'
        print(f'--  {identifier}: {len(changed)} of {len(control)} PyRadiomics features changed')
        return None
    columns = [key for key in control if key.startswith(('morph_', 'loc_', 'stat_', 'ivh_', 'ih_', 'cm_', 'rlm_',
                                                         'szm_', 'dzm_', 'ngt_', 'ngl_'))]
    changed = {key for key in columns if not np.array_equal(np.asarray(control[key], dtype=float),
                                                            np.asarray(perturbed[key], dtype=float), equal_nan=True)}
    if identifier == 'P2':
        delta = perturbed['stat_mean']-control['stat_mean']
        return None if abs(delta-2.) < 1e-6 else f'stat_mean changed by {delta}'
    if identifier == 'P3':
        return None if perturbed['morph_volume'] < control['morph_volume'] else 'morph_volume did not decrease'
    if identifier == 'P4':
        return None if perturbed['morph_volume'] > control['morph_volume'] else 'morph_volume did not increase'
    if identifier == 'P6':
        return None if perturbed['morph_volume'] != control['morph_volume'] else 'morph_volume unchanged'
    if identifier == 'P1b':
        return None if changed else 'no feature changed'
    print(f'--  {identifier}: {len(changed)} of {len(columns)} MIRP feature columns changed')
    return None


# ---------------------------------------------------------------- 5: partner placement and P5

def brute_erosion(roi):
    result = np.zeros_like(roi)
    for index in np.argwhere(roi):
        keep = True
        for axis in range(3):
            for step in (-1, 1):
                neighbour = index.copy(); neighbour[axis] += step
                if not (0 <= neighbour[axis] < roi.shape[axis]) or not roi[tuple(neighbour)]:
                    keep = False
        result[tuple(index)] = keep
    return result


def brute_dilation(roi):
    result = roi.copy()
    for index in np.argwhere(roi):
        for axis in range(3):
            for step in (-1, 1):
                neighbour = index.copy(); neighbour[axis] += step
                if 0 <= neighbour[axis] < roi.shape[axis]:
                    result[tuple(neighbour)] = True
    return result


def placement_checks():
    rng = np.random.default_rng(20261202)
    for trial in range(5):
        roi = rng.random((7, 9, 8)) < 0.55
        inside = lambda index, shape=roi.shape: bool(np.all(index >= 0) and np.all(index < np.asarray(shape)))  # noqa: E731
        check(np.array_equal(harness.eroded_roi(roi), brute_erosion(roi))
              and np.array_equal(harness.dilated_roi(roi), brute_dilation(roi))
              and harness.dilation_voxels_off_grid(roi) == len(brute_neighbours(roi, inside))
              and harness.roi_voxels_shifted_off_grid(roi) == int(roi[:, :, -1].sum()),
              f'ROI operations: erosion, dilation and the grid-edge counts equal the brute-force definitions '
              f'(random case {trial})')
    roi = np.zeros((4, 5, 6), dtype=bool); roi[1:3, 1:4, 2:6] = True
    moved = harness.shifted_roi(roi, harness.X_AXIS, 1)
    expected = np.zeros_like(roi); expected[1:3, 1:4, 3:6] = True
    check(np.array_equal(moved, expected) and moved.sum() == roi.sum()-6 and harness.roi_voxels_shifted_off_grid(roi) == 6,
          'P1b: one voxel towards higher x, the slab moved past the grid edge is dropped and counted')
    full = np.ones((3, 3, 3), dtype=bool)
    check(harness.eroded_roi(full).sum() == 1 and harness.dilated_roi(full).sum() == 27
          and harness.dilation_voxels_off_grid(full) == 54,
          'erosion counts voxels outside the grid as background; dilation is clipped to the grid and the 54 '
          'voxels outside it are counted')

    partner = np.zeros((10, 10, 10), dtype=bool); partner[2:5, 2:5, 2:5] = True
    current = np.zeros((12, 12, 12), dtype=bool); current[4:9, 5:8, 3:10] = True
    placed, details = harness.placed_partner_roi(partner, current)
    expected = np.zeros_like(current); expected[5:8, 5:8, 5:8] = True
    check(np.array_equal(placed, expected) and details['offset_xyz'] == [3, 3, 3] and details['placed_roi_voxels'] == 27
          and details['partner_voxels_cropped'] == 0, 'P5: bounding-box centres aligned in index space')
    partner = np.zeros((4, 4, 4), dtype=bool); partner[0:2, 0, 0] = True
    current = np.zeros((4, 4, 4), dtype=bool); current[0, 0, 0] = True
    placed, details = harness.placed_partner_roi(partner, current)
    check(details['offset_xyz'] == [0, 0, -1] and placed.sum() == 1 and placed[0, 0, 0]
          and details['partner_voxels_cropped'] == 1,
          'P5: a half-voxel centre difference is rounded down; the voxel placed outside is cropped and counted')
    partner = np.ones((9, 9, 9), dtype=bool)
    current = np.zeros((5, 5, 5), dtype=bool); current[2, 2, 2] = True
    placed, details = harness.placed_partner_roi(partner, current)
    check(placed.all() and details['partner_roi_voxels'] == 729 and details['placed_roi_voxels'] == 125
          and details['partner_voxels_cropped'] == 604, 'P5: a partner larger than the grid is cropped to the grid')
    partner = np.zeros((3, 3, 3), dtype=bool); partner[1, 1, 1] = True
    current = np.zeros((6, 6, 6), dtype=bool); current[0:5, 0:5, 0:5] = True
    placed, _ = harness.placed_partner_roi(partner, current)
    check(placed.sum() == 1 and placed[2, 2, 2], 'P5: grid voxels the partner does not cover are background')
    shell = np.zeros((13, 13, 13), dtype=bool); shell[1:12, 1:12, 1:12] = True; shell[2:11, 2:11, 2:11] = False
    small = np.zeros((9, 9, 9), dtype=bool); small[3:6, 3:6, 3:6] = True
    placed, details = harness.placed_partner_roi(shell, small)
    check(not placed.any() and details['partner_roi_voxels'] == 602 and details['placed_roi_voxels'] == 0,
          'P5: a hollow partner centred on a small grid gives an empty placed ROI')
    for trial in range(5):
        partner = rng.random((6, 8, 7)) < 0.3
        current = np.zeros((9, 5, 10), dtype=bool); current[rng.integers(0, 9), rng.integers(0, 5), rng.integers(0, 10)] = True
        current[rng.integers(0, 9), rng.integers(0, 5), rng.integers(0, 10)] = True
        placed, details = harness.placed_partner_roi(partner, current)
        points, centre = np.argwhere(partner), np.argwhere(current)
        offset = np.floor(((centre.min(0)+centre.max(0))-(points.min(0)+points.max(0)))/2).astype(int)
        expected = np.zeros_like(current)
        for point in points+offset:
            if np.all(point >= 0) and np.all(point < current.shape):
                expected[tuple(point)] = True
        check(np.array_equal(placed, expected) and details['offset_xyz'] == offset[::-1].tolist()
              and details['partner_voxels_cropped'] == len(points)-int(expected.sum()),
              f'P5: placement equals the element-wise definition (random case {trial})')


def resampled_spacing(workflow, source_spacing):
    if workflow.startswith('linear_1p5'):
        return [1.5, 1.5, 1.5]
    if workflow.startswith('cubic_2'):
        return [2.0, 2.0, 2.0]
    return [float(value) for value in source_spacing]


def partner(engine, scratch, state):
    import SimpleITK as sitk
    placement_checks()
    work = Path(tempfile.mkdtemp(prefix=f'partner_{engine}_', dir=scratch))
    inputs, manifest = {}, {}
    for name, seed in (('synth_a', 111), ('synth_b', 222)):
        inputs[name], manifest[name] = write_pair(work/'inputs', name, *harness.pair_synthetic(seed))
    for name in CT_SOURCES:
        inputs[name], manifest[name] = ct_source(work, name)
    rng = np.random.default_rng(5)
    cube = np.zeros((9, 9, 9), dtype=bool); cube[3:6, 3:6, 3:6] = True
    shell = np.zeros((13, 13, 13), dtype=bool); shell[1:12, 1:12, 1:12] = True; shell[2:11, 2:11, 2:11] = False
    for name, roi in (('synth_c', cube), ('synth_d', shell)):
        inputs[name], manifest[name] = write_pair(work/'inputs', name, *axis_aligned(100.+rng.normal(0, 5, roi.shape), roi))
    manifest_path = write_manifest(work/'manifest.json', manifest)
    spacings = {name: list(sitk.ReadImage(manifest[name]['mask']).GetSpacing()) for name in manifest}
    sizes = {name: int(np.count_nonzero(sitk.GetArrayFromImage(sitk.ReadImage(manifest[name]['mask'])) == 1))
             for name in manifest}

    # P5 in the identity and both resampled workflows, MR and CT partners of different spacing.
    names = ('synth_a', 'synth_b', 'synth_ct_a', 'synth_ct_b')
    partners = {'synth_a': 'synth_b', 'synth_b': 'synth_a', 'synth_ct_a': 'synth_ct_b', 'synth_ct_b': 'synth_ct_a'}
    partner_path = write_manifest(work/'partners.json', partners)
    p5_plan = write_plan(work, engine, 'p5', synthetic_plan([inputs[name] for name in names], workflows=ALL_WORKFLOWS),
                         private_inputs=manifest_path)
    result = revision_run(engine, work, 'p5', *p5_plan, '--perturbation', 'P5', '--partner-map', partner_path,
                          private_inputs=manifest_path, vectors=False)
    check(len(result.rows) == 12, 'P5: 12 slots (2 MR and 2 CT sources, three workflows each)')
    for row in result.rows:
        name, other = row['input_id'], partners[row['input_id']]
        record = row['revision_perturbation']
        placements = [call['placement'] for _, call in calls_in(record)]
        placement = placements[0] if placements else {}
        current = resampled_spacing(row['workflow'], spacings[name])
        cell = f"P5 {name} {row['workflow']}"
        check(row.get('completed') is True and row.get('native_values_unchanged') is True
              and record['partner_input_id'] == other and record['constructible'] and record['active']
              and all(record['arms'][arm]['active'] for arm in 'AB') and len(placements) == 2
              and placements[0] == placements[1] and placement['partner_roi_voxels'] == sizes[other]
              and 0 < placement['placed_roi_voxels'] <= sizes[other]
              and placement['partner_voxels_cropped'] == sizes[other]-placement['placed_roi_voxels'],
              f"{cell}: partner {other} placed identically in both arms ({placement.get('placed_roi_voxels')} of "
              f"{sizes[other]} voxels, {placement.get('partner_voxels_cropped')} cropped), active, pair preserved")
        check(np.allclose(placement['partner_spacing_xyz'], spacings[other], rtol=0, atol=1e-9)
              and np.allclose(placement['current_spacing_xyz'], current, rtol=0, atol=1e-6)
              and np.allclose(placement['physical_extent_scale_xyz'],
                              np.asarray(placement['current_spacing_xyz'])/np.asarray(placement['partner_spacing_xyz']),
                              rtol=1e-12, atol=0),
              f"{cell}: spacings recorded (partner {[round(value, 4) for value in placement['partner_spacing_xyz']]}, "
              f"current {[round(value, 4) for value in placement['current_spacing_xyz']]}, physical extent x "
              f"{[round(value, 3) for value in placement['physical_extent_scale_xyz']]})")
        if row['workflow'].startswith('identity'):
            check(checkpoints(row)[FEATURE_INPUT[engine]]['status'] == 'violated',
                  f'{cell}: decidable feature-input checkpoint violated')
    check(result.metadata['revision']['options']['partner_map_sha256'] == harness.digest(partner_path)
          and result.summary['revision']['perturbation_slots']['active'] == 12,
          'P5: partner-map SHA-256 in the run metadata; 12 active slots')

    # A worker reads the partner map only with the controller's SHA-256 and refuses another map.
    worker = [sys.executable, '-I', '-X', 'utf8', '-B', str(HERE/'revision_harness.py'), '--engine', engine,
              '--plan', str(p5_plan[0]), '--freeze', str(p5_plan[1]), '--private-inputs', str(manifest_path),
              '--worker-slot', '0', '--perturbation', 'P5', '--partner-map', str(partner_path)]
    good = run(worker+['--worker-result', str(work/'worker_good.json'), '--partner-map-sha256',
                       harness.digest(partner_path)], work)
    wrong = run(worker+['--worker-result', str(work/'worker_wrong.json'), '--partner-map-sha256', '0'*64], work)
    missing = run(worker+['--worker-result', str(work/'worker_missing.json')], work)
    check(good.returncode == 0 and (work/'worker_good.json').is_file()
          and json.loads((work/'worker_good.json').read_text(encoding='utf-8'))['revision_perturbation']['partner_input_id']
          == partners[result.rows[0]['input_id']],
          'P5 worker: runs with the partner map whose SHA-256 its controller recorded')
    check(wrong.returncode == 2 and not (work/'worker_wrong.json').exists()
          and missing.returncode == 2 and not (work/'worker_missing.json').exists(),
          'P5 worker: refuses a partner map whose SHA-256 differs, and a partner map without the recorded SHA-256')

    # not_constructible: an empty placed ROI, and no partner.
    small = {'synth_c': 'synth_d', 'synth_d': None}
    small_path = write_manifest(work/'partners_small.json', small)
    small_plan = write_plan(work, engine, 'p5_small', synthetic_plan([inputs['synth_c'], inputs['synth_d']],
                                                                     workflows=('identity_mr',)),
                            private_inputs=manifest_path)
    result = revision_run(engine, work, 'p5_small', *small_plan, '--perturbation', 'P5', '--partner-map', small_path,
                          private_inputs=manifest_path, vectors=False)
    rows = {row['input_id']: row for row in result.rows}
    row, record = rows['synth_c'], rows['synth_c']['revision_perturbation']
    check(row.get('completed') is False and row.get('reason_code') == 'not_constructible'
          and 'report' not in row and 'extractions' not in row and 'constructed_tasks' not in row
          and record['not_constructible']['reason'] == 'empty_placed_roi'
          and record['not_constructible']['partner_roi_voxels'] == 602
          and record['not_constructible']['placed_roi_voxels'] == 0 and len(calls_in(record)) == 1,
          'P5 synth_c: empty placed ROI recorded as not_constructible; no pair was recorded and the second '
          'arm was never started')
    row, record = rows['synth_d'], rows['synth_d']['revision_perturbation']
    check(row.get('reason_code') == 'not_constructible' and record['not_constructible'] == {'reason': 'no_partner'}
          and record['partner_input_id'] is None and not calls_in(record) and 'report' not in row,
          'P5 synth_d: no partner, not_constructible before any extraction')
    check(result.summary['revision']['perturbation_slots']['not_constructible'] == 2, 'P5: summary counts')
    # A partner whose mask fails its hash check makes the slot fail; it is not a not_constructible slot.
    tampered = dict(manifest)
    copy = work/'inputs'/'synth_d_mask_altered.nii.gz'
    shell_altered = shell.copy(); shell_altered[6, 6, 1] = False
    sitk.WriteImage(axis_aligned(np.zeros(shell.shape), shell_altered)[1], str(copy))
    tampered['synth_d'] = {**manifest['synth_d'], 'mask': str(copy)}
    tampered_manifest = write_manifest(work/'manifest_altered.json', tampered)
    plan_path, freeze_path = write_plan(work, engine, 'p5_altered', synthetic_plan([inputs['synth_c'], inputs['synth_d']],
                                                                                   workflows=('identity_mr',)),
                                        private_inputs=tampered_manifest)
    result = revision_run(engine, work, 'p5_altered', plan_path, freeze_path, '--perturbation', 'P5', '--partner-map',
                          small_path, private_inputs=tampered_manifest, vectors=False)
    row = result.by_cell()[('synth_c', 'identity_mr')]
    check(row.get('reason_code') == 'benchmark_worker_failed' and row.get('exception_type') == 'ValueError'
          and row['revision_perturbation']['constructible'] is True and not calls_in(row['revision_perturbation']),
          'P5: a partner mask that fails its hash check fails the slot before extraction')


# ---------------------------------------------------------------- 6: failures under perturbations

HOOK_FAILURE_WORKER = '''"""Self-test worker: the revision harness with a synthetic defect in its perturbation code (private file)."""
import sys
sys.path.insert(0, {here!r})
import revision_harness as harness


class BrokenPerturbation(harness.Perturbation):
    def roi_values(self, roi):
        raise AttributeError('synthetic defect of the perturbation code')


harness.Perturbation = BrokenPerturbation
harness.main(sys.argv[1:])
'''


def failures(engine, scratch, state):
    import SimpleITK as sitk
    work = Path(tempfile.mkdtemp(prefix=f'failures_{engine}_', dir=scratch))
    # P2 on an 8-bit image at its maximum: the offset cannot be held in the storage type.
    values = np.full((10, 16, 16), 255, dtype=np.uint8); values[2:8, 4:12, 4:12] = 254
    roi = np.zeros(values.shape, dtype=bool); roi[3:7, 5:11, 5:11] = True
    entry, paths = write_pair(work/'inputs', 'synth_uint8', *axis_aligned(values, roi))
    manifest = write_manifest(work/'manifest.json', {'synth_uint8': paths})
    plan_path, freeze_path = write_plan(work, engine, 'uint8', synthetic_plan([entry], workflows=('identity_mr',)),
                                        private_inputs=manifest)
    result = revision_run(engine, work, 'p2_uint8', plan_path, freeze_path, '--perturbation', 'P2',
                          private_inputs=manifest, vectors=False)
    row = result.rows[0]
    record = row['revision_perturbation']
    check(row.get('completed') is False and row.get('reason_code') == 'not_constructible'
          and record['not_constructible']['reason'] == 'offset_not_representable'
          and record['not_constructible']['storage_type'] == '|u1' and record['hook_failure'] is None
          and 'extractions' not in row and len(calls_in(record)) == 1
          and calls_in(record)[0][1].get('not_constructible') == 'offset_not_representable'
          and result.summary['revision']['perturbation_slots']['not_constructible'] == 1,
          f"P2 on an 8-bit image at 255: not_constructible (offset_not_representable, arm "
          f"{record['not_constructible'].get('arm')}), not a native failure")
    # An exception raised by the perturbation code: perturbation_hook_failed, never native_arm_failed. A real
    # worker process (revision gates included) runs the harness with a synthetic defect in its perturbation code.
    single = synthetic_plan([SOURCE_A], workflows=('identity_mr',))
    plan_path, freeze_path = write_plan(work, engine, 'hook_failure', single)
    slot = harness.planned_slots(single, engine)[0]
    wrapper, target = work/'hook_failure_worker.py', work/'hook_failure.json'
    wrapper.write_text(HOOK_FAILURE_WORKER.format(here=str(HERE)), encoding='utf-8')
    process = run([sys.executable, '-I', '-X', 'utf8', '-B', str(wrapper), '--engine', engine, '--plan', str(plan_path),
                   '--freeze', str(freeze_path), '--worker-slot', '0', '--worker-result', str(target),
                   '--perturbation', 'P3'], work)
    row = json.loads(target.read_text(encoding='utf-8')) if target.is_file() else {}
    record = row.get('revision_perturbation', {})
    check(process.returncode == 0 and row.get('completed') is False and row.get('reason_code') == 'perturbation_hook_failed'
          and row.get('exception_type') == 'AttributeError' and 'extractions' not in row
          and record.get('hook_failure') == {'arm': slot['order'][0], 'point': 'feature_input',
                                             'exception_type': 'AttributeError'}
          and record.get('constructible') is True and 'synthetic defect' in process.stderr,
          f"perturbation code that raises: perturbation_hook_failed in arm {slot['order'][0]}, traceback in the worker's "
          f'private log, never recorded as a native failure')
    native_failure(engine, work)


def native_failure(engine, work):
    """P3 on a one-voxel-thick ROI empties the ROI at the feature input; a native failure must be
    recorded in both arms and the slot must stay in the ledger."""
    plate = np.zeros((12, 20, 20), dtype=bool)
    plate[6, 5:15, 5:15] = True
    rng = np.random.default_rng(11)
    entry, paths = write_pair(work/'inputs', 'synth_plate', *axis_aligned(100.+rng.normal(0, 5, plate.shape), plate))
    manifest = write_manifest(work/'plate_manifest.json', {'synth_plate': paths})
    plan_path, freeze_path = write_plan(work, engine, 'plate', synthetic_plan([entry], workflows=('identity_mr',)),
                                        private_inputs=manifest)
    result = revision_run(engine, work, 'p3_plate', plan_path, freeze_path, '--perturbation', 'P3',
                          private_inputs=manifest, vectors=False)
    row = result.rows[0]
    record, arms = row['revision_perturbation'], row.get('extractions', {})
    pairs = calls_in(record)
    check(len(result.rows) == 1 and record['active'] and len(pairs) == 2 and record['hook_failure'] is None
          and all(call['roi_voxels_before'] == 100 and call['roi_voxels_after'] == 0 for _, call in pairs),
          'P3 on a one-voxel-thick ROI: both arms reached the injection point and the eroded ROI is empty')
    if row.get('completed') is False:
        check(set(arms) == {'A', 'B'} and all(arms[arm].get('completed') is False
                                              and arms[arm].get('reason_code') == 'native_arm_failed' for arm in 'AB')
              and row.get('reason_code') == 'coverage_pair_incomplete' and 'constructed_tasks' in row,
              f"P3 on a one-voxel-thick ROI: the native failure is recorded in both arms "
              f"({arms['A'].get('exception_type')}, {arms['B'].get('exception_type')}); the slot stays in the ledger")
    else:
        check(row.get('native_values_unchanged') is True and set(arms) == {'A', 'B'},
              'P3 on a one-voxel-thick ROI: the engine computed features on the empty ROI in both arms; '
              'the pair is recorded and preserved')


# ---------------------------------------------------------------- 7: memory watchdog

class TrackingWatchdog(harness.MemoryWatchdog):
    """Records every verified member, so that the test can confirm they were all terminated."""

    def __init__(self, cap_mib):
        super().__init__(cap_mib)
        self.seen = set()

    def discover(self, root, known):
        new, listed, rejected = super().discover(root, known)
        self.seen.update(new)
        return new, listed, rejected


class InjectingWatchdog(TrackingWatchdog):
    """Presents foreign processes as children of the worker and of its child interpreter, as a snapshot would
    after Windows had handed the identifier of their dead parent to a worker process."""

    def __init__(self, cap_mib, older, sleep_command):
        super().__init__(cap_mib)
        self.older, self.sleep_command, self.newer, self.foreign = older, sleep_command, None, set()

    def snapshot(self):
        if self.newer is None:
            self.newer = subprocess.Popen(self.sleep_command)  # created after the worker, by this process
        pairs = super().snapshot()
        if pairs is None:
            return None
        roots = {pid for pid, _ in pairs if pid in self.seen}
        foreign = {self.older.pid, self.newer.pid}
        foreign |= {pid for pid, parent in pairs if parent in foreign}
        self.foreign |= foreign
        return pairs+[(pid, root) for pid in sorted(foreign) for root in sorted(roots)]


def memory(engine, scratch, state):
    work = Path(tempfile.mkdtemp(prefix=f'memory_{engine}_', dir=scratch))
    script = work/'allocate.py'
    script.write_text('import sys, time\ntime.sleep(float(sys.argv[3]))\n'
                      'block = bytearray(b"\\x01")*(int(sys.argv[1])*2**20)\ntime.sleep(float(sys.argv[2]))\n',
                      encoding='utf-8')
    command = [sys.executable, '-I', '-B', '-X', 'utf8', str(script)]
    sleep_command = [sys.executable, '-I', '-B', '-X', 'utf8', '-c', 'import time; time.sleep(120)']
    with clean_environment(), (work/'allocate_1.log').open('wb') as log:
        watchdog = TrackingWatchdog(100)
        process = watchdog.run(command+['300', '60', '0'], log, 120)
    record = watchdog.record
    check(record['terminated'] and record['cap_exceeded'] and record['cap_check'] == 'sample_during_run'
          and record['peak_working_set_bytes'] > 100*2**20 and process.returncode != 0
          and record['max_processes'] >= 2 and not any(alive(pid) for pid in watchdog.seen),
          f"test-only worker above a 100 MiB cap terminated with its process tree ({record['max_processes']} processes, "
          f"peak {record['peak_working_set_bytes']/2**20:.0f} MiB)")
    with clean_environment(), (work/'allocate_2.log').open('wb') as log:
        watchdog = TrackingWatchdog(4096)
        process = watchdog.run(command+['200', '1.5', '0'], log, 120)
    record = watchdog.record
    # The child's final peak is read either in the sample after it exited or in the final sample after the
    # launcher exited, whichever comes first.
    check(not record['terminated'] and not record['cap_exceeded'] and process.returncode == 0
          and record['peak_working_set_bytes'] > 200*2**20 and record['final_sample_bytes'] is not None
          and record['incomplete_samples'] == 0 and record['query_failures'] == 0,
          f"test-only worker below the cap completes; the child interpreter is measured, every sample complete "
          f"(peak {record['peak_working_set_bytes']/2**20:.0f} MiB)")
    with clean_environment(), (work/'allocate_3.log').open('wb') as log:
        watchdog = TrackingWatchdog(4096)
        try:
            watchdog.run(command+['10', '60', '0'], log, 2)
            timed_out = False
        except subprocess.TimeoutExpired:
            timed_out = True
    check(timed_out and not watchdog.record['terminated'] and not any(alive(pid) for pid in watchdog.seen),
          'the watchdog keeps the per-worker timeout and terminates the process tree')
    found = []
    for trial in range(3):
        with clean_environment(), (work/f'spike_{trial}.log').open('wb') as log:
            watchdog = TrackingWatchdog(100)
            watchdog.run(command+['300', '0', '1.0'], log, 60)
        found.append(watchdog.record['cap_check'])
    check(all(value in ('sample_during_run', 'final_sample_after_exit') for value in found),
          f'an excursion above the cap just before the worker exits is recorded in every trial ({found})')
    with clean_environment(), (work/'injected.log').open('wb') as log:
        older = subprocess.Popen(sleep_command)
        time.sleep(1.0)
        watchdog = InjectingWatchdog(100, older, sleep_command)
        process = watchdog.run(command+['300', '60', '3'], log, 120)
    foreign = sorted(watchdog.foreign)
    survived = [alive(pid) for pid in foreign]
    for value in (older, watchdog.newer):
        harness.MemoryWatchdog(4096).terminate(value)
    record = watchdog.record
    check(record['terminated'] and record['max_processes'] == 2 and record['rejected_candidates'] >= 2
          and len(foreign) >= 2 and all(survived) and not set(foreign) & watchdog.seen
          and not any(alive(pid) for pid in watchdog.seen),
          f"processes presented as children but older than, or not created by, the worker are rejected "
          f"({record['rejected_candidates']}), never sampled ({record['max_processes']} members) and never terminated "
          f"({len(foreign)} foreign processes alive afterwards); the worker tree was terminated")
    above, below, absent = harness.MemoryWatchdog(100), harness.MemoryWatchdog(100), harness.MemoryWatchdog(100)
    above.check_reported_peak({'pair_peak_memory_after': {'bytes': 101*2**20}})
    below.check_reported_peak({'pair_peak_memory_after': {'bytes': 99*2**20}})
    absent.check_reported_peak(None)
    check(above.record['cap_exceeded'] and above.record['cap_check'] == 'worker_reported_peak'
          and not below.record['cap_exceeded'] and below.record['worker_reported_peak_bytes'] == 99*2**20
          and not absent.record['cap_exceeded'] and absent.record['worker_reported_peak_bytes'] is None,
          "the worker's own reported peak above the cap is a cap exceedance")

    plan_path, freeze_path = write_plan(work, engine, 'memory', synthetic_plan([SOURCE_A], workflows=('identity_mr',)))
    plain = revision_run(engine, work, 'memory_plain', plan_path, freeze_path, vectors=False)
    saved = harness.MEMORY_CAP_MIB
    harness.MEMORY_CAP_MIB = 40  # test cap; the command line accepts 12,288 MiB only
    try:
        capped = in_process_run(engine, work, 'memory_test_cap', plan_path, freeze_path, '--memory-cap-mib', 40)
    finally:
        harness.MEMORY_CAP_MIB = saved
    row = capped.rows[0]
    watch = row['revision_memory_watchdog']
    check(row.get('completed') is False and row.get('reason_code') == 'memory_cap' and 'report' not in row
          and watch['cap_exceeded'] and watch['peak_working_set_bytes'] > 40*2**20 and watch['cap_mib'] == 40,
          f"real slot above a 40 MiB test cap: recorded as failed with reason code memory_cap "
          f"(check {watch['cap_check']}, peak {watch['peak_working_set_bytes']/2**20:.0f} MiB)")
    check(capped.summary['revision']['memory_watchdog']['memory_cap_slots'] == 1
          and capped.metadata['revision']['options']['memory_cap_mib'] == 40, 'memory cap: summary and run metadata')
    generous = revision_run(engine, work, 'memory_cap_12288', plan_path, freeze_path, '--memory-cap-mib', 12288,
                            vectors=False)
    row = generous.rows[0]
    watch = row['revision_memory_watchdog']
    check(row.get('completed') is True and not watch['terminated'] and not watch['cap_exceeded'] and watch['samples'] > 0
          and watch['incomplete_samples'] == 0 and watch['max_processes'] >= 2
          and watch['peak_working_set_bytes'] >= row['pair_peak_memory_after']['bytes']
          and watch['worker_reported_peak_bytes'] == row['pair_peak_memory_after']['bytes'],
          f"12,288 MiB cap: slot completed, {watch['samples']} complete samples, tree peak "
          f"{watch['peak_working_set_bytes']/2**20:.0f} MiB >= worker peak {row['pair_peak_memory_after']['bytes']/2**20:.0f} "
          f"MiB (rejected candidates {watch['rejected_candidates']})")
    result = difference(plain.rows, generous.rows)
    check(result is None, f'12,288 MiB cap: records equal the records without the watchdog ({result or "identical"})')


# ---------------------------------------------------------------- 8: timeout

def timeout(engine, scratch, state):
    work = Path(tempfile.mkdtemp(prefix=f'timeout_{engine}_', dir=scratch))
    plan_path, freeze_path = write_plan(work, engine, 'timeout', synthetic_plan([SOURCE_A], workflows=('identity_mr',)))
    # 0.05 s is far below the time a worker needs to start, so it is always terminated before it can write
    # anything, with or without the watchdog (a worker that needs about the timeout itself would make the
    # check depend on where the termination lands).
    for name, options in (('timeout', []), ('timeout_watchdog', ['--memory-cap-mib', 12288])):
        result = revision_run(engine, work, name, plan_path, freeze_path, '--timeout-seconds', 0.05, *options,
                              vectors=False)
        time.sleep(5.0)
        row = result.rows[0]
        check(len(result.rows) == 1 and row.get('completed') is False and row.get('reason_code') == 'worker_timeout'
              and result.metadata['revision']['timeout_seconds_per_pair'] == 0.05
              and not list(result.logs.glob('*.json')) and not list(result.logs.glob('*.tmp'))
              and (not options or not row['revision_memory_watchdog']['terminated']),
              f"{name}: --timeout-seconds 0.05 overrides the plan's 600 s; worker_timeout recorded and no worker record "
              f'appeared afterwards')
    if sys.platform != 'win32':
        return
    # The deadline at the boundary: a child that exits shortly after the timeout (sleep 0.50 or 0.53 s plus
    # interpreter start-up, so 0.52-0.61 s in every environment; the earlier loop reported such an exit as
    # completed) times out under the watchdog exactly as under subprocess.run, the frozen controller. Delays
    # closer to the timeout are avoided: there the two runs compared are separate processes whose durations
    # fall on either side of the deadline by chance.
    outcomes = []
    for trial, delay in enumerate((0.50, 0.53, 0.50, 0.53)):
        command = [sys.executable, '-I', '-B', '-X', 'utf8', '-c', f'import time; time.sleep({delay})']
        with clean_environment(), (work/f'boundary_run_{trial}.log').open('wb') as log:
            try:
                subprocess.run(command, stdout=log, stderr=subprocess.STDOUT, timeout=0.5, check=False)
                frozen = 'completed'
            except subprocess.TimeoutExpired:
                frozen = 'timeout'
        with clean_environment(), (work/f'boundary_watchdog_{trial}.log').open('wb') as log:
            watchdog = TrackingWatchdog(4096)
            started = time.perf_counter()
            try:
                watchdog.run(command, log, 0.5)
                observed = 'completed'
            except subprocess.TimeoutExpired:
                observed = 'timeout'
            wall = time.perf_counter()-started
        outcomes.append((delay, frozen, observed, round(wall, 3), any(alive(pid) for pid in watchdog.seen)))
    check(all(item[1] == 'timeout' and item[2] == 'timeout' for item in outcomes)
          and not any(item[4] for item in outcomes),
          f'watchdog deadline equals subprocess.run at the boundary (delay, frozen, watchdog, wall s): '
          f'{[item[:4] for item in outcomes]}')
    command = [sys.executable, '-I', '-B', '-X', 'utf8', '-c', 'import time; time.sleep(0.05)']
    with clean_environment(), (work/'boundary_short.log').open('wb') as log:
        watchdog = TrackingWatchdog(4096)
        process = watchdog.run(command, log, 5.0)
    check(process.returncode == 0 and not watchdog.record['terminated'] and watchdog.record['final_sample_bytes'] is not None,
          'a short child completes under the watchdog and its final sample is recorded')


# ---------------------------------------------------------------- 9: E4 session rules

class FakeHost:
    """Scripted power states and idle fractions; time.sleep only advances a counter."""

    def __init__(self, power, idle):
        self.power, self.idle, self.sleeps, self.calls = list(power), list(idle), [], 0
        self.idle_time = self.busy_time = 0

    def next(self, values):
        return values.pop(0) if len(values) > 1 else values[0]

    def power_state(self):
        return {'utc': 'synthetic', 'available': True, 'ac_line': self.next(self.power), 'battery_percent': 50}

    def system_times(self):
        self.calls += 1
        if self.calls % 2 == 0:
            fraction = self.next(self.idle)
            self.idle_time += round(fraction*10**7)
            self.busy_time += 10**7-round(fraction*10**7)
        return self.idle_time, self.idle_time+self.busy_time//2, self.busy_time-self.busy_time//2

    def sleep(self, seconds):
        self.sleeps.append(seconds)


@contextmanager
def fake_host(host):
    saved = harness.power_state, harness.system_times, time.sleep
    harness.power_state, harness.system_times, time.sleep = host.power_state, host.system_times, host.sleep
    try:
        yield host
    finally:
        harness.power_state, harness.system_times, time.sleep = saved


def gate(power, idle):
    events = []
    with fake_host(FakeHost(power, idle)) as host:
        record, state = harness.e4_launch_gate(events.append)
    return record, state, host, events


def e4(engine, scratch, state):
    record, final, host, events = gate(['online'], [0.95])
    check(record['battery_refusals'] == 0 and record['power_waited_seconds'] == 0 and host.sleeps == [5]
          and record['idle_fractions'] == [0.95] and not record['background_load_flagged'] and final['ac_line'] == 'online'
          and record['load_waited_seconds'] == 0 and not events,
          'E4: on AC and idle, one 5-s idle window and an immediate launch')
    record, final, host, events = gate(['offline', 'offline', 'online'], [0.95])
    check(record['battery_refusals'] == 1 and record['battery_wait_steps'] == 2 and record['settle_wait_steps'] == 4
          and record['power_waited_seconds'] == 180 and host.sleeps == [30]*6+[5] and final['ac_line'] == 'online'
          and events == ['launch_refused_ac_line_not_online'],
          'E4: on battery the launch is refused, 30-s steps until AC, then a further 120 s; the wait is recorded')
    record, final, host, events = gate(['offline', 'online', 'online', 'offline', 'online'], [0.95])
    check(record['battery_refusals'] == 2 and record['battery_wait_steps'] == 2 and record['settle_wait_steps'] == 6
          and record['power_waited_seconds'] == 240 and host.sleeps == [30]*8+[5],
          'E4: battery during the further wait refuses again and restarts the wait')
    record, final, host, events = gate(['online'], [0.5, 0.6, 0.79, 0.85])
    check(record['load_wait_steps'] == 3 and record['load_waited_seconds'] == 30
          and record['idle_fractions'] == [0.5, 0.6, 0.79, 0.85] and record['idle_fraction_before_launch'] == 0.85
          and not record['background_load_flagged'] and host.sleeps == [5]+[5, 5]*3,
          'E4: idle below 80 % waits in 10-s steps (a 5-s pause, then a new 5-s idle window) until it is reached')
    record, final, host, events = gate(['online'], [0.80])
    check(record['load_wait_steps'] == 0 and not record['background_load_flagged'], 'E4: exactly 80 % idle is not below 80 %')
    record, final, host, events = gate(['online'], [0.5])
    check(record['load_wait_steps'] == 12 and record['load_waited_seconds'] == 120 and len(record['idle_fractions']) == 13
          and record['background_load_flagged'] and events == ['launched_with_background_load']
          and host.sleeps[0] == 5 and sum(host.sleeps[1:]) == 120 and 'load_wait_wall_seconds' in record,
          'E4: after 120 s of 10-s steps (idle windows included) the worker is launched anyway and flagged')
    record, final, host, events = gate(['online', 'offline', 'online'], [0.95])
    check(record['battery_refusals'] == 1 and record['battery_wait_steps'] == 1 and record['settle_wait_steps'] == 4
          and len(record['idle_fractions']) == 2 and final['ac_line'] == 'online',
          'E4: AC lost during the idle window refuses the launch again, waits, settles and re-measures')
    check(harness.e4_pair_record(record, {'ac_line': 'offline'})['power_compromised'] is True
          and harness.e4_pair_record(record, {'ac_line': 'unknown'})['power_compromised'] is True
          and harness.e4_pair_record(record, {'ac_line': 'online'})['power_compromised'] is False,
          'E4: a pair whose post-worker check is not on AC is flagged power_compromised')
    host_record = harness.host_record()
    frozen_host = json.loads((harness.ROOT/'protocol'/'prospective_host.json').read_text(encoding='utf-8'))
    check(set(frozen_host) <= set(host_record) and host_record['clock_measurement'] == 'time.perf_counter'
          and host_record['memory_measurement'] == frozen_host['memory_measurement']
          and isinstance(host_record['physical_memory_bytes'], int) and host_record['processor']
          and not PATH_PATTERN.search(json.dumps(host_record)),
          f"E4: host record with the frozen fields ({host_record['os']}, build {host_record['os_build']}, "
          f"{host_record['logical_processors']} logical processors)")
    if 'revised_timing' not in state:
        invariance(engine, scratch, state)
    # One timing run through the controller in this process: slot 0 starts on battery, slot 1 under load
    # and ends on battery.
    power = ['offline']+['online']*7+['online', 'online', 'offline']
    idle = [0.95]+[0.5]*13
    work = state['work']
    with fake_host(FakeHost(power, idle)):
        result = in_process_run(engine, work, 'e4', *state['timing'], '--e4-session')
    first, second = (row['revision_e4_session'] for row in result.rows)
    check(first['battery_refusals'] == 1 and first['power_waited_seconds'] == 150 and not first['power_compromised']
          and not first['background_load_flagged']
          and result.rows[0]['revision_worker_window']['power_before']['ac_line'] == 'online',
          'E4 controller: slot 0 refused on battery, waited 30 s + 120 s, launched on AC')
    check(second['background_load_flagged'] and second['load_waited_seconds'] == 120 and second['power_compromised'],
          'E4 controller: slot 1 launched after 120 s under load (flagged) and flagged power_compromised')
    meta, summary = result.metadata['revision'], result.summary['revision']['e4_session']
    check(meta['options']['e4_session'] is True and set(frozen_host) <= set(meta['e4_host'])
          and summary['pairs_power_compromised'] == 1 and summary['pairs_background_load_flagged'] == 1
          and summary['launches_refused_not_on_ac'] == 1 and summary['load_waited_seconds'] == 120,
          'E4 controller: host record, options and summary counts')
    result_difference = difference(state['revised_timing'].rows, result.rows)
    check(result_difference is None, f'E4 controller: timing records otherwise equal those without the session rules '
                                     f'({result_difference or "identical"})')
    check(not PATH_PATTERN.search(''.join(path.read_text(encoding='utf-8') for path in result.public.iterdir())),
          'E4 controller: public outputs contain no absolute path')


# ---------------------------------------------------------------- 10: label

def label(engine, scratch, state):
    import SimpleITK as sitk
    work = Path(tempfile.mkdtemp(prefix=f'label_{engine}_', dir=scratch))
    image, mask = harness.pair_synthetic(333)
    values = sitk.GetArrayFromImage(mask).astype(np.uint8)
    xs = np.argwhere(values == 1)[:, 2]
    split = int(np.median(xs))
    two = values.copy()
    two[(values == 1) & (np.arange(values.shape[2])[None, None, :] >= split)] = 2
    labelled = sitk.GetImageFromArray(two)
    labelled.CopyInformation(mask)
    entry, paths = write_pair(work/'inputs', 'synth_two_label', image, labelled)
    manifest_path = write_manifest(work/'manifest.json', {'synth_two_label': paths})
    counts = {value: int(np.count_nonzero(two == value)) for value in (1, 2)}
    check(min(counts.values()) > 100, f'two-label synthetic mask: label 1 {counts[1]} voxels, label 2 {counts[2]} voxels')
    plan_value = synthetic_plan([entry])
    plan_path, freeze_path = write_plan(work, engine, 'label', plan_value, private_inputs=manifest_path)
    results = {value: revision_run(engine, work, f'label_{value}', plan_path, freeze_path, '--label', value,
                                   private_inputs=manifest_path, vectors=False) for value in (1, 2)}
    image_read, mask_read = sitk.ReadImage(paths['image']), sitk.ReadImage(paths['mask'])
    for value, result in results.items():
        for row in result.rows:
            source = row['report']['source']
            check(row.get('completed') is True and row.get('native_values_unchanged') is True
                  and source['selected_voxels'] == counts[value]
                  and row.get('constructed_tasks', [{}])[0].get('source', {}).get('selected_voxels', counts[value]) == counts[value],
                  f"label {value} {row['workflow']}: both arms and the constructed tasks select mask == {value} "
                  f"({source['selected_voxels']} voxels; state {row['report']['status']})")
            config = next(workflow for workflow in plan_value['workflows'] if workflow['id'] == row['workflow'])['configs'][engine]
            direct = direct_digest(engine, image_read, mask_read, value, config, entry['id'])
            check(direct == row['baseline_values'], f"label {value} {row['workflow']}: ledger digest equals a direct native "
                                                    f'extraction with label {value}')
    check(all(row.get('revision_label') == 2 for row in results[2].rows)
          and not any('revision_label' in row for row in results[1].rows),
          'every ledger record of the label 2 run carries revision_label 2; label 1 records carry no such field')
    check(all(one['baseline_values'] != two_['baseline_values'] for one, two_ in zip(results[1].rows, results[2].rows)),
          'labels 1 and 2 give different native outputs')
    check(results[2].metadata['revision']['options']['label'] == 2, 'run metadata records label 2')
    if engine == 'mirp':
        binary = sitk.Cast(mask_read == 2, sitk.sitkUInt8)
        copied = harness.mirp_label_objects((image_read, mask_read), 'mr', 'x', 2)
        frozen = harness.mirp_objects((image_read, binary), 'mr', 'x')
        same = all(np.array_equal(getattr(copied[0], name), getattr(frozen[0], name)) for name in
                   ('image_data', 'image_origin', 'image_spacing', 'image_orientation', 'image_dimension')) and \
            np.array_equal(copied[1].roi.get_voxel_grid(), frozen[1].roi.get_voxel_grid())
        check(same and copied[1].roi_name == 'selected_label_2' and frozen[1].roi_name == 'selected_label_1',
              'MIRP label 2: the binary BaseMask equals the frozen helper applied to mask == 2 (only the ROI name differs)')


def direct_digest(engine, image, mask, value, config, identity):
    if engine == 'pyradiomics':
        from radiomics.featureextractor import RadiomicsFeatureExtractor
        result = RadiomicsFeatureExtractor(deepcopy(config)).execute(image, mask, label=value)
        return harness.feature_digest({key: item for key, item in result.items() if not key.startswith('diagnostics_')})
    from mirp import extract_features_and_images
    objects = harness.mirp_objects((image, mask), 'mr', identity) if value == 1 else \
        harness.mirp_label_objects((image, mask), 'mr', identity, value)
    table = extract_features_and_images(image=objects[0], mask=objects[1], **deepcopy(config), export_features=True,
                                        export_images=True, write_features=False, write_images=False,
                                        image_export_format='native')[0][0]
    numeric = table.select_dtypes(include=np.number)
    return harness.feature_digest({str(column): numeric[column].iloc[0] for column in numeric})


# ---------------------------------------------------------------- 11: option refusals

def options(engine, scratch, state):
    work = Path(tempfile.mkdtemp(prefix=f'options_{engine}_', dir=scratch))
    coverage = write_plan(work, engine, 'coverage', synthetic_plan([SOURCE_A, SOURCE_B], workflows=('identity_mr',)))
    timing = write_plan(work, engine, 'timing', synthetic_plan([SOURCE_A], 'timing', ('identity_mr',)))
    complete = work/'partners.json'
    complete.write_text(json.dumps({'synthetic_a': 'synthetic_b', 'synthetic_b': 'synthetic_a'}), encoding='utf-8')
    cases = [('label_zero', coverage, ['--label', 0]),
             ('cap_zero', coverage, ['--memory-cap-mib', 0]),
             ('cap_nan', coverage, ['--memory-cap-mib', 'nan']),
             ('cap_other', coverage, ['--memory-cap-mib', 4096]),
             ('cap_timing', timing, ['--memory-cap-mib', 12288]),
             ('timeout_zero', coverage, ['--timeout-seconds', 0]),
             ('timeout_nan', coverage, ['--timeout-seconds', 'nan']),
             ('timeout_day', coverage, ['--timeout-seconds', 86400]),
             ('e4_coverage', coverage, ['--e4-session']),
             ('perturbation_timing', timing, ['--perturbation', 'P3']),
             ('p5_without_map', coverage, ['--perturbation', 'P5']),
             ('map_without_p5', coverage, ['--perturbation', 'P3', '--partner-map', complete]),
             ('map_sha_to_controller', coverage, ['--perturbation', 'P5', '--partner-map', complete,
                                                  '--partner-map-sha256', harness.digest(complete)])]
    for name, value in (('map_incomplete', {'synthetic_a': 'synthetic_b'}),
                        ('map_self', {'synthetic_a': 'synthetic_a', 'synthetic_b': None}),
                        ('map_unknown', {'synthetic_a': 'synthetic_c', 'synthetic_b': None})):
        path = work/f'{name}.json'
        path.write_text(json.dumps(value), encoding='utf-8')
        cases.append((name, coverage, ['--perturbation', 'P5', '--partner-map', path]))
    if engine == 'mirp':
        cases.append(('p7_mirp', coverage, ['--perturbation', 'P7']))
    for name, (plan_path, freeze_path), extra in cases:
        check(refused(engine, work, name, plan_path, freeze_path, *extra)[0], f'refused before any output: {name} {extra[:2]}')
    other = {'synthetic_a': 'synthetic_b', 'synthetic_b': 'synthetic_a'}
    collections = synthetic_plan([SOURCE_A, {**SOURCE_B, 'collection': 'other'}], workflows=('identity_mr',))
    plan_path, freeze_path = write_plan(work, engine, 'collections', collections)
    path = work/'map_collection.json'
    path.write_text(json.dumps(other), encoding='utf-8')
    check(refused(engine, work, 'map_collection', plan_path, freeze_path, '--perturbation', 'P5', '--partner-map', path)[0],
          'refused before any output: a partner from another collection')


# ---------------------------------------------------------------- hygiene

def scratch_under_revpriv(roots_path, scratch):
    """The roots manifest must be the one bound in the revision freeze; the scratch folder lies under REVPRIV/selftest."""
    freeze = json.loads(harness.REVISION_FREEZE.read_text(encoding='utf-8'))
    if sha256(harness.REVISION_FREEZE) != harness.REVISION_FREEZE_SHA256 or \
            sha256(roots_path) != freeze['private_roots_manifest']['sha256']:
        raise SystemExit('The roots manifest is not the one bound in the revision freeze.')
    selftest = (Path(json.loads(Path(roots_path).read_text(encoding='utf-8'))['roots']['REVPRIV'])/'selftest').resolve()
    if selftest not in scratch.parents or scratch == harness.ROOT or harness.ROOT in scratch.parents:
        raise SystemExit('Use a scratch folder under REVPRIV/selftest, outside the repository.')


def tested_hashes():
    return {name: sha256(HERE/name) for name in TESTED_FILES}


def repository_clean(engine):
    """No public self-test folder of this run and no __pycache__ anywhere in the repository."""
    leftovers = sorted(path.name for path in RESULTS.glob(f'_selftest_{engine}_{os.getpid()}_*')) if RESULTS.exists() else []
    caches = sorted(str(path.relative_to(harness.ROOT)) for path in harness.ROOT.rglob('__pycache__')
                    if '.git' not in path.relative_to(harness.ROOT).parts)
    check(not leftovers, f'no public self-test folder remains under results/revision_2026_12/ ({leftovers or "none"})')
    check(not caches, f'no __pycache__ in the repository ({caches or "none"})')


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--engine', required=True, choices=harness.ENGINES)
    parser.add_argument('--roots', required=True, type=Path, help='private roots manifest (bound in the revision freeze)')
    parser.add_argument('--scratch', required=True, type=Path)
    parser.add_argument('--only', help='comma-separated subset of: '+', '.join(GROUPS))
    args = parser.parse_args()
    scratch = args.scratch.resolve()
    scratch_under_revpriv(args.roots, scratch)
    selected = GROUPS if not args.only else tuple(args.only.split(','))
    if set(selected)-set(GROUPS):
        raise SystemExit('Unknown self-test group.')
    scratch.mkdir(parents=True, exist_ok=True)
    hashes = tested_hashes()
    print(f'revision harness self-test: engine {args.engine}, Python {platform.python_version()}, groups {selected}',
          flush=True)
    for name, value in hashes.items():
        print(f'--  SHA-256 {name} {value}', flush=True)
    started, state = time.perf_counter(), {}
    tests = {'storage': lambda: storage_checks(), 'end_to_end': lambda: end_to_end(args.engine, scratch),
             'invariance': lambda: invariance(args.engine, scratch, state),
             'hooks': lambda: hooks(args.engine, scratch, state),
             'partner': lambda: partner(args.engine, scratch, state),
             'failures': lambda: failures(args.engine, scratch, state),
             'memory': lambda: memory(args.engine, scratch, state),
             'timeout': lambda: timeout(args.engine, scratch, state), 'e4': lambda: e4(args.engine, scratch, state),
             'label': lambda: label(args.engine, scratch, state), 'options': lambda: options(args.engine, scratch, state)}
    for group in selected:
        print(f'== {group}', flush=True)
        tests[group]()
    print('== hygiene', flush=True)
    repository_clean(args.engine)
    check(tested_hashes() == hashes, 'the tested files are unchanged since the start of the self-test')
    print(f'SELFTEST PASSED ({args.engine}; groups {", ".join(selected)}; {time.perf_counter()-started:.0f} s); '
          f'private outputs kept in the scratch folder')


if __name__ == '__main__':
    main()
