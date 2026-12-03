"""E3 launcher: third-party producers (REVISION_PROTOCOL.md Section 8).

    python -I -B -X utf8 scripts/revision_2026_12/run_e3.py --roots <REVPRIV/roots.json> --clinical --verify-inputs-only
    python -I -B -X utf8 scripts/revision_2026_12/run_e3.py --roots <REVPRIV/roots.json> --clinical
    python -I -B -X utf8 scripts/revision_2026_12/run_e3.py --roots <REVPRIV/roots.json> --clinical --continue-run
    python -I -B -X utf8 scripts/revision_2026_12/run_e3.py --roots <REVPRIV/roots.json> --clinical --technical-retry "<reason>"

Mode: exactly one of --clinical (the single-use study run: frozen crops, Heart volumes, calibration
seeds 33000-33004) or the self-test pair --selftest-dir D --selftest-inputs M (synthetic inputs only).

First invocation. Refused if the output folders hold anything other than records of failed preflights
(E3 is never re-run over a first attempt). preflight() (ENV_ORACLE, ENV_TOOLS, ENV_PYR): a failed
preflight is recorded under its own name (preflight_failed_<UTC>.json) and nothing starts; since no
unit was attempted, a later invocation may start E3. Then, in memory and before any E3 record is
written: probe of ENV_TORCHIO (a failing import or a version other than 1.2.1: the TorchIO arm is "not
executed (installation)"; a never-created interpreter refuses the clinical run unless
--torchio-installation-record names the private record of a failed installation attempt), SHA-256
verification of every input, a TorchIO smoke test on synthetic inputs in a temporary folder (producer
and check stages of F1 and F2; a stage that does not complete refuses the run) and the plan with all
calibration and clinical units. --verify-inputs-only stops there: it writes no E3 record, starts no
worker on study inputs, and exits non-zero if the real invocation would refuse. Otherwise the records
are written, the plan first, with its SHA-256 bound in plan_binding.json before the first worker,
and run_state is calibration_started. The 5 calibration phantoms are written and every producer x
operation runs its correct-usage control on them (Section 8.4); declarability.json is written and the
run pauses, so that the calibration records can be read and committed before any clinical unit runs.
No declaration is corrected after calibration (e3_design.CORRECTION_POLICY). An operation with a
calibration unit that did not complete is calibration_incomplete, not "not declarable"; the run then
stops even under --no-pause (e3_design.CALIBRATION_INCOMPLETE_RULE).

--continue-run runs the 600 planned clinical units in plan order (controls before faults) after a
second preflight and gates that write nothing: the plan, the private plan and the declarability
record keep their bound SHA-256, the E3 code files and the revision-harness constants used by E3
keep the SHA-256 of the calibration phase (Section 1.4 binds the experiment's code, not the
repository commit, so commits of other experiments or of the calibration records do not block),
the frozen input records are unchanged, ENV_TORCHIO keeps its inventory and no clinical unit has
started. A failed continue preflight is recorded under its own name and the run keeps waiting.
--no-pause runs both phases in one invocation when calibration is complete.

--technical-retry REASON (Section 1.5 item 2; e3_design.TECHNICAL_RETRY_RULE): only after an
interruption that left the run in calibration_started or clinical_started (or calibration units that
were never attempted because the phantoms were unavailable), the planned units without a ledger
record run once more under the identical code, inputs and configuration, labelled <unit_id>-R<n> in
calibration_retry_<n>.jsonl or cases_retry_<n>.jsonl; first attempts are retained.

Each unit has a budget of 300 s for all its stages (Section 1.5 item 4): producer (its own
environment), check (ENV_ORACLE: activity, C1-C3, decoder record) and, for clinical units, C4 (ENV_PYR,
one fresh process per arm: one native extraction per process, Section 1.5 item 3). Each stage is a
fresh process (-I -B -X utf8, PYTHONDONTWRITEBYTECODE=1, one native thread), with UTC times and power
state before and after. There is no automatic retry. Every planned unit keeps a final state:
completed, failed (reason code), timeout, not_attempted, not_constructible or not_declarable; units
started without a record or never started are derived by the analysis from attempt_starts.jsonl.
Public, path-free records: results/revision_2026_12/E3/. Private records (candidate NIfTI files, task
and result files with paths, logs): REVPRIV/E3/.

Self-test mode (synthetic inputs only; never the study images):
    python -I -B -X utf8 run_e3.py --roots R --selftest-dir <REVPRIV/selftest/...> --selftest-inputs M
"""
import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import time
import traceback

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from preflight import LABEL, ROOT, harness_constants, power_state, preflight, probe_inventory, sha256_file  # noqa: E402
import e3_design as design  # noqa: E402

EXPERIMENT = design.EXPERIMENT
CHECKED_ENVIRONMENTS = ('ENV_ORACLE', 'ENV_TOOLS', 'ENV_PYR')
CODE_FILES = ('run_e3.py', 'e3_worker.py', 'e3_design.py', 'e3_checks.py', 'e3_synthetic.py', 'selftest_e3.py',
              'preflight.py', 'producers/__init__.py', 'producers/common.py', 'producers/sitk_producer.py',
              'producers/nibabel_producer.py', 'producers/scipy_producer.py', 'producers/monai_producer.py',
              'producers/torchio_producer.py', 'analysis/e3_analysis.py')
FROZEN_INPUTS_SHA256 = {
    'protocol/prospective_operational/coverage_plan.json': '5cb2e34b41c2217f8dea91ddabd411f05478702b75222d530319826f0003a983',
    'protocol/sources/heldout_clinical/crop_receipt.json': '9756050d585e1e0b0502c95526955ddddf66d98c180a8777c70acc97d8001387',
    'protocol/revision_2026-12/revision_protocol.json': '3ba9f915448a584dcd068ca7a58fece01a01176fbc682062ff101f4fe111f68b',
}
PRIVATE_CROP_MANIFEST_SHA256 = 'da4341633c9b21487052f51130d14b735637d4f066d50b88adde74cef4b1b6b3'
TORCHIO_PROBE = ("import json, torchio, torch, SimpleITK, nibabel\n"
                 "print(json.dumps({'torchio': torchio.__version__, 'torch': torch.__version__, "
                 "'SimpleITK': SimpleITK.Version_VersionString(), 'nibabel': nibabel.__version__}))")
PATH_PATTERN = re.compile(r'[A-Za-z]:[\\/]|\\\\|/Users/|/home/')
STATE_FILE = 'run_state.json'
FAILED_PREFLIGHT = re.compile(r'^preflight(_continue|_retry)?_failed_\d{8}T\d{12}Z(_\d+)?(_private)?\.json$')
RETRY_LEDGER = re.compile(r'^(calibration|cases)_retry_(\d+)\.jsonl$')
USED_HARNESS_CONSTANTS = ('INVENTORY_PROBE', 'REVISION_FREEZE_SHA256', 'REVISION_PROTOCOL_ID')


def now():
    return datetime.now(timezone.utc).isoformat()


def stamp():
    return datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')


def write_json(path, value, exclusive=True):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    text = json.dumps(value, indent=1, sort_keys=True, allow_nan=False) + '\n'
    if exclusive:
        with path.open('x', encoding='utf-8', newline='\n') as handle:
            handle.write(text)
    else:
        temporary = path.with_suffix(path.suffix + '.tmp')
        temporary.write_text(text, encoding='utf-8', newline='\n')
        temporary.replace(path)


def scrub(value, counter):
    """Public records must be path-free; any absolute path found is replaced and counted."""
    if isinstance(value, dict):
        return {key: scrub(item, counter) for key, item in value.items()}
    if isinstance(value, list):
        return [scrub(item, counter) for item in value]
    if isinstance(value, str) and PATH_PATTERN.search(value):
        counter['redacted_strings'] = counter.get('redacted_strings', 0) + 1
        return '<redacted path>'
    return value


def emit(handle, record):
    """One ledger line; every public record carries the Section 0.2 label."""
    handle.write(json.dumps({'label': LABEL, **record}, sort_keys=True, allow_nan=False) + '\n')
    handle.flush()


def read_ledger(path):
    """Rows of a JSONL ledger. A line cut by an interruption is skipped and counted, never repaired."""
    rows, unreadable = [], 0
    path = Path(path)
    if not path.is_file():
        return rows, unreadable
    for line in path.read_text(encoding='utf-8').splitlines():
        if not line.strip():
            continue
        try:
            rows.append(json.loads(line))
        except ValueError:
            unreadable += 1
    return rows, unreadable


