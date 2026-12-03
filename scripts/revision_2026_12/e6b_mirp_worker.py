"""E6b MIRP stage (REVISION_PROTOCOL.md Section 11.2): one export, run in ENV_HIST_241 or ENV_HIST_242 through -I.

    python -I -B -X utf8 e6b_mirp_worker.py --plan-private P --plan-private-sha256 H --unit U --record R

One fresh process per export. Under -I the repository is not on sys.path, so this launcher inserts it at
the front and checks the identity the protocol requires before anything runs (Sections 1.2 and 1.3):
the revision freeze record and the evaluated checker files have their frozen SHA-256 values; radaccord
1.3.0rc1 is imported from this repository; mirp has the version of the unit and is imported from the
running environment, and its writer module (_images/generic_image.py) equals the one recorded in
results/mirp_nifti_regression/<version>.json, whose own SHA-256 is first verified against the frozen
value (Section 2); the running interpreter's package inventory equals the one bound at the freeze; the
frozen script scripts/reproduce_mirp_nifti_regression.py has SHA-256 7d7ce0ec...; the identity
declaration used here equals the one in the frozen script's text; and every file the run executes has
the SHA-256 recorded in the plan before the first worker (Section 1.4). Any failure of these checks,
including an exception while making them, is reported as identity_check_failed (exit code 3), on which
the launcher stops the run (Section 1.2).

For the unit it then:
  1. verifies the SHA-256 of the frozen source image and mask against the plan, immediately before use;
  2. reads both with NiBabel (decoded arrays, affine A) and writes the constructed input with the frozen
     _write_input (sform = qform = A_theta, codes 1, millimetres), where A_theta[:3, :3] = R A[:3, :3],
     R = _rotation(x, y, z) = Rz Ry Rx of the frozen script, and A_theta[:3, 3] = A[:3, 3]; the arrays
     are unchanged. The source mask written with header A_theta is the independent mask;
  3. exports the constructed image with MIRP's native writer exactly as the frozen script does
     (import_image(image=..., image_modality="mr")[0] -> read_image(to_numpy=False) ->
     .write(file_name="exported", file_format="nifti"));
  4. reads the export with NiBabel and calls radaccord.operators.verify_operation with the identity
     declaration of the frozen script. As in the frozen script, the source frame holds the declared
     affine (A_theta) and the candidate frame the exported image and its affine; the candidate mask is the
     independent mask, because the protocol exports only the image through MIRP. The corner error is
     also computed with the frozen _corner_error. If verify_operation raises (it returns 'unavailable'
     for the errors it anticipates), the verdict is recorded as status 'raised' with the exception type
     and the stage still completes, so that mask mapping and features do not depend on the checker.
The exported array is compared with the source array both as the frozen script does (array_exact,
by value) and bitwise (Section 12). A descriptive field records whether the (LPS) direction matrix of
the declared constructed affine is symmetric, and the corner shift that transposing it would cause (the
documented 2.4.1 defect transposes it on writing); it is a property of the declared header, not an
endpoint.
The record is path-free: files are named relative to the unit folder. Exception messages, which can
contain paths, go to the private log only.
"""
import sys

if __name__ == '__main__' and not (sys.flags.isolated and sys.dont_write_bytecode and sys.flags.utf8_mode):
    raise SystemExit('Run with python -I -B -X utf8 (Section 1.2: isolated mode, no __pycache__).')

import os  # noqa: E402

for _variable in ('OMP_NUM_THREADS', 'OPENBLAS_NUM_THREADS', 'MKL_NUM_THREADS', 'NUMEXPR_NUM_THREADS',
                  'ITK_GLOBAL_DEFAULT_NUMBER_OF_THREADS'):
    os.environ[_variable] = '1'

import argparse  # noqa: E402
from datetime import datetime, timezone  # noqa: E402
import importlib.metadata  # noqa: E402
import importlib.util  # noqa: E402
import inspect  # noqa: E402
import json  # noqa: E402
from pathlib import Path  # noqa: E402
import platform  # noqa: E402
import subprocess  # noqa: E402
import tempfile  # noqa: E402
import time  # noqa: E402
import traceback  # noqa: E402

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(ROOT))
import e6b_common as common  # noqa: E402
from preflight import harness_constants  # noqa: E402

CONSTRUCTED_IMAGE = 'constructed_image.nii.gz'
INDEPENDENT_MASK = 'independent_mask.nii.gz'
EXPORTED_NAME = 'exported'
EXPORTED_IMAGE = 'exported.nii.gz'


