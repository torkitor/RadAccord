"""E3 stage worker: one fresh process per stage of a unit (REVISION_PROTOCOL.md Sections 1.5 and 8).

    <interpreter> -I -B -X utf8 e3_worker.py --stage STAGE --task TASK.json --result RESULT.json

Stages and environments:
  phantoms  ENV_ORACLE   write the calibration phantoms with physical_contracts.phantom/write_frame
  producer  per producer run the library calls of one unit (control and/or fault arm) and write
                         the candidate NIfTI files (producers/*.py)
  check     ENV_ORACLE   activity, C1, C2, C3, the decoder record and, for MONAI, the readers' verdict
                         on the default-writer files (e3_checks.py)
  c4        ENV_PYR      RadAccord native wrapper audit_pyradiomics (identity) on the candidate files of
                         exactly one arm: one native extraction per fresh process (Section 1.5 item 3)
  selftest_sleep, selftest_fail: refuse to run unless the task is a self-test task; they exercise the
                         launcher's timeout and failure handling.
Every stage verifies the SHA-256 of the files it reads. The check and C4 stages verify the evaluated
checker files against the revision freeze record, and import radaccord from this repository (the
location is recorded and must lie inside it). One native thread (environment variables set below;
SimpleITK and torch thread counts are set where those libraries are imported).
The result file holds a path-free "public" record and a "private" record; the launcher publishes
only the former. This file must stay compatible with Python 3.10 (ENV_PYR).
"""
import argparse
from copy import deepcopy
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import platform
import sys
import time
import traceback

for _variable in ('OMP_NUM_THREADS', 'OPENBLAS_NUM_THREADS', 'MKL_NUM_THREADS', 'NUMEXPR_NUM_THREADS',
                  'ITK_GLOBAL_DEFAULT_NUMBER_OF_THREADS'):
    os.environ[_variable] = '1'

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
import e3_design as design  # noqa: E402

FROZEN_SCRIPTS_SHA256 = {
    'scripts/run_sampling_study.py': 'ef8c820bd7c87f918173d87ddf235496df6c121c75fffc8351b9a4e9582b9d6e',
}
PRODUCER_MODULES = {'sitk': 'sitk_producer', 'sitk_nibabel': 'sitk_producer', 'sitk_file_io': 'sitk_producer',
                    'nibabel': 'nibabel_producer', 'nibabel_processing': 'nibabel_producer',
                    'scipy_ndimage': 'scipy_producer', 'monai': 'monai_producer', 'torchio': 'torchio_producer'}


def now():
    return datetime.now(timezone.utc).isoformat()


def sha256_file(path):
    digest = hashlib.sha256()
    with Path(path).open('rb') as stream:
        for block in iter(lambda: stream.read(8 * 1024 * 1024), b''):
            digest.update(block)
    return digest.hexdigest()


def verify(path, expected, role):
    if sha256_file(path) != expected:
        raise ValueError(f'The {role} file differs from its recorded SHA-256.')


def checker_gate(task):
    """Section 1.2: the revision freeze record and the evaluated checker files have their frozen hashes."""
    freeze_path = ROOT / 'protocol' / 'revision_2026-12' / 'revision_freeze.json'
    if sha256_file(freeze_path) != task['revision_freeze_sha256']:
        raise ValueError('The revision freeze record differs from the frozen record.')
    files = json.loads(freeze_path.read_text(encoding='utf-8'))['evaluated_checker_files_in_CLONE']['files_sha256']
    package = {'radaccord/' + path.name for path in (ROOT / 'radaccord').glob('*.py')}
    if not package <= files.keys() or any(sha256_file(ROOT / relative) != expected for relative, expected in files.items()):
        raise ValueError('An evaluated checker file differs from the revision freeze.')
    return {'files_checked': len(files), 'all_equal': True}


def frozen_script_gate():
    for relative, expected in FROZEN_SCRIPTS_SHA256.items():
        if sha256_file(ROOT / relative) != expected:
            raise ValueError('A frozen script differs from its recorded SHA-256.')
    return {'files_checked': len(FROZEN_SCRIPTS_SHA256), 'all_equal': True}


def import_radaccord():
    sys.path.insert(0, str(ROOT))
    import radaccord
    path = Path(radaccord.__file__).resolve()
    if ROOT not in path.parents:
        raise ValueError('radaccord was imported from outside the repository.')
    return {'radaccord_version': radaccord.__version__, 'relative_path': path.relative_to(ROOT).as_posix(),
            'inside_repository': True}


def add_frozen_paths():
    for path in (ROOT / 'software', ROOT / 'scripts', ROOT):
        if str(path) not in sys.path:
            sys.path.insert(0, str(path))