def open_append(path):
    """Append to a ledger; a last line cut by an interruption is terminated first, so it stays one bad line."""
    path = Path(path)
    if path.is_file() and path.stat().st_size:
        with path.open('rb') as handle:
            handle.seek(-1, os.SEEK_END)
            cut = handle.read(1) != b'\n'
        if cut:
            with path.open('a', encoding='utf-8', newline='\n') as handle:
                handle.write('\n')
    return path.open('a', encoding='utf-8', newline='\n')


def retry_ledgers(public_base, phase):
    """{retry number: file name} of the technical-retry ledgers of one phase ('calibration' or 'cases')."""
    found = {}
    if public_base.exists():
        for path in public_base.iterdir():
            match = RETRY_LEDGER.match(path.name)
            if match and match.group(1) == phase:
                found[int(match.group(2))] = path.name
    return dict(sorted(found.items()))


def e3_code_hashes():
    return {name: sha256_file(HERE / name) for name in CODE_FILES}


def harness_constants_sha256():
    """SHA-256 of the revision-harness constants that can change E3's checks or identity: the inventory probe,
    the freeze hash and the protocol id. The descriptive power-scheme names change no E3 outcome and are not bound,
    so that an edit of them by another experiment cannot block the clinical phase."""
    constants = harness_constants()
    used = {key: constants[key] for key in USED_HARNESS_CONSTANTS}
    return hashlib.sha256(json.dumps(used, sort_keys=True).encode('utf-8')).hexdigest()


def verify_frozen_inputs():
    for relative, expected in FROZEN_INPUTS_SHA256.items():
        if sha256_file(ROOT / relative) != expected:
            raise SystemExit(f'A frozen input record differs from its recorded SHA-256: {relative}')


def prior_attempt_entries(public_base, private_base):
    """Entries of the output folders other than records of failed preflights (which start nothing)."""
    entries = []
    for base in (public_base, private_base):
        if base.exists():
            entries += [path.name for path in base.iterdir() if not FAILED_PREFLIGHT.match(path.name)]
    return sorted(entries)


def record_failed_preflight(public_base, private_base, stem, public_record, private_record):
    """A failed preflight is kept under its own name; it never blocks a later invocation."""
    for counter in range(1000):
        name = f'{stem}_{stamp()}' + (f'_{counter}' if counter else '')
        public_path, private_path = public_base / f'{name}.json', private_base / f'{name}_private.json'
        if public_path.exists() or private_path.exists():
            continue
        write_json(public_path, public_record)
        write_json(private_path, private_record)
        return name
    raise SystemExit('No unique name could be created for the failed preflight record.')


def read_state(private_base):
    path = private_base / STATE_FILE
    return json.loads(path.read_text(encoding='utf-8')) if path.is_file() else None


def write_state(private_base, state):
    write_json(private_base / STATE_FILE, state, exclusive=False)


def child_environment():
    environment = {key: value for key, value in os.environ.items() if not key.upper().startswith('PYTHON')}
    environment['PYTHONDONTWRITEBYTECODE'] = '1'
    for variable in ('OMP_NUM_THREADS', 'OPENBLAS_NUM_THREADS', 'MKL_NUM_THREADS', 'NUMEXPR_NUM_THREADS',
                     'ITK_GLOBAL_DEFAULT_NUMBER_OF_THREADS'):
        environment[variable] = '1'
    environment['CUDA_VISIBLE_DEVICES'] = ''
    return environment


def on_battery(*states):
    return any(state.get('available') and state.get('ac_line') != 'online' for state in states)


def run_stage(interpreter, stage, task, work_dir, name, cwd, deadline, environment):
    """One fresh process; returns (path-free stage record, parsed result or None)."""
    task_path, result_path, log_path = (work_dir / f'{name}_task.json', work_dir / f'{name}_result.json',
                                        work_dir / f'{name}.log')
    write_json(task_path, task)
    record = {'stage': stage, 'name': name}
    remaining = deadline - time.monotonic()
    if remaining <= 0:
        record.update(state='timeout', reason_code='unit_budget_exhausted_before_stage', started_utc=None)
        return record, None
    command = [str(interpreter), '-I', '-B', '-X', 'utf8', str(HERE / 'e3_worker.py'), '--stage', stage,
               '--task', str(task_path), '--result', str(result_path)]
    power_before, started, t0 = power_state(), now(), time.perf_counter()
    exit_code, state, reason = None, None, None
    with log_path.open('wb') as log:
        try:
            process = subprocess.run(command, cwd=str(cwd), env=environment, stdout=log, stderr=subprocess.STDOUT,
                                     timeout=remaining, check=False)
            exit_code = process.returncode
        except subprocess.TimeoutExpired:
            state, reason = 'timeout', 'unit_budget_exceeded_in_stage'
        except OSError as error:
            state, reason = 'failed', 'stage_not_started_' + type(error).__name__
    result = None
    if state is None:
        if result_path.is_file():
            try:
                result = json.loads(result_path.read_text(encoding='utf-8'))
            except (OSError, ValueError):
                result = None
        if result is not None and result.get('completed') and exit_code == 0:
            state = 'completed'
        elif result is not None and result.get('completed'):
            # A complete result file, but the process did not exit cleanly (for example at shutdown).
            state, reason = 'failed', f'nonzero_exit_{exit_code}_after_completed_record'
        elif result is not None:
            state = 'failed'
            reason = str(result.get('reason_code') or 'stage_exception') + ':' + str(result.get('exception_type'))
        else:
            state, reason = 'failed', f'stage_exit_{exit_code}_without_record'
    record.update(state=state, reason_code=reason, exit_code=exit_code, started_utc=started, finished_utc=now(),
                  wall_seconds=time.perf_counter() - t0, power_before=power_before, power_after=power_state(),
                  result_sha256=sha256_file(result_path) if result_path.is_file() else None,
                  environment=(result or {}).get('environment'))
    return record, result


class Run:
    """State of one E3 run (paths are private and never written to public records)."""

    def __init__(self, args, roots, public_base, private_base, selftest):
        self.args, self.roots, self.selftest = args, roots, selftest
        self.public, self.private = public_base, private_base
        self.environment = child_environment()
        self.cwd = private_base / 'run_cwd'
        self.interpreters = {name: Path(path) for name, path in roots['environments'].items()}
        self.freeze_sha256 = harness_constants()['REVISION_FREEZE_SHA256']
        self.redactions = {}
        self.control_outputs = {}
        self.torchio = {'available': False}
        self.c4_configurations = None

    def interpreter(self, environment_name):
        return self.interpreters[environment_name]

    def base_task(self):
        return {'revision_freeze_sha256': self.freeze_sha256, 'selftest': self.selftest}


def probe_torchio(run):
    interpreter = run.interpreters.get('ENV_TORCHIO')
    record = {'environment': 'ENV_TORCHIO', 'required_version': design.PRODUCERS['torchio']['version'],
              'checked_utc': now()}
    private = {'interpreter': str(interpreter)}
    if interpreter is None or not interpreter.is_file():
        record.update(available=False, reason_code='interpreter_missing', report='not executed (installation)')
        return record, private
    try:
        with tempfile.TemporaryDirectory(prefix='radaccord_torchio_probe_') as cwd:
            process = subprocess.run([str(interpreter), '-I', '-B', '-X', 'utf8', '-c', TORCHIO_PROBE], cwd=cwd,
                                     env=run.environment, capture_output=True, text=True, encoding='utf-8', timeout=600)
    except (OSError, subprocess.TimeoutExpired) as error:
        record.update(available=False, reason_code='import_probe_failed_' + type(error).__name__,
                      report='not executed (installation)')
        return record, private
    private['probe_stdout'], private['probe_stderr'] = process.stdout[-4000:], process.stderr[-4000:]
    try:
        versions = json.loads(process.stdout.strip().splitlines()[-1]) if process.returncode == 0 else None
    except (IndexError, ValueError):
        versions = None
    if not isinstance(versions, dict):
        record.update(available=False, reason_code='torchio_import_failed', report='not executed (installation)')
        return record, private
    record['versions'] = versions
    if versions.get('torchio') != record['required_version']:
        record.update(available=False, reason_code='torchio_version_differs', report='not executed (installation)')
        return record, private
    try:
        inventory = probe_inventory(interpreter, harness_constants()['INVENTORY_PROBE'])
        record['inventory'] = {'python': inventory['python'], 'n_packages': inventory['n_packages'],
                               'inventory_sha256': inventory['inventory_sha256'],
                               'note': 'recorded at E3 time; ENV_TORCHIO has no inventory in the revision freeze'}
        private['inventory'] = inventory
    except (OSError, ValueError, subprocess.SubprocessError) as error:
        record['inventory'] = {'status': 'unavailable', 'exception_type': type(error).__name__}
    record.update(available=True, reason_code=None, report='executed')
    return record, private