class StageError(Exception):
    """A unit-level failure with its final state and reason code."""

    def __init__(self, state, reason_code):
        super().__init__(reason_code)
        self.state, self.reason_code = state, reason_code


def now():
    return datetime.now(timezone.utc).isoformat()


def load_plan(path, expected_sha256, unit_name):
    data = Path(path).read_bytes()
    if common.sha256_bytes(data) != expected_sha256:
        raise StageError('failed', 'private_plan_sha256_mismatch')
    plan = json.loads(data.decode('utf-8'))
    if plan.get('schema') != common.PRIVATE_PLAN_SCHEMA:
        raise StageError('failed', 'private_plan_schema')
    if common.sha256_file(plan['public_plan_path']) != plan['public_plan_sha256']:
        raise StageError('failed', 'public_plan_sha256_mismatch')
    unit = plan['units'].get(unit_name)
    if unit is None or unit['kind'] != 'export':
        raise StageError('failed', 'unit_not_in_plan')
    return plan, unit


def load_frozen_script():
    path = ROOT/common.FROZEN_SCRIPT
    if common.sha256_file(path) != common.FROZEN_SCRIPT_SHA256:
        raise StageError('failed', 'frozen_script_sha256_mismatch')
    spec = importlib.util.spec_from_file_location('e6b_frozen_reproduce_mirp_nifti_regression', path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def probe_inventory(probe):
    with tempfile.TemporaryDirectory(prefix='radaccord_inventory_') as cwd:
        process = subprocess.run([sys.executable, '-I', '-B', '-X', 'utf8', '-c', probe], cwd=cwd, check=True,
                                 capture_output=True, text=True, encoding='utf-8')
    return json.loads(process.stdout)


def identity_checks(unit, plan):
    """Sections 1.2 and 1.3 for this process; returns (record, frozen script module)."""
    constants = harness_constants()
    freeze_path = ROOT/'protocol'/'revision_2026-12'/'revision_freeze.json'
    freeze_ok = common.sha256_file(freeze_path) == constants['REVISION_FREEZE_SHA256']
    freeze = json.loads(freeze_path.read_text(encoding='utf-8'))
    checker_files = freeze['evaluated_checker_files_in_CLONE']['files_sha256']
    package = {f'radaccord/{path.name}' for path in (ROOT/'radaccord').glob('*.py')}
    checker_ok = freeze_ok and package <= checker_files.keys() and all(
        common.sha256_file(ROOT/relative) == expected for relative, expected in checker_files.items())
    import mirp
    import radaccord
    import radaccord.operators
    from mirp._images.generic_image import GenericImage
    frozen = load_frozen_script()
    radaccord_path = Path(radaccord.__file__).resolve()
    mirp_path = Path(mirp.__file__).resolve()
    # The reference hash of the writer module is trusted only after the stored record matches its frozen SHA-256.
    stored_path = ROOT/common.STORED_REGRESSION_RECORD.format(version=unit['mirp_version'])
    stored_record_sha256 = common.sha256_file(stored_path)
    stored = json.loads(stored_path.read_text(encoding='utf-8'))
    generic_image_sha256 = common.sha256_file(inspect.getfile(GenericImage))
    expected_code = {relative: (plan.get('code_sha256') or {}).get(relative) for relative in common.RUN_CODE_FILES}
    changed_code = common.changed_files(ROOT, expected_code)
    inventory = probe_inventory(constants['INVENTORY_PROBE'])
    expected_inventory = freeze['environment_inventories_at_freeze'][unit['environment']]
    script_text = (ROOT/common.FROZEN_SCRIPT).read_text(encoding='utf-8')
    probe_shape = (11, 13, 9)
    record = {
        'python': platform.python_version(),
        'revision_freeze_sha256_frozen': freeze_ok,
        'evaluated_checker_files_frozen': checker_ok,
        'checker_files_checked': len(checker_files),
        'radaccord_version': getattr(radaccord, '__version__', None),
        'radaccord_imported_from_repository': ROOT in radaccord_path.parents,
        'radaccord_relative_path': radaccord_path.relative_to(ROOT).as_posix() if ROOT in radaccord_path.parents else None,
        'operator_checker_sha256': common.sha256_file(radaccord.operators.__file__),
        'expected_mirp_version': unit['mirp_version'],
        'mirp_version': importlib.metadata.version('mirp'),
        'mirp_imported_from_running_environment': Path(sys.prefix).resolve() in mirp_path.parents,
        'stored_regression_record_sha256': stored_record_sha256,
        'stored_regression_record_sha256_frozen':
            stored_record_sha256 == common.STORED_REGRESSION_RECORD_SHA256.get(unit['mirp_version']),
        'generic_image_module_sha256': generic_image_sha256,
        'generic_image_module_equals_stored_record': generic_image_sha256 ==
            stored['implementation_sha256']['generic_image_module'],
        'run_code_files_checked': len(expected_code),
        'run_code_files_changed': changed_code,
        'run_code_unchanged': not changed_code,
        'frozen_script_sha256': common.sha256_file(ROOT/common.FROZEN_SCRIPT),
        'frozen_verify_operation_is_radaccord': frozen.verify_operation is radaccord.operators.verify_operation,
        'identity_spec_equals_frozen_script': common.specs_identical(
            common.identity_spec(probe_shape), common.frozen_identity_spec(script_text, probe_shape)),
        'environment': unit['environment'],
        'inventory_python': inventory['python'],
        'inventory_n_packages': inventory['n_packages'],
        'inventory_sha256': inventory['inventory_sha256'],
        'inventory_equal_to_freeze': inventory['python'] == expected_inventory['python'] and
            inventory['inventory_sha256'] == expected_inventory['inventory_sha256'],
        'numpy_version': importlib.metadata.version('numpy'),
        'nibabel_version': importlib.metadata.version('nibabel'),
        'itk_version': importlib.metadata.version('itk'),
    }
    record['identity_checks_pass'] = bool(
        freeze_ok and checker_ok and record['radaccord_version'] == '1.3.0rc1'
        and record['radaccord_imported_from_repository']
        and record['operator_checker_sha256'] == common.OPERATORS_SHA256
        and record['mirp_version'] == unit['mirp_version'] and record['mirp_imported_from_running_environment']
        and record['stored_regression_record_sha256_frozen'] and record['generic_image_module_equals_stored_record']
        and record['run_code_unchanged']
        and record['frozen_script_sha256'] == common.FROZEN_SCRIPT_SHA256
        and record['frozen_verify_operation_is_radaccord'] and record['identity_spec_equals_frozen_script']
        and record['inventory_equal_to_freeze'] and plan['label_value'] == common.LABEL_VALUE)
    return record, frozen


def header_record(image):
    header = image.header
    slope, inter = image.dataobj.slope, image.dataobj.inter
    return {'dtype_on_disk': str(image.get_data_dtype()), 'shape': [int(size) for size in image.shape],
            'sform_code': int(header['sform_code']), 'qform_code': int(header['qform_code']),
            'xyzt_units': [str(unit) for unit in header.get_xyzt_units()],
            'dataobj_slope': float(slope), 'dataobj_inter': float(inter)}


def construct_and_export(unit, frozen, record):
    import nibabel as nib
    import numpy as np
    from radaccord.evidence import array_digest
    from radaccord.legacy import Frame
    from radaccord.operators import verify_operation
    from mirp.data_import.import_image import import_image
    from mirp._data_import.read_data import read_image

    directory = Path(unit['unit_dir'])
    targets = [directory/name for name in (CONSTRUCTED_IMAGE, INDEPENDENT_MASK, EXPORTED_IMAGE)]
    if not directory.is_dir() or any(target.exists() for target in targets):
        raise StageError('failed', 'unit_folder_not_new')
    source_image, source_mask = Path(unit['source_image']), Path(unit['source_mask'])
    observed = [common.sha256_file(source_image), common.sha256_file(source_mask)]
    record['source_hashes_verified'] = observed == [unit['source_image_sha256'], unit['source_mask_sha256']]
    if not record['source_hashes_verified']:
        raise StageError('failed', 'source_sha256_mismatch')
    try:
        image_nifti, mask_nifti = nib.load(str(source_image)), nib.load(str(source_mask))
        data = np.asanyarray(image_nifti.dataobj)
        mask = np.asanyarray(mask_nifti.dataobj)
        affine = np.asarray(image_nifti.affine, dtype=np.float64)
    except Exception:
        traceback.print_exc()
        raise StageError('failed', 'source_unreadable')
    shape = tuple(int(size) for size in data.shape)
    record['source'] = {'image_header': header_record(image_nifti), 'mask_header': header_record(mask_nifti),
                        'decoded_image_dtype': str(data.dtype), 'decoded_mask_dtype': str(mask.dtype),
                        'image_array_sha256': array_digest(data), 'mask_array_sha256': array_digest(mask),
                        'affine_sha256': array_digest(affine, '<f8'),
                        'image_mask_affine_corner_error_mm': frozen._corner_error(
                            affine, np.asarray(mask_nifti.affine, dtype=np.float64), shape)}
    if data.ndim != 3 or mask.shape != data.shape:
        raise StageError('not_constructible', 'source_not_three_dimensional_pair')

    # Construction (Section 11.2): A_theta[:3, :3] = R A[:3, :3]; translation and arrays unchanged.
    rotation = np.asarray(frozen._rotation(*unit['rotation_radians']), dtype=np.float64)
    constructed_affine = affine.copy()
    constructed_affine[:3, :3] = rotation@affine[:3, :3]
    frozen._write_input(data, constructed_affine, targets[0])
    frozen._write_input(mask, constructed_affine, targets[1])
    constructed, independent = nib.load(str(targets[0])), nib.load(str(targets[1]))
    constructed_data = np.asanyarray(constructed.dataobj)
    independent_mask = np.asanyarray(independent.dataobj)
    record['construction'] = {
        'rotation_radians': list(unit['rotation_radians']),
        'rotation_sha256': array_digest(rotation, '<f8'),
        'constructed_affine_sha256': array_digest(constructed_affine, '<f8'),
        'translation_unchanged': bool(np.array_equal(constructed_affine[:3, 3], affine[:3, 3])),
        'homogeneous_row_unchanged': bool(np.array_equal(constructed_affine[3], affine[3])),
        'image_header': header_record(constructed), 'mask_header': header_record(independent),
        'array_unchanged': bool(constructed_data.dtype == data.dtype
                                and np.array_equal(constructed_data, data, equal_nan=True)),
        'mask_unchanged': bool(independent_mask.dtype == mask.dtype
                               and np.array_equal(independent_mask, mask, equal_nan=True)),
        'max_input_serialization_corner_error_mm': frozen._corner_error(
            constructed_affine, np.asarray(constructed.affine, dtype=np.float64), shape),
        'max_mask_serialization_corner_error_mm': frozen._corner_error(
            constructed_affine, np.asarray(independent.affine, dtype=np.float64), shape),
        'constructed_image_file': CONSTRUCTED_IMAGE, 'constructed_image_sha256': common.sha256_file(targets[0]),
        'independent_mask_file': INDEPENDENT_MASK, 'independent_mask_sha256': common.sha256_file(targets[1]),
        'constructed_image_content_sha256': array_digest(constructed_data),
        'constructed_affine_read_sha256': array_digest(np.asarray(constructed.affine, dtype=np.float64), '<f8'),
        'independent_mask_content_sha256': array_digest(independent_mask),
    }
    # Descriptive, from the declared header only: MIRP 2.4.1 writes the transpose of the (LPS) direction
    # matrix of the declared constructed affine, which leaves the geometry unchanged whenever that matrix is
    # symmetric. The analysis reports what the exports show; this field only supports its interpretation.
    spacing = np.linalg.norm(constructed_affine[:3, :3], axis=0)
    flip = np.diag([-1., -1., 1.])
    direction_lps = flip@constructed_affine[:3, :3]/spacing
    transposed = constructed_affine.copy()
    transposed[:3, :3] = flip@direction_lps.T*spacing
    record['construction']['lps_direction_symmetric'] = bool(np.allclose(direction_lps, direction_lps.T, rtol=0,
                                                                         atol=1e-12))
    record['construction']['corner_shift_if_direction_transposed_mm'] = frozen._corner_error(
        transposed, constructed_affine, shape)
    construction = record['construction']
    if not (construction['array_unchanged'] and construction['mask_unchanged'] and construction['translation_unchanged']
            and construction['image_header']['sform_code'] == 1 and construction['image_header']['qform_code'] == 1
            and construction['mask_header']['sform_code'] == 1 and construction['mask_header']['qform_code'] == 1):
        raise StageError('not_constructible', 'constructed_input_differs_from_specification')

    # Native export, exactly the calls of the frozen script (image only).
    try:
        native = read_image(import_image(image=str(targets[0]), image_modality='mr')[0], to_numpy=False)
        native.write(directory, file_name=EXPORTED_NAME, file_format='nifti')
    except Exception:
        traceback.print_exc()
        raise StageError('failed', 'mirp_export_failed')
    if not targets[2].is_file():
        raise StageError('failed', 'mirp_export_missing')
    exported = nib.load(str(targets[2]))
    exported_affine = np.asarray(exported.affine, dtype=np.float64)
    candidate = Frame(exported.get_fdata(dtype=np.float64), independent_mask.astype(np.int16), exported_affine)
    source = Frame(data.astype(np.float64), mask.astype(np.int16), constructed_affine)
    # verify_operation validates both frames itself; an invalid frame is its 'unavailable' outcome.
    spec = common.identity_spec(source.data.shape)
    record['identity_spec'] = spec
    record['export'] = {
        'exported_file': EXPORTED_IMAGE, 'exported_sha256': common.sha256_file(targets[2]),
        'header': header_record(exported),
        'exported_affine_sha256': array_digest(exported_affine, '<f8'),
        'exported_content_sha256': array_digest(candidate.data, '<f8'),
        # array_exact as in the frozen script (value equality); array_bitwise_equal per Section 12.
        'array_exact': bool(np.array_equal(candidate.data, source.data)),
        'array_bitwise_equal': common.arrays_bitwise_equal(candidate.data, source.data),
        'shape_equal': list(candidate.data.shape) == list(source.data.shape),
        'export_corner_error_mm': frozen._corner_error(exported_affine, constructed_affine, shape),
    }
    try:
        result = verify_operation(source, candidate, spec)
    except Exception as error:
        # A verdict outcome, not a failure of the export: the export exists, so mapping and features still run.
        traceback.print_exc()
        record['verification'] = None
        record['verdict'] = {'status': 'raised', 'exception_type': type(error).__name__, 'max_corner_error_mm': None}
    else:
        record['verification'] = result
        record['verdict'] = {'status': result.get('status'), 'max_corner_error_mm': result.get('max_corner_error_mm')}
    # Private geometry (affines in millimetres); the launcher publishes only hashes and errors.
    record['private_geometry'] = {'source_affine_ras_mm': affine.tolist(), 'rotation': rotation.tolist(),
                                  'constructed_affine_ras_mm': constructed_affine.tolist(),
                                  'constructed_affine_read_ras_mm': np.asarray(constructed.affine).tolist(),
                                  'exported_affine_ras_mm': exported_affine.tolist()}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--plan-private', required=True, type=Path)
    parser.add_argument('--plan-private-sha256', required=True)
    parser.add_argument('--unit', required=True)
    parser.add_argument('--record', required=True, type=Path)
    args = parser.parse_args()
    started, t0 = now(), time.perf_counter()
    record = {'schema': common.MIRP_RECORD_SCHEMA, 'protocol_id': common.PROTOCOL_ID,
              'experiment': common.EXPERIMENT, 'label': common.LABEL, 'stage': 'mirp_export', 'unit': args.unit,
              'worker_started_utc': started, 'state': None, 'reason_code': None}
    exit_code = 0
    try:
        plan, unit = load_plan(args.plan_private, args.plan_private_sha256, args.unit)
        record.update(mirp_version=unit['mirp_version'], environment=unit['environment'], case=unit['case'],
                      source_id=unit['source_id'])
        try:
            identity, frozen = identity_checks(unit, plan)
        except StageError as error:
            record['identity'] = {'identity_checks_pass': False, 'failed_check': error.reason_code}
            raise StageError('failed', 'identity_check_failed')
        except Exception as error:
            # An identity check that cannot be made (import, freeze or harness constants unreadable) has failed.
            traceback.print_exc()
            record['identity'] = {'identity_checks_pass': False, 'exception_type': type(error).__name__}
            raise StageError('failed', 'identity_check_failed')
        record['identity'] = identity
        if not identity['identity_checks_pass']:
            raise StageError('failed', 'identity_check_failed')
        construct_and_export(unit, frozen, record)
        record['state'] = 'completed'
    except StageError as error:
        record.update(state=error.state, reason_code=error.reason_code)
        exit_code = 3 if error.reason_code == 'identity_check_failed' else 4
    except Exception as error:
        traceback.print_exc()
        record.update(state='failed', reason_code='worker_exception', exception_type=type(error).__name__)
        exit_code = 4
    record['worker_finished_utc'] = now()
    record['worker_elapsed_seconds'] = time.perf_counter()-t0
    common.write_json_atomic(args.record, record)
    raise SystemExit(exit_code)


if __name__ == '__main__':
    main()