def environment_record():
    return {'python': platform.python_version(), 'executable_name': Path(sys.executable).name,
            'threads': {key: os.environ.get(key) for key in ('OMP_NUM_THREADS', 'OPENBLAS_NUM_THREADS', 'MKL_NUM_THREADS',
                                                             'NUMEXPR_NUM_THREADS',
                                                             'ITK_GLOBAL_DEFAULT_NUMBER_OF_THREADS')},
            'pythondontwritebytecode': os.environ.get('PYTHONDONTWRITEBYTECODE'),
            'cuda_visible_devices': os.environ.get('CUDA_VISIBLE_DEVICES'),
            'dont_write_bytecode': sys.dont_write_bytecode, 'isolated': bool(sys.flags.isolated)}


def stage_phantoms(task):
    public = {'checker': checker_gate(task)}
    add_frozen_paths()
    from physical_contracts import phantom, write_frame
    from producers import common
    seeds = design.check_seeds(task['seeds'], task['selftest'])
    directory = Path(task['output_dir'])
    records, private = [], []
    for seed in seeds:
        frame = phantom(seed)
        image_path, mask_path = write_frame(frame, directory, f'phantom_{seed}')
        records.append({'seed': seed, 'image_sha256': common.sha256_file(image_path),
                        'mask_sha256': common.sha256_file(mask_path), 'shape': list(frame.data.shape),
                        'affine_ras': frame.affine.tolist(), 'roi_voxels': int((frame.mask == frame.label).sum())})
        private.append({'seed': seed, 'image': str(image_path), 'mask': str(mask_path)})
    public['phantoms'] = records
    public['generator'] = 'software/physical_contracts.phantom(seed); written with physical_contracts.write_frame'
    return common.json_safe(public), {'phantoms': private}


def stage_producer(task):
    unit = task['unit']
    source = task['source']
    verify(source['image'], source['image_sha256'], 'source image')
    verify(source['mask'], source['mask_sha256'], 'source mask')
    partner_mask = None
    public = {'producer': unit['producer'], 'fault_class': unit['fault_class'], 'arms': {}}
    if unit['producer'] == 'sitk' and unit['fault_class'] == 'F1':
        # run_sampling_study imports radaccord_sampling and software/*.py: verify them before import.
        public['checker'] = checker_gate(task)
        public['frozen_scripts'] = frozen_script_gate()
        add_frozen_paths()
    from producers import common
    if unit['fault_class'] == 'F6' and any(arm['arm'] == 'fault' for arm in task['arms']):
        # Only the fault arm uses another subject's mask (the calibration control has no partner).
        partner = task['partner']
        verify(partner['mask'], partner['mask_sha256'], 'partner mask')
        import nibabel as nib
        own, other = nib.load(str(source['image'])), nib.load(str(partner['mask']))
        same_shape = tuple(own.shape) == tuple(other.shape)
        displacement = common.corner_error(own.affine, other.affine, own.shape) if same_shape else None
        exact = same_shape and bool((own.affine == other.affine).all())
        public['partner_geometry'] = {'partner_id': unit['partner_id'], 'same_shape': same_shape,
                                      'affine_exactly_equal': exact, 'max_corner_difference_mm': displacement}
        if not same_shape or displacement > design.GEOMETRY_TOLERANCE_MM:
            raise ValueError('partner_geometry_not_identical')
        partner_mask = partner['mask']
    module = __import__('producers.' + PRODUCER_MODULES[unit['producer']], fromlist=['produce'])
    for arm in task['arms']:
        started, t0 = now(), time.perf_counter()
        record = module.produce(unit['fault_class'], arm['arm'], source, arm['out_image'], arm['out_mask'],
                                partner_mask=partner_mask, producer=unit['producer'])
        seconds = time.perf_counter() - t0
        record = common.json_safe(record)
        record['candidate'] = common.json_safe(common.candidate_files_record(arm['out_image'], arm['out_mask']))
        record.update(started_utc=started, finished_utc=now(), producer_seconds=seconds)
        public['arms'][arm['arm']] = record
    return public, {}


def stage_check(task):
    public = {'checker': checker_gate(task), 'frozen_scripts': frozen_script_gate()}
    add_frozen_paths()
    public['imports'] = import_radaccord()
    import e3_checks
    unit = task['unit']
    source = task['source']
    verify(source['image'], source['image_sha256'], 'source image')
    verify(source['mask'], source['mask_sha256'], 'source mask')
    source_paths = (source['image'], source['mask'])
    candidates, default_writers = {}, {}
    for arm in task['arms']:
        verify(arm['image'], arm['image_sha256'], 'candidate image')
        verify(arm['mask'], arm['mask_sha256'], 'candidate mask')
        candidates[arm['arm']] = (arm['image'], arm['mask'])
        if arm.get('default_writer'):
            files = arm['default_writer']
            verify(files['image'], files['image_sha256'], 'default-writer image')
            verify(files['mask'], files['mask_sha256'], 'default-writer mask')
            default_writers[arm['arm']] = (files['image'], files['mask'])
    control_paths = None
    if 'fault' in candidates:
        if unit['fault_class'] == 'F6':
            control_paths = candidates.get('control')
        elif task.get('control_candidate'):
            reference = task['control_candidate']
            verify(reference['image'], reference['image_sha256'], 'control candidate image')
            verify(reference['mask'], reference['mask_sha256'], 'control candidate mask')
            control_paths = (reference['image'], reference['mask'])
    public['arms'], private = {}, {'c3_full': {}}
    for arm in task['arms']:
        name = arm['arm']
        record, c3_private = e3_checks.check_arm(unit['fault_class'], unit['producer'], name, source_paths,
                                                 candidates[name], control_paths if name == 'fault' else None,
                                                 default_writers.get(name))
        if name == 'fault' and control_paths is None:
            record['activity'] = {'active': None, 'reason_code': task.get('activity_unavailable_reason',
                                                                          'control_output_unavailable')}
        public['arms'][name] = record
        private['c3_full'][name] = c3_private
    return public, private