def torchio_gate(args, torchio, selftest):
    """Section 8.1: "not executed (installation)" needs an installation or import that failed.

    Returns (refusal or None, public additions, private additions). A never-created ENV_TORCHIO refuses
    the clinical run unless --torchio-installation-record names the private record of a failed
    installation attempt (its SHA-256 is published). In self-test mode a missing interpreter is allowed.
    """
    if torchio.get('available') and not (torchio.get('inventory') or {}).get('inventory_sha256') and not selftest:
        return 'The ENV_TORCHIO inventory could not be recorded (Section 1.3).', {}, {}
    if torchio.get('reason_code') != 'interpreter_missing' or selftest:
        return None, {}, {}
    if args.torchio_installation_record is None:
        return ('ENV_TORCHIO does not exist. Create it as Section 1.3 specifies, or name the private record of the '
                'failed installation attempt with --torchio-installation-record.'), {}, {}
    path = Path(args.torchio_installation_record).resolve()
    if not path.is_file() or not path.stat().st_size:
        return 'The TorchIO installation record does not exist or is empty.', {}, {}
    return (None, {'reason_code': 'installation_failed', 'installation_attempt_record_sha256': sha256_file(path)},
            {'installation_attempt_record': str(path)})


def torchio_smoke_test(run):
    """TorchIO producer and check stages on synthetic inputs in a temporary folder (no study input, no E3 record).

    F1 and F2, control and fault, on one e3_synthetic crop. Passed if every stage completes; the C3
    statuses are recorded for information only.
    """
    import e3_synthetic
    record = {'inputs': 'one e3_synthetic crop (no study image)', 'stages': {}, 'c3_status': {}}
    with tempfile.TemporaryDirectory(prefix='radaccord_e3_torchio_smoke_') as folder:
        folder = Path(folder)
        entry = e3_synthetic.write_crops(folder / 'inputs', (dict(e3_synthetic.CROPS[0]),))[0]
        source = {key: entry[key] for key in ('image', 'mask', 'image_sha256', 'mask_sha256')}
        for fault in ('F1', 'F2'):
            unit = {'unit_id': f'TORCHIO-SMOKE-{fault}', 'phase': 'smoke_test', 'fault_class': fault,
                    'producer': 'torchio', 'environment': 'ENV_TORCHIO', 'arms': ['control', 'fault'], 'role': 'pair',
                    'source_id': entry['id'], 'partner_id': None}
            work = folder / fault
            arms = [{'arm': arm, 'out_image': str(work / arm / 'candidate_image.nii.gz'),
                     'out_mask': str(work / arm / 'candidate_mask.nii.gz')} for arm in ('control', 'fault')]
            for arm in arms:
                Path(arm['out_image']).parent.mkdir(parents=True)
            deadline = time.monotonic() + design.TIMEOUT_SECONDS_PER_UNIT
            stage, result = run_stage(run.interpreter('ENV_TORCHIO'), 'producer',
                                      {**run.base_task(), 'unit': unit, 'source': source, 'arms': arms}, work,
                                      'producer', folder, deadline, run.environment)
            record['stages'][f'{fault}_producer'] = {key: stage.get(key) for key in ('state', 'reason_code', 'wall_seconds')}
            if stage['state'] != 'completed':
                continue
            candidates = []
            for arm in ('control', 'fault'):
                files = result['public']['arms'][arm]['candidate']
                candidates.append({'arm': arm, 'image': str(work / arm / 'candidate_image.nii.gz'),
                                   'mask': str(work / arm / 'candidate_mask.nii.gz'),
                                   'image_sha256': files['image_sha256'], 'mask_sha256': files['mask_sha256']})
            stage, result = run_stage(run.interpreter('ENV_ORACLE'), 'check',
                                      {**run.base_task(), 'unit': unit, 'source': source, 'arms': candidates,
                                       'control_candidate': candidates[0]}, work, 'check', folder, deadline,
                                      run.environment)
            record['stages'][f'{fault}_check'] = {key: stage.get(key) for key in ('state', 'reason_code', 'wall_seconds')}
            if stage['state'] == 'completed':
                for arm, arm_record in result['public']['arms'].items():
                    record['c3_status'][f'{fault}_{arm}'] = (arm_record.get('c3') or {}).get('status')
    record['passed'] = len(record['stages']) == 4 and all(item['state'] == 'completed'
                                                          for item in record['stages'].values())
    return record


def clinical_sources(run):
    """Frozen crops and Heart volumes with their recorded SHA-256 (verified here before any use)."""
    verify_frozen_inputs()
    crops, full, partners, not_constructible = design.frozen_clinical_sources(ROOT)
    priv = Path(run.roots['roots']['PRIV'])
    manifest_path = priv / 'cropped_inputs.json'
    if sha256_file(manifest_path) != PRIVATE_CROP_MANIFEST_SHA256:
        raise SystemExit('The private crop manifest differs from the frozen manifest.')
    locations = json.loads(manifest_path.read_text(encoding='utf-8'))
    private = {'crops': {}, 'full_volumes': {}, 'crop_manifest': str(manifest_path)}
    verification = {'crops': {}, 'full_volumes': {}}
    for crop in crops:
        paths = {'image': Path(locations[crop['id']]['image']), 'mask': Path(locations[crop['id']]['mask'])}
        for role in ('image', 'mask'):
            if sha256_file(paths[role]) != crop[f'{role}_sha256']:
                raise SystemExit(f'A frozen crop differs from its recorded SHA-256: {crop["id"]} {role}')
        private['crops'][crop['id']] = {role: str(path) for role, path in paths.items()}
        verification['crops'][crop['id']] = True
    needed = {source for source in partners} | set(partners.values())
    for volume in full:
        if volume['id'] not in needed:
            continue
        paths = {'image': priv / 'Task02_Heart' / 'imagesTr' / f'{volume["basename"]}.nii.gz',
                 'mask': priv / 'Task02_Heart' / 'labelsTr' / f'{volume["basename"]}.nii.gz'}
        for role in ('image', 'mask'):
            if sha256_file(paths[role]) != volume[f'{role}_sha256']:
                raise SystemExit(f'A frozen full volume differs from its recorded SHA-256: {volume["id"]} {role}')
        private['full_volumes'][volume['id']] = {role: str(path) for role, path in paths.items()}
        verification['full_volumes'][volume['id']] = True
    return crops, full, partners, not_constructible, private, verification


def selftest_sources(run):
    verify_frozen_inputs()
    manifest_path = Path(run.args.selftest_inputs).resolve()
    manifest = json.loads(manifest_path.read_text(encoding='utf-8'))
    private = {'crops': {}, 'full_volumes': {}, 'selftest_manifest': str(manifest_path)}
    public_fields = ('id', 'collection', 'modality', 'selection_rank', 'image_sha256', 'mask_sha256')
    crops, full = [], []
    for group, target in (('crops', crops), ('full_volumes', full)):
        for entry in manifest[group]:
            for role in ('image', 'mask'):
                if sha256_file(entry[role]) != entry[f'{role}_sha256']:
                    raise SystemExit('A self-test input differs from its recorded SHA-256.')
            target.append({key: entry[key] for key in public_fields})
            private[group][entry['id']] = {'image': entry['image'], 'mask': entry['mask']}
    return (crops, full, dict(manifest['f6_partners']), dict(manifest['f6_not_constructible']), private,
            {'selftest': True}, manifest['calibration_seeds'])


def c4_configurations():
    plan = json.loads((ROOT / 'protocol' / 'prospective_operational' / 'coverage_plan.json').read_text(encoding='utf-8'))
    workflows = {workflow['id']: workflow for workflow in plan['workflows']}
    return {'mr': workflows['identity_mr']['configs']['pyradiomics'],
            'ct': workflows['identity_ct']['configs']['pyradiomics']}


def build_plan(run, crops, full, partners, not_constructible, seeds, private_sources, code_hashes, constants_sha256):
    """The complete plan in memory (nothing is written here)."""
    units = design.build_units(crops, full, partners, not_constructible)
    calibration = design.build_calibration_units(seeds)
    counts = design.counts_by_fault(units)
    if not run.selftest and (counts != design.PLANNED_COUNTS or len(units) != design.PLANNED_TOTAL):
        raise SystemExit('The generated plan does not have the 600 planned units of Section 8.3.')
    plan = {'schema': design.PLAN_SCHEMA, 'protocol_id': harness_constants()['REVISION_PROTOCOL_ID'],
            'experiment': EXPERIMENT, 'label': LABEL, 'protocol_section': design.PROTOCOL_SECTION,
            'created_utc': now(), 'mode': 'selftest' if run.selftest else 'clinical',
            'timeout_seconds_per_unit': design.TIMEOUT_SECONDS_PER_UNIT, 'grid_mm': design.GRID_MM,
            'mask_threshold': design.MASK_THRESHOLD, 'crop_margin_voxels': design.CROP_MARGIN_VOXELS,
            'sform_shift_mm': design.SFORM_SHIFT_MM, 'sform_code_fault': design.SFORM_CODE_FAULT,
            'qform_code': design.QFORM_CODE, 'geometry_tolerance_mm': design.GEOMETRY_TOLERANCE_MM,
            'calibration_seeds': [int(seed) for seed in seeds], 'producers': design.PRODUCERS,
            'fault_classes': design.FAULT_CLASSES, 'declaration_rules': design.DECLARATION_RULES,
            'f1_boundary': design.F1_BOUNDARY,
            'declared_output_dtype': {'default': 'float64',
                                      'exceptions': [{'fault_class': fault, 'producer': producer, 'output_dtype': dtype}
                                                     for (fault, producer), dtype in sorted(design.OUTPUT_DTYPE.items())]},
            'producer_configuration': design.PRODUCER_CONFIGURATION,
            'correction_policy': design.CORRECTION_POLICY,
            'calibration_incomplete_rule': design.CALIBRATION_INCOMPLETE_RULE,
            'technical_retry_rule': design.TECHNICAL_RETRY_RULE,
            'faulted_component': design.FAULTED_COMPONENT,
            'expected_pattern': design.EXPECTED_PATTERN,
            'primary_decoder_for_c1_c2': design.PRIMARY_DECODER, 'decoders_recorded': list(design.DECODERS),
            'c4_configurations': c4_configurations(),
            'c4_process_rule': 'one fresh process per arm (one native extraction per process, Section 1.5 item 3)',
            'e3_code_files_sha256': code_hashes, 'harness_constants_sha256': constants_sha256,
            'sources': {'crops': crops, 'full_volumes': [{key: value for key, value in item.items() if key != 'basename'}
                                                         for item in full],
                        'f6_partners': partners, 'f6_not_constructible': not_constructible},
            'calibration_units': calibration, 'units': units, 'counts': counts, 'planned_total': len(units),
            'planned_total_protocol': design.PLANNED_TOTAL}
    plan = scrub(plan, run.redactions)
    private = {'sources': private_sources, 'interpreters': {name: str(path) for name, path in run.interpreters.items()},
               'phantom_directory': str(run.private / 'calibration' / 'phantoms')}
    return plan, private


def write_plan(run, plan, private):
    """Write the plan and bind its SHA-256 before the first worker."""
    write_json(run.public / 'plan.json', plan)
    write_json(run.private / 'plan_private.json', private)
    binding = {'schema': 'radaccord-revision-e3-plan-binding-1', 'label': LABEL, 'experiment': EXPERIMENT,
               'plan_file': 'plan.json', 'plan_sha256': sha256_file(run.public / 'plan.json'),
               'private_plan_sha256': sha256_file(run.private / 'plan_private.json'), 'written_utc': now(),
               'statement': 'The plan with all calibration and clinical units was written and hashed before the first worker.'}
    write_json(run.public / 'plan_binding.json', binding)
    print(json.dumps({'plan_sha256': binding['plan_sha256'], 'units': len(plan['units']),
                      'calibration_units': len(plan['calibration_units'])}), flush=True)
    return binding


def unit_identity(unit, retry=None):
    keys = ('unit_id', 'index', 'phase', 'fault_class', 'producer', 'producer_label', 'environment', 'source_id',
            'collection', 'modality', 'selection_rank', 'source_scope', 'arms', 'role', 'partner_id', 'seed',
            'a_priori_state', 'a_priori_reason')
    identity = {key: unit.get(key) for key in keys if key in unit}
    if retry is not None:
        identity.update(unit_id=design.retry_unit_id(unit['unit_id'], retry['number']), retry_of=unit['unit_id'],
                        retry_number=retry['number'], technical_retry=True,
                        first_attempt_state=retry['first_attempt_states'][unit['unit_id']])
    return identity


def execute_unit(run, unit, source, partner, starts, retry=None):
    """Producer, check and (clinical) C4 stages within the unit budget; returns the public record."""
    identity = unit_identity(unit, retry)
    unit_id = identity['unit_id']
    record = dict(identity)
    record['attempt_started_utc'] = now()
    start = {'unit_id': unit_id, 'index': unit['index'], 'phase': unit['phase'],
             'attempt_started_utc': record['attempt_started_utc']}
    if retry is not None:
        start.update(retry_of=unit['unit_id'], retry_number=retry['number'])
    emit(starts, start)
    work = run.private / ('calibration' if unit['phase'] == 'calibration' else 'units') / unit_id
    work.mkdir(parents=True)
    deadline = time.monotonic() + design.TIMEOUT_SECONDS_PER_UNIT
    t0 = time.perf_counter()
    power_before = power_state()
    arms = [{'arm': arm, 'out_image': str(work / arm / 'candidate_image.nii.gz'),
             'out_mask': str(work / arm / 'candidate_mask.nii.gz')} for arm in unit['arms']]
    for arm in arms:
        Path(arm['out_image']).parent.mkdir(parents=True)
    task = {**run.base_task(), 'unit': unit, 'source': source, 'arms': arms}
    if partner is not None:
        task['partner'] = partner
    stages = {}
    stage, producer_result = run_stage(run.interpreter(unit['environment']), 'producer', task, work, 'producer', run.cwd,
                                       deadline, run.environment)
    stages['producer'] = stage
    record['production'] = (producer_result or {}).get('public') if stage['state'] == 'completed' else None
    final_state, reason = stage['state'], (None if stage['state'] == 'completed' else 'producer_' + str(stage['reason_code']))
    c4_state = 'not_run' if unit['phase'] == 'clinical' else 'not_applicable'
    if stage['state'] == 'completed':
        candidates = []
        for arm in unit['arms']:
            produced = producer_result['public']['arms'][arm]
            files = produced['candidate']
            candidate = {'arm': arm, 'image': str(work / arm / 'candidate_image.nii.gz'),
                         'mask': str(work / arm / 'candidate_mask.nii.gz'),
                         'image_sha256': files['image_sha256'], 'mask_sha256': files['mask_sha256']}
            if produced.get('default_writer'):
                candidate['default_writer'] = {
                    'image': str(work / arm / 'default_writer' / 'candidate_image.nii.gz'),
                    'mask': str(work / arm / 'default_writer' / 'candidate_mask.nii.gz'),
                    'image_sha256': produced['default_writer']['image_sha256'],
                    'mask_sha256': produced['default_writer']['mask_sha256']}
            candidates.append(candidate)
        key = (unit['phase'], unit['fault_class'], unit['producer'], unit['source_id'])
        if unit['role'] == 'control':
            run.control_outputs[key] = candidates[0]
        check_task = {**run.base_task(), 'unit': unit, 'source': source, 'arms': candidates}
        if unit['role'] == 'fault':
            check_task['control_candidate'] = run.control_outputs.get(key)
            if check_task['control_candidate'] is None:
                check_task['activity_unavailable_reason'] = 'control_output_unavailable'
        stage, check_result = run_stage(run.interpreter('ENV_ORACLE'), 'check', check_task, work, 'check', run.cwd,
                                        deadline, run.environment)
        stages['check'] = stage
        record['check'] = (check_result or {}).get('public') if stage['state'] == 'completed' else None
        final_state = stage['state']
        reason = None if stage['state'] == 'completed' else 'check_' + str(stage['reason_code'])
        if unit['phase'] == 'clinical':
            # One native extraction per fresh process (Section 1.5 item 3): one C4 stage per arm.
            c4_arms, c4_states, c4_meta = {}, [], None
            for candidate in candidates:
                c4_task = {**run.base_task(), 'unit': unit,
                           'arms': [{k: v for k, v in candidate.items() if k != 'default_writer'}],
                           'c4_config': run.c4_configurations[unit['modality']]}
                name = 'c4_' + candidate['arm']
                stage, c4_result = run_stage(run.interpreter('ENV_PYR'), 'c4', c4_task, work, name, run.cwd, deadline,
                                             run.environment)
                stages[name] = stage
                c4_states.append(stage['state'])
                if stage['state'] == 'completed':
                    public = (c4_result or {}).get('public') or {}
                    c4_meta = c4_meta or {k: v for k, v in public.items() if k != 'arms'}
                    c4_arms.update(public.get('arms') or {})
            record['c4'] = {**(c4_meta or {}), 'arms': c4_arms} if c4_arms else None
            c4_state = next((state for state in c4_states if state != 'completed'), 'completed')
    record['c4_state'] = c4_state
    record['stages'] = stages
    record.update(final_state=final_state, reason_code=reason, finished_utc=now(),
                  unit_wall_seconds=time.perf_counter() - t0, power_before=power_before, power_after=power_state())
    windows = [record['power_before'], record['power_after']] + [s.get('power_before') or {} for s in stages.values()]
    record['on_battery'] = on_battery(*windows)
    collisions = sorted(key for key, value in identity.items() if record.get(key) != value)
    record.update(identity)
    if collisions:
        record['record_key_collisions'] = collisions
    return scrub(record, run.redactions)