def stage_c4(task):
    if len(task['arms']) != 1:
        raise ValueError('c4_stage_needs_exactly_one_arm')  # one native extraction per fresh process
    public = {'checker': checker_gate(task)}
    public['imports'] = import_radaccord()
    from importlib.metadata import version
    import SimpleITK as sitk
    sitk.ProcessObject.SetGlobalDefaultNumberOfThreads(1)
    from radaccord.pyradiomics import audit_pyradiomics
    public['versions'] = {'pyradiomics': version('pyradiomics'), 'SimpleITK': sitk.Version_VersionString()}
    public['configuration'] = task['c4_config']
    public['arms'] = {}
    for arm in task['arms']:
        verify(arm['image'], arm['image_sha256'], 'candidate image')
        verify(arm['mask'], arm['mask_sha256'], 'candidate mask')
        t0 = time.perf_counter()
        try:
            image, mask = sitk.ReadImage(str(arm['image'])), sitk.ReadImage(str(arm['mask']))
            result = audit_pyradiomics(image, mask, config=deepcopy(task['c4_config']), label=1)
            report = result['report']
            entry = {'status': report['status'], 'feature_values': report['feature_values'],
                     'checkpoints': [{'checkpoint': item.get('checkpoint'), 'status': item.get('status'),
                                      'reason_code': item.get('reason_code'), 'reason': item.get('reason')}
                                     for item in report['checkpoints']],
                     'source_frame_sha256': (report.get('source') or {}).get('frame_sha256'),
                     'audit_elapsed_seconds': report.get('elapsed_seconds')}
        except Exception as error:  # the native extractor or the file decoding raised
            entry = {'status': 'unavailable', 'reason_code': 'native_wrapper_raised',
                     'exception_type': type(error).__name__}
        entry['seconds'] = time.perf_counter() - t0
        entry['scope'] = 'The candidate files are treated as the source; upstream faults are not observable.'
        public['arms'][arm['arm']] = entry
    return public, {}


def stage_selftest_sleep(task):
    """Self-test only: exercises the launcher's timeout handling."""
    if task.get('selftest') is not True:
        raise ValueError('selftest_stage_outside_selftest')
    time.sleep(float(task['seconds']))
    return {'slept_seconds': float(task['seconds'])}, {}


def stage_selftest_fail(task):
    """Self-test only: exercises the launcher's failure handling (exception, or exit without a record)."""
    if task.get('selftest') is not True:
        raise ValueError('selftest_stage_outside_selftest')
    if task.get('exit_without_record'):
        os._exit(7)
    raise RuntimeError('selftest_failure')


STAGES = {'phantoms': stage_phantoms, 'producer': stage_producer, 'check': stage_check, 'c4': stage_c4,
          'selftest_sleep': stage_selftest_sleep, 'selftest_fail': stage_selftest_fail}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--stage', required=True, choices=sorted(STAGES))
    parser.add_argument('--task', required=True, type=Path)
    parser.add_argument('--result', required=True, type=Path)
    args = parser.parse_args()
    task = json.loads(args.task.read_text(encoding='utf-8'))
    result = {'stage': args.stage, 'unit_id': task.get('unit', {}).get('unit_id'), 'started_utc': now(),
              'environment': environment_record()}
    t0 = time.perf_counter()
    try:
        public, private = STAGES[args.stage](task)
        result.update(completed=True, public=public, private=private)
    except Exception as error:
        result.update(completed=False, exception_type=type(error).__name__,
                      reason_code=str(error) if str(error) in ('partner_geometry_not_identical',
                                                               'c4_stage_needs_exactly_one_arm') else 'stage_exception',
                      public={}, private={'message': str(error), 'traceback': traceback.format_exc()})
    result.update(finished_utc=now(), stage_seconds=time.perf_counter() - t0)
    text = json.dumps(result, sort_keys=True, allow_nan=False, default=str) + '\n'
    temporary = args.result.with_suffix('.tmp')
    temporary.write_text(text, encoding='utf-8')
    temporary.replace(args.result)
    exit_code = 0 if result['completed'] else 3
    if result['completed'] and args.stage == 'selftest_sleep' and task.get('selftest') is True \
            and task.get('exit_code_after_record'):
        exit_code = int(task['exit_code_after_record'])  # self-test only: a complete record, then an unclean exit
    return exit_code


if __name__ == '__main__':
    raise SystemExit(main())