def execute_unit_safely(run, unit, source, partner, starts, retry=None):
    """A launcher-side exception fails this unit (reason recorded) and the run continues with the next."""
    try:
        return execute_unit(run, unit, source, partner, starts, retry)
    except Exception as error:
        detail = {'unit_id': unit['unit_id'], 'utc': now(), 'exception_type': type(error).__name__,
                  'message': str(error), 'traceback': traceback.format_exc()}
        with (run.private / 'launcher_exceptions.jsonl').open('a', encoding='utf-8', newline='\n') as handle:
            handle.write(json.dumps(detail) + '\n')
        record = unit_identity(unit, retry)
        record.update(final_state='failed', reason_code='launcher_exception:' + type(error).__name__, stages={},
                      c4_state='not_run' if unit['phase'] == 'clinical' else 'not_applicable', finished_utc=now())
        return record


def skipped(unit, state, reason, retry=None):
    record = unit_identity(unit, retry)
    record.update(final_state=state, reason_code=reason, stages={},
                  c4_state='not_run' if unit['phase'] == 'clinical' else 'not_applicable')
    return record


def run_phantoms(run, seeds, directory, name):
    """Write the calibration phantoms (ENV_ORACLE); returns {seed: files} and the public record {name}.json."""
    work = run.private / 'calibration'
    work.mkdir(parents=True, exist_ok=True)
    task = {**run.base_task(), 'unit': {'unit_id': name}, 'seeds': seeds, 'output_dir': str(directory)}
    stage, result = run_stage(run.interpreter('ENV_ORACLE'), 'phantoms', task, work, name, run.cwd,
                              time.monotonic() + design.TIMEOUT_SECONDS_PER_UNIT, run.environment)
    phantoms = {}
    if stage['state'] == 'completed':
        for record, location in zip(result['public']['phantoms'], result['private']['phantoms']):
            phantoms[record['seed']] = {'image': location['image'], 'mask': location['mask'],
                                        'image_sha256': record['image_sha256'], 'mask_sha256': record['mask_sha256']}
    write_json(run.public / f'{name}.json',
               scrub({'label': LABEL, 'stage': stage, 'phantoms': (result or {}).get('public', {}).get('phantoms')},
                     run.redactions))
    return phantoms


def recorded_phantoms(run, private, seeds):
    """The first attempt's phantom files, if their stage completed and the files keep the recorded SHA-256."""
    path = run.public / 'calibration_phantoms.json'
    if not path.is_file():
        return None
    record = json.loads(path.read_text(encoding='utf-8'))
    if (record.get('stage') or {}).get('state') != 'completed' or not record.get('phantoms'):
        return None
    directory = Path(private['phantom_directory'])
    phantoms = {}
    for item in record['phantoms']:
        image = directory / f'phantom_{item["seed"]}_image.nii.gz'
        mask = directory / f'phantom_{item["seed"]}_mask.nii.gz'
        if not image.is_file() or not mask.is_file() or sha256_file(image) != item['image_sha256'] \
                or sha256_file(mask) != item['mask_sha256']:
            return None
        phantoms[item['seed']] = {'image': str(image), 'mask': str(mask), 'image_sha256': item['image_sha256'],
                                  'mask_sha256': item['mask_sha256']}
    return phantoms if sorted(phantoms) == sorted(seeds) else None


def calibrate(run, units, phantoms, ledger, starts, retry=None):
    for unit in units:
        if unit['producer'] == 'torchio' and not run.torchio['available']:
            record = skipped(unit, 'not_attempted', 'not_executed_installation', retry)
        elif unit['seed'] not in phantoms:
            record = skipped(unit, 'failed', 'phantom_unavailable', retry)
        else:
            record = execute_unit_safely(run, unit, phantoms[unit['seed']], None, starts, retry)
        emit(ledger, record)
        print(json.dumps({'unit': record['unit_id'], 'final_state': record['final_state']}), flush=True)


def effective_records(public_base, planned, phase):
    """Effective record per planned unit of one phase (first attempt and technical retries)."""
    first_name, retry_phase = ('calibration.jsonl', 'calibration') if phase == 'calibration' else ('cases.jsonl', 'cases')
    first, unreadable = read_ledger(public_base / first_name)
    retries = []
    for name in retry_ledgers(public_base, retry_phase).values():
        rows, bad = read_ledger(public_base / name)
        retries += rows
        unreadable += bad
    starts, bad = read_ledger(public_base / 'attempt_starts.jsonl')
    unreadable += bad
    try:
        merged = design.merge_attempts(planned, first, retries, [s for s in starts if s.get('phase') == phase])
    except ValueError as error:
        raise SystemExit(f'The {phase} ledgers are inconsistent: {error}')
    return merged, unreadable


def control_c3(record):
    return (((record.get('check') or {}).get('arms') or {}).get('control') or {}).get('c3')


def declarability_record(run, plan, effective, supersedes=None):
    seeds = plan['calibration_seeds']
    by_operation = {}
    for unit in plan['calibration_units']:
        by_operation.setdefault((unit['fault_class'], unit['producer']), []).append(effective[unit['unit_id']])
    operations = {}
    for (fault, producer), records in by_operation.items():
        summary = []
        for record in records:
            c3 = control_c3(record) or {}
            summary.append({'seed': record.get('seed'), 'unit_id': record.get('unit_id'),
                            'technical_retry': bool(record.get('technical_retry')),
                            'first_attempt_state': record.get('first_attempt_state'),
                            'final_state': record['final_state'], 'reason_code': record.get('reason_code'),
                            'c3_status': c3.get('status'), 'c3_reason': c3.get('reader_reason') or c3.get('reason'),
                            'declared_output_dtype': c3.get('declared_output_dtype'),
                            'violating_intensity_voxels': c3.get('violating_intensity_voxels'),
                            'violating_roi_voxels': c3.get('violating_roi_voxels'),
                            'ambiguous_intensity_voxels': c3.get('ambiguous_intensity_voxels'),
                            'ambiguous_roi_voxels': c3.get('ambiguous_roi_voxels'),
                            'max_intensity_error': c3.get('max_intensity_error'),
                            'max_corner_error_mm': c3.get('max_corner_error_mm'),
                            'default_writer_reader': {key: value for key, value in
                                                      ((((record.get('check') or {}).get('arms') or {}).get('control')
                                                        or {}).get('default_writer_reader') or {}).items()
                                                      if key != 'headers'} or None})
        if producer == 'torchio' and not run.torchio['available']:
            state, ok = 'not_executed_installation', None
        else:
            state = design.calibration_state([{'final_state': r['final_state'], 'c3': control_c3(r)} for r in records],
                                             expected_phantoms=len(seeds))
            ok = {'declarable': True, 'not_declarable': False}.get(state)
        operations[f'{fault}:{producer}'] = {'fault_class': fault, 'producer': producer, 'declarable': ok, 'state': state,
                                             'phantoms': summary}
    return {'schema': 'radaccord-revision-e3-declarability-2', 'label': LABEL, 'experiment': EXPERIMENT,
            'rule': 'declarable if and only if the standalone check returns satisfied, or indeterminate with 0 '
                    'violating voxels, for the correct-usage control on all 5 phantoms; tolerances unchanged',
            'calibration_incomplete_rule': design.CALIBRATION_INCOMPLETE_RULE,
            'correction_policy': design.CORRECTION_POLICY,
            'calibration_seeds': seeds, 'written_utc': now(), 'operations': operations, 'torchio': run.torchio,
            'supersedes': supersedes}


def finish_calibration(run, plan, state, name):
    """Declarability from every calibration record (first attempt and retries); sets the run state."""
    effective, unreadable = effective_records(run.public, plan['calibration_units'], 'calibration')
    previous = state.get('declarability_file') or ('declarability.json' if (run.public / 'declarability.json').is_file()
                                                   else None)
    supersedes = None if previous is None else {'file': previous, 'sha256': sha256_file(run.public / previous)}
    declarability = declarability_record(run, plan, effective, supersedes)
    declarability['unreadable_ledger_lines'] = unreadable
    write_json(run.public / name, scrub(declarability, run.redactions))
    incomplete = sorted(key for key, value in declarability['operations'].items()
                        if value['state'] == 'calibration_incomplete')
    state.update(state='calibration_incomplete' if incomplete else 'calibration_complete', utc=now(),
                 calibration_finished_utc=now(), declarability_file=name,
                 declarability_sha256=sha256_file(run.public / name), calibration_incomplete_operations=incomplete)
    write_state(run.private, state)
    print(json.dumps({'declarability': {key: value['state'] for key, value in declarability['operations'].items()}},
                     indent=1), flush=True)
    return declarability, incomplete


def run_clinical_units(run, plan, private, declarability, units, ledger, starts, retry=None):
    sources = private['sources']
    for unit in units:
        operation = declarability['operations'].get(f'{unit["fault_class"]}:{unit["producer"]}', {})
        if unit['a_priori_state'] == 'not_constructible':
            record = skipped(unit, 'not_constructible', unit['a_priori_reason'], retry)
        elif unit['producer'] == 'torchio' and not run.torchio['available']:
            record = skipped(unit, 'not_attempted', 'not_executed_installation', retry)
        elif operation.get('state') == 'calibration_incomplete':
            record = skipped(unit, 'not_attempted', 'calibration_incomplete', retry)
        elif operation.get('state') != 'declarable':
            record = skipped(unit, 'not_declarable', 'calibration_' + str(operation.get('state')), retry)
        else:
            if unit['source_scope'] == 'full_volume':
                location = sources['full_volumes'][unit['source_id']]
                partner_location = sources['full_volumes'][unit['partner_id']]
                volumes = {item['id']: item for item in plan['sources']['full_volumes']}
                source = {**location, 'image_sha256': volumes[unit['source_id']]['image_sha256'],
                          'mask_sha256': volumes[unit['source_id']]['mask_sha256']}
                partner = {'mask': partner_location['mask'], 'mask_sha256': volumes[unit['partner_id']]['mask_sha256']}
            else:
                crops = {item['id']: item for item in plan['sources']['crops']}
                source = {**sources['crops'][unit['source_id']], 'image_sha256': crops[unit['source_id']]['image_sha256'],
                          'mask_sha256': crops[unit['source_id']]['mask_sha256']}
                partner = None
            record = execute_unit_safely(run, unit, source, partner, starts, retry)
        emit(ledger, record)
        print(json.dumps({'unit': record['unit_id'], 'final_state': record['final_state'],
                          'c4_state': record.get('c4_state')}), flush=True)


def restore_control_outputs(run, plan, effective):
    """Control candidates of completed control units, for the activity of fault units run by a technical retry."""
    for unit in plan['units']:
        row = effective[unit['unit_id']]
        if unit['role'] != 'control' or row.get('final_state') != 'completed':
            continue
        files = (((row.get('production') or {}).get('arms') or {}).get('control') or {}).get('candidate') or {}
        work = run.private / 'units' / row['unit_id'] / 'control'
        run.control_outputs[(unit['phase'], unit['fault_class'], unit['producer'], unit['source_id'])] = {
            'arm': 'control', 'image': str(work / 'candidate_image.nii.gz'), 'mask': str(work / 'candidate_mask.nii.gz'),
            'image_sha256': files.get('image_sha256'), 'mask_sha256': files.get('mask_sha256')}


def stray_files(run):
    return sorted(path.relative_to(run.cwd).as_posix() for path in run.cwd.rglob('*')) if run.cwd.exists() else []


def public_record_hashes(public_base):
    return {path.name: sha256_file(path) for path in sorted(public_base.iterdir())
            if path.is_file() and path.name != 'run_record.json'}


def finalize_run(run, plan, private, state, public_preflight, binding):
    """run_record.json after the last clinical unit (first attempt or technical retry)."""
    stray = stray_files(run)
    clinical, unreadable_clinical = effective_records(run.public, plan['units'], 'clinical')
    calibration, unreadable_calibration = effective_records(run.public, plan['calibration_units'], 'calibration')
    counts = {}
    for row in clinical.values():
        counts[row['final_state']] = counts.get(row['final_state'], 0) + 1
    write_json(run.private / 'execution_private.json', {'schema': 'radaccord-revision-execution-private-1',
                                                        'experiment': EXPERIMENT, 'working_directory': str(run.cwd),
                                                        'stray_files_in_working_directory': stray,
                                                        'interpreters': private['interpreters']}, exclusive=False)
    first_rows, _ = read_ledger(run.public / 'cases.jsonl')
    record = {'schema': 'radaccord-revision-run-record-2', 'protocol_id': public_preflight['protocol_id'],
              'experiment': EXPERIMENT, 'label': LABEL, 'protocol_section': design.PROTOCOL_SECTION,
              'mode': plan['mode'], 'revision_freeze_sha256': public_preflight['revision_freeze_sha256'],
              'code_commit': public_preflight['code_commit'],
              'code_commit_calibration': state.get('code_commit_calibration'),
              'code_files_sha256': public_preflight['code_files_sha256'],
              'e3_code_files_sha256': state['e3_code_files_sha256'],
              'harness_constants_sha256': state['harness_constants_sha256'],
              'deviations_md_sha256_at_clinical_start': public_preflight['protocol_files_sha256_now'][
                  'protocol/revision_2026-12/DEVIATIONS.md'],
              'calibration_started_utc': state.get('started_utc'), 'clinical_started_utc': state.get('clinical_started_utc'),
              'finished_utc': now(), 'plan_sha256': binding['plan_sha256'],
              'declarability_file': state['declarability_file'], 'declarability_sha256': state['declarability_sha256'],
              'calibration_ledger_sha256': sha256_file(run.public / 'calibration.jsonl'),
              'cases_ledger_sha256': sha256_file(run.public / 'cases.jsonl') if (run.public / 'cases.jsonl').is_file()
              else None,
              'attempt_starts_sha256': sha256_file(run.public / 'attempt_starts.jsonl'),
              'public_records_sha256': public_record_hashes(run.public),
              'planned_units': len(plan['units']), 'first_attempt_records': len(first_rows),
              'effective_records': sum(row['final_state'] not in ('started_without_record', 'unstarted')
                                       for row in clinical.values()),
              'calibration_units': len(plan['calibration_units']),
              'calibration_effective_records': sum(row['final_state'] not in ('started_without_record', 'unstarted')
                                                   for row in calibration.values()),
              'final_states': counts, 'torchio': run.torchio,
              'torchio_recheck_before_clinical': state.get('torchio_recheck_before_clinical'),
              'timeout_seconds_per_unit': design.TIMEOUT_SECONDS_PER_UNIT,
              'technical_retries': state.get('technical_retries', []),
              'accepted_incomplete_calibration': state.get('accepted_incomplete_calibration', False),
              'calibration_incomplete_operations': state.get('calibration_incomplete_operations', []),
              'unreadable_ledger_lines': unreadable_clinical + unreadable_calibration,
              'redacted_public_strings': run.redactions.get('redacted_strings', 0),
              'stray_files_in_working_directory': len(stray), 'preflight_passed': public_preflight.get('passed'),
              'concurrency': 'one unit at a time; stages of a unit run sequentially, each in a fresh process'}
    write_json(run.public / 'run_record.json', scrub(record, run.redactions))
    state.update(state='complete', finished_utc=record['finished_utc'])
    write_state(run.private, state)
    print(json.dumps({'final_states': counts, 'stray_files': len(stray)}, indent=1), flush=True)


def verify_bound_records(run, state, require_declarability):
    """Gates of --continue-run and --technical-retry; they write nothing."""
    binding = json.loads((run.public / 'plan_binding.json').read_text(encoding='utf-8'))
    plan_sha256 = sha256_file(run.public / 'plan.json')
    if plan_sha256 != binding['plan_sha256'] or plan_sha256 != state['plan_sha256']:
        raise SystemExit('The plan changed after it was hashed.')
    if sha256_file(run.private / 'plan_private.json') != binding['private_plan_sha256']:
        raise SystemExit('The private plan changed after it was hashed.')
    if require_declarability and sha256_file(run.public / state['declarability_file']) != state['declarability_sha256']:
        raise SystemExit('The declarability record changed after it was hashed.')
    current = e3_code_hashes()
    if current != state['e3_code_files_sha256']:
        changed = sorted(name for name in CODE_FILES if current.get(name) != state['e3_code_files_sha256'].get(name))
        raise SystemExit('The E3 code differs from the code of the calibration phase (' + ', '.join(changed) + '). '
                         + design.CORRECTION_POLICY)
    if harness_constants_sha256() != state['harness_constants_sha256']:
        raise SystemExit('The revision-harness constants used by E3 changed after the calibration phase.')
    verify_frozen_inputs()
    plan = json.loads((run.public / 'plan.json').read_text(encoding='utf-8'))
    private = json.loads((run.private / 'plan_private.json').read_text(encoding='utf-8'))
    run.c4_configurations = plan['c4_configurations']
    return binding, plan, private


def recheck_torchio(run, state):
    """Section 1.3: ENV_TORCHIO keeps the inventory recorded at the first invocation."""
    recorded = state['torchio']
    if not recorded.get('available'):
        return recorded, None
    current, _ = probe_torchio(run)
    recorded_inventory = (recorded.get('inventory') or {}).get('inventory_sha256')
    current_inventory = (current.get('inventory') or {}).get('inventory_sha256')
    if not current.get('available') or current.get('versions') != recorded.get('versions') or \
            (recorded_inventory or current_inventory) and current_inventory != recorded_inventory:
        raise SystemExit('ENV_TORCHIO differs from the environment recorded at the first invocation (Section 1.3).')
    return recorded, {'rechecked_utc': current['checked_utc'], 'inventory_sha256': current_inventory,
                      'equal_to_first_invocation': True}


def parse_args():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--roots', required=True, type=Path)
    parser.add_argument('--clinical', action='store_true', help='The single-use study run (frozen inputs).')
    parser.add_argument('--selftest-dir', type=Path, help='Self-test output folder under REVPRIV/selftest/.')
    parser.add_argument('--selftest-inputs', type=Path, help='Self-test input manifest (synthetic images only).')
    parser.add_argument('--verify-inputs-only', action='store_true',
                        help='Dry run: preflight, SHA-256 of every input, TorchIO probe and smoke test, plan in memory; '
                             'writes no E3 record and starts no worker on study inputs.')
    parser.add_argument('--continue-run', action='store_true', help='Run the clinical units after calibration.')
    parser.add_argument('--no-pause', action='store_true',
                        help='Run calibration and clinical units in one invocation (when calibration is complete).')
    parser.add_argument('--accept-incomplete-calibration', action='store_true',
                        help='With --continue-run: run although some operations are calibration_incomplete; their '
                             'clinical units are recorded as not_attempted (reason calibration_incomplete).')
    parser.add_argument('--technical-retry', metavar='REASON',
                        help='After an interruption: run the units without a ledger record once more (labelled).')
    parser.add_argument('--torchio-installation-record', type=Path,
                        help='Private record of a failed ENV_TORCHIO installation attempt (clinical first invocation).')
    args = parser.parse_args()
    selftest_flags = (args.selftest_dir is not None, args.selftest_inputs is not None)
    if any(selftest_flags) and not all(selftest_flags):
        parser.error('--selftest-dir and --selftest-inputs are given together or not at all.')
    if args.clinical == all(selftest_flags):
        parser.error('Give exactly one mode: --clinical, or --selftest-dir with --selftest-inputs.')
    actions = [args.verify_inputs_only, args.continue_run, args.technical_retry is not None]
    if sum(actions) > 1:
        parser.error('--verify-inputs-only, --continue-run and --technical-retry exclude each other.')
    if args.no_pause and any(actions):
        parser.error('--no-pause belongs to the first invocation only.')
    if args.accept_incomplete_calibration and not args.continue_run:
        parser.error('--accept-incomplete-calibration belongs to --continue-run.')
    if args.torchio_installation_record is not None and (args.continue_run or args.technical_retry is not None):
        parser.error('--torchio-installation-record belongs to the first invocation.')
    return args


def run_preflight(args, selftest):
    required = [HERE / name for name in CODE_FILES]
    passed, public, private = preflight(args.roots, EXPERIMENT, list(CHECKED_ENVIRONMENTS),
                                        required_files=[] if selftest else required)
    print(json.dumps({'preflight_passed': passed, 'checks': public['checks'], 'selftest': selftest}, indent=1),
          flush=True)
    return passed, public, private


def first_invocation(args, roots, public_base, private_base, selftest):
    prior = prior_attempt_entries(public_base, private_base)
    if prior:
        raise SystemExit('The E3 output folders already hold a first attempt (' + ', '.join(prior[:5]) +
                         '); E3 is never re-run over a first attempt.')
    passed, public_preflight, private_preflight = run_preflight(args, selftest)
    refusals = []
    if not passed and not selftest:
        if not args.verify_inputs_only:
            name = record_failed_preflight(public_base, private_base, 'preflight_failed', public_preflight,
                                           private_preflight)
            raise SystemExit(f'Preflight failed; E3 was not started (recorded as {name}; no unit was attempted, so a '
                             'later invocation may start E3).')
        refusals.append('preflight failed')
    # Everything is prepared in memory first: an input that differs from its record, a TorchIO refusal or
    # any other exception here stops the launcher before any E3 record is written or any study worker starts.
    run = Run(args, roots, public_base, private_base, selftest)
    started = now()
    code_hashes, constants_sha256 = e3_code_hashes(), harness_constants_sha256()
    torchio, torchio_private = probe_torchio(run)
    refusal, torchio_public_extra, torchio_private_extra = torchio_gate(args, torchio, selftest)
    torchio.update(torchio_public_extra)
    torchio_private.update(torchio_private_extra)
    if refusal:
        refusals.append(refusal)
    if refusals and not args.verify_inputs_only:
        raise SystemExit('E3 was not started: ' + '; '.join(refusals))
    if selftest:
        crops, full, partners, not_constructible, private_sources, verification, seeds = selftest_sources(run)
        seeds = design.check_seeds(seeds, selftest=True)
    else:
        crops, full, partners, not_constructible, private_sources, verification = clinical_sources(run)
        seeds = design.check_seeds(design.CALIBRATION_SEEDS, selftest=False)
    if torchio['available']:
        torchio['smoke_test'] = torchio_smoke_test(run)
        if not torchio['smoke_test']['passed']:
            refusals.append('the TorchIO smoke test on synthetic inputs did not complete; fix the producer before E3 '
                            'starts (no E3 record exists yet)')
    plan, private = build_plan(run, crops, full, partners, not_constructible, seeds, private_sources, code_hashes,
                               constants_sha256)
    run.c4_configurations = plan['c4_configurations']
    if args.verify_inputs_only:
        print(json.dumps({'dry_run': True, 'written': False, 'inputs_verified': verification,
                          'torchio': {key: torchio.get(key) for key in ('available', 'reason_code', 'versions',
                                                                        'smoke_test')},
                          'planned_units': len(plan['units']), 'counts': plan['counts'],
                          'not_constructible': sum(u['a_priori_state'] == 'not_constructible' for u in plan['units']),
                          'calibration_units': len(plan['calibration_units']),
                          'calibration_seeds': plan['calibration_seeds'], 'refusals': refusals}, indent=1), flush=True)
        if refusals:
            raise SystemExit('The real invocation would refuse: ' + '; '.join(refusals))
        return
    if refusals:
        raise SystemExit('E3 was not started: ' + '; '.join(refusals))
    write_json(public_base / 'preflight.json', public_preflight)
    write_json(private_base / 'preflight_private.json', private_preflight)
    run.cwd.mkdir(parents=True, exist_ok=True)
    write_json(public_base / 'environment_torchio.json', scrub({'label': LABEL, **torchio}, run.redactions))
    write_json(private_base / 'environment_torchio_private.json', torchio_private)
    write_json(public_base / 'input_verification.json', {'label': LABEL, 'verified_utc': now(),
                                                         'sha256_equal_to_records': verification})
    binding = write_plan(run, plan, private)
    run.torchio = torchio
    state = {'state': 'calibration_started', 'utc': now(), 'started_utc': started, 'mode': plan['mode'],
             'code_commit_calibration': public_preflight['code_commit'], 'e3_code_files_sha256': code_hashes,
             'harness_constants_sha256': constants_sha256, 'torchio': torchio,
             'plan_sha256': binding['plan_sha256'], 'private_plan_sha256': binding['private_plan_sha256'],
             'technical_retries': []}
    write_state(private_base, state)
    phantoms = run_phantoms(run, plan['calibration_seeds'], Path(private['phantom_directory']), 'calibration_phantoms')
    with (public_base / 'calibration.jsonl').open('x', encoding='utf-8', newline='\n') as ledger, \
            (public_base / 'attempt_starts.jsonl').open('x', encoding='utf-8', newline='\n') as starts:
        calibrate(run, plan['calibration_units'], phantoms, ledger, starts)
    declarability, incomplete = finish_calibration(run, plan, state, 'declarability.json')
    if incomplete:
        raise SystemExit('Calibration is incomplete for ' + ', '.join(incomplete) + '; the run stops here. '
                         + design.CALIBRATION_INCOMPLETE_RULE)
    if not args.no_pause:
        print('Calibration complete; read declarability.json, then run again with --continue-run.', flush=True)
        return
    start_clinical(run, plan, private, declarability, state, binding, public_preflight, private_preflight=None)


def start_clinical(run, plan, private, declarability, state, binding, public_preflight, private_preflight):
    state.update(state='clinical_started', clinical_started_utc=now(), code_commit_clinical=public_preflight['code_commit'])
    write_state(run.private, state)
    if private_preflight is not None:
        write_json(run.public / 'preflight_continue.json', public_preflight)
        write_json(run.private / 'preflight_continue_private.json', private_preflight)
    with (run.public / 'cases.jsonl').open('x', encoding='utf-8', newline='\n') as ledger, \
            open_append(run.public / 'attempt_starts.jsonl') as starts:
        run_clinical_units(run, plan, private, declarability, plan['units'], ledger, starts)
    finalize_run(run, plan, private, state, public_preflight, binding)


def continue_run(args, roots, public_base, private_base, selftest):
    state = read_state(private_base)
    if state is None:
        raise SystemExit('No E3 run is waiting after calibration.')
    if state['state'] == 'calibration_incomplete' and not args.accept_incomplete_calibration:
        raise SystemExit('Calibration is incomplete for ' + ', '.join(state.get('calibration_incomplete_operations', []))
                         + '; continue only with --accept-incomplete-calibration. ' + design.CALIBRATION_INCOMPLETE_RULE)
    if state['state'] not in ('calibration_complete', 'calibration_incomplete'):
        raise SystemExit(f'The E3 run is in the state {state["state"]}; --continue-run starts the clinical units only '
                         'after calibration, and E3 is never resumed or repeated (after an interruption see '
                         '--technical-retry).')
    passed, public_preflight, private_preflight = run_preflight(args, selftest)
    if not passed and not selftest:
        name = record_failed_preflight(public_base, private_base, 'preflight_continue_failed', public_preflight,
                                       private_preflight)
        raise SystemExit(f'Preflight failed (recorded as {name}); no clinical unit was started and the run still waits '
                         'after calibration.')
    run = Run(args, roots, public_base, private_base, selftest)
    binding, plan, private = verify_bound_records(run, state, require_declarability=True)
    starts, _ = read_ledger(public_base / 'attempt_starts.jsonl')
    if any(start.get('phase') == 'clinical' for start in starts):
        raise SystemExit('A clinical unit was already started; E3 is never resumed (after an interruption see '
                         '--technical-retry).')
    run.torchio, recheck = recheck_torchio(run, state)
    declarability = json.loads((public_base / state['declarability_file']).read_text(encoding='utf-8'))
    state.update(torchio_recheck_before_clinical=recheck,
                 accepted_incomplete_calibration=state['state'] == 'calibration_incomplete')
    start_clinical(run, plan, private, declarability, state, binding, public_preflight, private_preflight)


def technical_retry(args, roots, public_base, private_base, selftest):
    reason = (args.technical_retry or '').strip()
    if not reason:
        raise SystemExit('--technical-retry needs the reason: the infrastructure failure (for example a host restart).')
    state = read_state(private_base)
    if state is None or state['state'] not in ('calibration_started', 'calibration_incomplete', 'clinical_started'):
        raise SystemExit('A technical retry follows an interruption only (state calibration_started or clinical_started, '
                         'or calibration units never attempted because the phantoms were unavailable).')
    passed, public_preflight, private_preflight = run_preflight(args, selftest)
    if not passed and not selftest:
        name = record_failed_preflight(public_base, private_base, 'preflight_retry_failed', public_preflight,
                                       private_preflight)
        raise SystemExit(f'Preflight failed (recorded as {name}); nothing was run.')
    run = Run(args, roots, public_base, private_base, selftest)
    phase = 'clinical' if state['state'] == 'clinical_started' else 'calibration'
    binding, plan, private = verify_bound_records(run, state, require_declarability=phase == 'clinical')
    run.torchio, recheck = recheck_torchio(run, state)
    if phase == 'clinical' and (public_base / 'run_record.json').is_file():
        state.update(state='complete')
        write_state(private_base, state)
        raise SystemExit('The run record exists; the clinical phase is complete and nothing is retried.')
    planned = plan['calibration_units'] if phase == 'calibration' else plan['units']
    effective, _ = effective_records(public_base, planned, phase)
    eligible = ('started_without_record', 'unstarted')
    waiting = [unit for unit in planned if effective[unit['unit_id']]['final_state'] in eligible or
               (phase == 'calibration' and effective[unit['unit_id']].get('reason_code') in design.RETRYABLE_REASONS)]
    if state['state'] == 'calibration_incomplete' and not waiting:
        raise SystemExit('Calibration is incomplete through recorded unit outcomes; recorded failures and timeouts are '
                         'never retried (continue with --continue-run --accept-incomplete-calibration).')
    number = len(state.get('technical_retries', [])) + 1
    first_states = {unit['unit_id']: (effective[unit['unit_id']]['final_state'] if effective[unit['unit_id']][
        'final_state'] in eligible else effective[unit['unit_id']]['final_state'] + ':' +
        str(effective[unit['unit_id']].get('reason_code'))) for unit in waiting}
    retry = {'number': number, 'first_attempt_states': first_states}
    record = {'schema': 'radaccord-revision-e3-technical-retry-1', 'label': LABEL, 'experiment': EXPERIMENT,
              'retry_number': number, 'phase': phase, 'reason': reason, 'utc': now(), 'rule': design.TECHNICAL_RETRY_RULE,
              'code_commit': public_preflight['code_commit'], 'e3_code_files_equal_to_calibration_phase': True,
              'preflight_passed': passed, 'torchio_recheck': recheck,
              'units': [{'unit_id': unit['unit_id'], 'retry_unit_id': design.retry_unit_id(unit['unit_id'], number),
                         'first_attempt_state': first_states[unit['unit_id']]} for unit in waiting]}
    write_json(public_base / f'technical_retry_{number}.json', scrub(record, run.redactions))
    write_json(public_base / f'preflight_retry_{number}.json', public_preflight)
    write_json(private_base / f'preflight_retry_{number}_private.json', private_preflight)
    state.setdefault('technical_retries', []).append({'number': number, 'phase': phase, 'utc': record['utc'],
                                                      'units': len(waiting), 'record': f'technical_retry_{number}.json'})
    write_state(private_base, state)
    run.cwd.mkdir(parents=True, exist_ok=True)
    if phase == 'calibration':
        phantoms = recorded_phantoms(run, private, plan['calibration_seeds'])
        if phantoms is None and waiting:
            phantoms = run_phantoms(run, plan['calibration_seeds'],
                                    run.private / 'calibration' / f'phantoms_retry_{number}',
                                    f'calibration_phantoms_retry_{number}')
        if waiting:
            with (public_base / f'calibration_retry_{number}.jsonl').open('x', encoding='utf-8', newline='\n') as ledger, \
                    open_append(public_base / 'attempt_starts.jsonl') as starts:
                calibrate(run, waiting, phantoms or {}, ledger, starts, retry)
        name = 'declarability.json' if not (public_base / 'declarability.json').is_file() \
            else f'declarability_retry_{number}.json'
        _, incomplete = finish_calibration(run, plan, state, name)
        print('Technical retry of the calibration finished' + (' (calibration incomplete for ' + ', '.join(incomplete)
                                                               + ')' if incomplete else '') +
              '; read the declarability record, then run again with --continue-run.', flush=True)
        return
    declarability = json.loads((public_base / state['declarability_file']).read_text(encoding='utf-8'))
    restore_control_outputs(run, plan, effective)
    if waiting:
        with (public_base / f'cases_retry_{number}.jsonl').open('x', encoding='utf-8', newline='\n') as ledger, \
                open_append(public_base / 'attempt_starts.jsonl') as starts:
            run_clinical_units(run, plan, private, declarability, waiting, ledger, starts, retry)
    finalize_run(run, plan, private, state, public_preflight, binding)


def main():
    args = parse_args()
    roots = json.loads(args.roots.read_text(encoding='utf-8'))
    selftest = args.selftest_dir is not None
    revpriv = Path(roots['roots']['REVPRIV']).resolve()
    if selftest:
        base = args.selftest_dir.resolve()
        if (revpriv / 'selftest') not in base.parents:
            raise SystemExit('Self-test output must lie under REVPRIV/selftest/.')
        public_base, private_base = base / 'public' / EXPERIMENT, base / 'private' / EXPERIMENT
    else:
        public_base, private_base = ROOT / 'results' / 'revision_2026_12' / EXPERIMENT, revpriv / EXPERIMENT
    if args.continue_run:
        continue_run(args, roots, public_base, private_base, selftest)
    elif args.technical_retry is not None:
        technical_retry(args, roots, public_base, private_base, selftest)
    else:
        first_invocation(args, roots, public_base, private_base, selftest)


if __name__ == '__main__':
    main()
