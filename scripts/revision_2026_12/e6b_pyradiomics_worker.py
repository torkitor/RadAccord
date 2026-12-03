"""E6b PyRadiomics stage (REVISION_PROTOCOL.md Section 11.2), run in ENV_PYR through -I.

    python -I -B -X utf8 e6b_pyradiomics_worker.py --plan-private P --plan-private-sha256 H --unit U --record R
        [--mirp-record M --mirp-record-sha256 S]

One fresh process per extraction. The revision harness is imported for its gates and its lossless
storage of native outputs: the evaluated checker files are verified against the revision freeze, the
ENV_PYR package inventory against the one bound at the freeze, and radaccord and the frozen study
helpers must be imported from this repository (Sections 1.2 and 1.3); every file the run executes must
have the SHA-256 recorded in the plan before the first worker (Section 1.4). NumPy, SimpleITK and the
harness are imported inside the worker's error handling. A failed import, a harness gate that detects a
mismatch (the gates raise ValueError) or any other failed identity check is reported as
identity_check_failed (exit code 3), on which the launcher stops the run (Section 1.2). PyRadiomics
3.0.1 runs the frozen identity_mr configuration of protocol/prospective_operational/coverage_plan.json
with label 1; the 107 non-diagnostic values are kept privately with the lossless encoding of the
revision harness.

Source unit: one extraction on (source image, source mask), the frozen crop pair, for the 2.4.2 control.

Export unit (after its MIRP stage completed):
  * the exported image and the independent mask (source mask with header A_theta) are read with
    SimpleITK after their SHA-256 values are checked against the MIRP stage record;
  * the independent mask is resampled onto the exported image grid in world coordinates:
    sitk.Resample(mask, exported, identity transform, nearest neighbour, default 0, mask pixel type).
    This runs here, in the SimpleITK of the PyRadiomics environment and in the same process as the
    extraction, so the mapped mask carries exactly the exported grid that PyRadiomics receives and is
    not serialised in between;
  * control comparisons: exported array equal to the source array bitwise (Section 12: both as float64,
    signed zero distinguished, NaN positions identical; the value comparison is recorded beside it) and
    mapped mask equal to the source mask (shape, dtype and values);
  * Dice between the mapped and source masks (label 1, voxelwise on the common index grid; the exported
    array is the source array, so a voxel index denotes the same image content in both), and the ROI
    centroid shift: the difference of the two index-space centroids mapped to millimetres with the
    source grid (direction and spacing);
  * PyRadiomics on (exported image, mapped mask). If the extraction fails, for example because the
    mapped ROI is empty, the mapping measurements are kept and the unit fails with a reason code.
The record is path-free; exception messages go to the private log only.
"""
import sys

if __name__ == '__main__' and not (sys.flags.isolated and sys.dont_write_bytecode and sys.flags.utf8_mode):
    raise SystemExit('Run with python -I -B -X utf8 (Section 1.2: isolated mode, no __pycache__).')

import os  # noqa: E402

for _variable in ('OMP_NUM_THREADS', 'OPENBLAS_NUM_THREADS', 'MKL_NUM_THREADS', 'NUMEXPR_NUM_THREADS',
                  'ITK_GLOBAL_DEFAULT_NUMBER_OF_THREADS'):
    os.environ[_variable] = '1'

import argparse  # noqa: E402
from copy import deepcopy  # noqa: E402
from datetime import datetime, timezone  # noqa: E402
import importlib.metadata  # noqa: E402
import json  # noqa: E402
import math  # noqa: E402
from pathlib import Path  # noqa: E402
import platform  # noqa: E402
import time  # noqa: E402
import traceback  # noqa: E402

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
import e6b_common as common  # noqa: E402

# Set by load_runtime(), which main() calls inside its error handling.
harness = np = sitk = None


def load_runtime():
    """Import the revision harness (it inserts the repository root and sets one SimpleITK thread), NumPy and SimpleITK."""
    global harness, np, sitk
    import revision_harness
    import numpy
    import SimpleITK
    harness, np, sitk = revision_harness, numpy, SimpleITK


FEATURES_FILE = 'features.json'
MAPPED_MASK = 'mapped_mask.nii.gz'
SOURCE_FEATURES_FILE = 'source_features.json'


class StageError(Exception):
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
    if unit is None:
        raise StageError('failed', 'unit_not_in_plan')
    if harness.config_digest(plan['pyradiomics_config']) != plan['pyradiomics_config_sha256']:
        raise StageError('failed', 'pyradiomics_config_digest_mismatch')
    return plan, unit


def installed_version(name):
    try:
        return importlib.metadata.version(name)
    except importlib.metadata.PackageNotFoundError:
        return None


def identity_checks(plan):
    """Sections 1.2-1.4 for this process; a check that detects a mismatch or cannot be made is a failed check.

    The harness gates raise ValueError on a mismatch; that, or any other exception of a gate, is recorded
    under failed_checks (the message, which can hold a path, goes to the private log).
    """
    record = {'python': platform.python_version(), 'failed_checks': []}

    def gate(name, call):
        try:
            record[name] = call()
        except Exception as error:
            traceback.print_exc()
            record[name] = {'passed': False, 'exception_type': type(error).__name__}
            record['failed_checks'].append(name)
    gate('checker', lambda: harness.checker_hash_gate(harness.REVISION_FREEZE))
    gate('environment_gate', lambda: harness.revision_environment_gate(harness.REVISION_FREEZE, 'pyradiomics'))
    gate('imports', harness.import_locations)

    def pyradiomics_location():
        import radiomics
        return {'inside_running_environment': Path(sys.prefix).resolve() in Path(radiomics.__file__).resolve().parents}
    gate('pyradiomics_import', pyradiomics_location)
    expected_code = {relative: (plan.get('code_sha256') or {}).get(relative) for relative in common.RUN_CODE_FILES}
    record['run_code_files_checked'] = len(expected_code)
    record['run_code_files_changed'] = common.changed_files(ROOT, expected_code)
    record['run_code_unchanged'] = not record['run_code_files_changed']
    record['pyradiomics_version'] = installed_version('pyradiomics')
    record['simpleitk_version'] = installed_version('SimpleITK')
    record['numpy_version'] = installed_version('numpy')
    record['pyradiomics_imported_from_running_environment'] = \
        record['pyradiomics_import'].get('inside_running_environment') is True
    imports = record['imports'] if 'imports' not in record['failed_checks'] else {}
    record['identity_checks_pass'] = bool(
        not record['failed_checks'] and record['checker'].get('all_equal') is True
        and record['environment_gate'].get('environment') == common.PYRADIOMICS_ENVIRONMENT
        and imports and all(isinstance(value, dict) and value.get('inside_repository') is True
                            for value in imports.values())
        and record['pyradiomics_version'] == '3.0.1' and record['simpleitk_version'] == '2.2.1'
        and record['pyradiomics_imported_from_running_environment'] and record['run_code_unchanged']
        and plan.get('label_value') == common.LABEL_VALUE)
    return record


def geometry(image):
    return {'size': [int(value) for value in image.GetSize()], 'spacing': list(image.GetSpacing()),
            'origin': list(image.GetOrigin()), 'direction': list(image.GetDirection()),
            'pixel_type': image.GetPixelIDTypeAsString()}


def read_verified(path, expected_sha256, reason):
    if common.sha256_file(path) != expected_sha256:
        raise StageError('failed', reason)
    try:
        return sitk.ReadImage(str(path))
    except Exception:
        traceback.print_exc()
        raise StageError('failed', reason.replace('sha256_mismatch', 'unreadable'))


def extract(image, mask, config):
    """The direct arm of the revision harness: native PyRadiomics, non-diagnostic values only."""
    from radiomics.featureextractor import RadiomicsFeatureExtractor
    result = RadiomicsFeatureExtractor(deepcopy(config)).execute(image, mask, label=common.LABEL_VALUE)
    return {key: value for key, value in result.items() if not key.startswith('diagnostics_')}


def store_features(path, unit_name, kind, plan, features):
    """Private lossless vector file; returns the public record (digest, counts, file hash, round trip)."""
    if path.exists():
        raise StageError('failed', 'vector_file_exists')
    payload = {'schema': common.FEATURES_SCHEMA, 'protocol_id': common.PROTOCOL_ID, 'unit': unit_name, 'kind': kind,
               'pyradiomics_config_sha256': plan['pyradiomics_config_sha256'], 'label_value': common.LABEL_VALUE,
               'features': harness.native_output_payload(features)}
    data = (json.dumps(payload, separators=(',', ':'), allow_nan=False)+'\n').encode('utf-8')
    with path.open('xb') as handle:
        handle.write(data)
    stored = json.loads(path.read_bytes().decode('utf-8'))
    digest = harness.feature_digest(features)
    return {'file': path.name, 'sha256': common.sha256_bytes(data), 'bytes': len(data), 'digest': digest,
            'count': len(features), 'stored_values_reproduce_digest': harness.payload_digest(stored['features']) == digest,
            'expected_count': common.EXPECTED_PYRADIOMICS_FEATURES,
            'count_as_expected': len(features) == common.EXPECTED_PYRADIOMICS_FEATURES}


def map_mask(independent_mask, exported):
    """Section 11.2: world-coordinate resampling, nearest neighbour, identity transform, default 0."""
    return sitk.Resample(independent_mask, exported, sitk.Transform(3, sitk.sitkIdentity), sitk.sitkNearestNeighbor,
                         0.0, independent_mask.GetPixelID())


def corner_distance_mm(left, right):
    """Largest physical distance between the same corner index of two grids of equal size."""
    size = left.GetSize()
    corners = [(i, j, k) for i in (0, size[0]-1) for j in (0, size[1]-1) for k in (0, size[2]-1)]
    return max(math.dist(left.TransformIndexToPhysicalPoint(corner), right.TransformIndexToPhysicalPoint(corner))
               for corner in corners)


def mask_metrics(mapped_array, source_array, source_mask_image):
    """Dice (label 1) and ROI-centroid shift in mm on the common index grid; None when undefined."""
    if mapped_array.shape != source_array.shape:
        return {'computed': False, 'reason': 'shape_differs'}
    mapped, source = mapped_array == common.LABEL_VALUE, source_array == common.LABEL_VALUE
    n_mapped, n_source = int(np.count_nonzero(mapped)), int(np.count_nonzero(source))
    n_both = int(np.count_nonzero(mapped & source))
    dice = 2.0*n_both/(n_mapped+n_source) if n_mapped+n_source else None
    record = {'computed': True, 'mapped_roi_voxels': n_mapped, 'source_roi_voxels': n_source,
              'intersection_voxels': n_both, 'dice': dice, 'centroid_shift_mm': None,
              'centroid_shift_index_xyz': None}
    if n_mapped and n_source:
        centroid_mapped = np.mean(np.nonzero(mapped), axis=1)[::-1]  # (z, y, x) -> (x, y, z)
        centroid_source = np.mean(np.nonzero(source), axis=1)[::-1]
        point_mapped = source_mask_image.TransformContinuousIndexToPhysicalPoint([float(v) for v in centroid_mapped])
        point_source = source_mask_image.TransformContinuousIndexToPhysicalPoint([float(v) for v in centroid_source])
        record['centroid_shift_mm'] = math.dist(point_mapped, point_source)
        record['centroid_shift_index_xyz'] = [float(value) for value in centroid_mapped-centroid_source]
    return record


def run_source(plan, unit, record):
    directory = Path(unit['unit_dir'])
    image = read_verified(Path(unit['source_image']), unit['source_image_sha256'], 'source_image_sha256_mismatch')
    mask = read_verified(Path(unit['source_mask']), unit['source_mask_sha256'], 'source_mask_sha256_mismatch')
    record['source_hashes_verified'] = True
    record['source_geometry'] = {'image': geometry(image), 'mask': geometry(mask)}
    record['source_arrays'] = {'image_array_sha256': harness_array_digest(sitk.GetArrayViewFromImage(image)),
                               'mask_array_sha256': harness_array_digest(sitk.GetArrayViewFromImage(mask))}
    try:
        features = extract(image, mask, plan['pyradiomics_config'])
    except Exception as error:
        traceback.print_exc()
        record['extraction'] = {'completed': False, 'exception_type': type(error).__name__}
        raise StageError('failed', 'pyradiomics_extraction_failed')
    record['extraction'] = {'completed': True}
    record['features'] = store_features(directory/SOURCE_FEATURES_FILE, unit['unit'], 'source', plan, features)
    if not record['features']['stored_values_reproduce_digest']:
        raise StageError('failed', 'vector_round_trip_failed')


def harness_array_digest(array):
    from radaccord.evidence import array_digest
    return array_digest(np.asarray(array))


def run_mapped(plan, unit, record, mirp_record):
    directory = Path(unit['unit_dir'])
    if mirp_record.get('unit') != unit['unit'] or mirp_record.get('state') != 'completed':
        raise StageError('failed', 'mirp_record_not_completed')
    construction, export = mirp_record['construction'], mirp_record['export']
    image = read_verified(Path(unit['source_image']), unit['source_image_sha256'], 'source_image_sha256_mismatch')
    mask = read_verified(Path(unit['source_mask']), unit['source_mask_sha256'], 'source_mask_sha256_mismatch')
    record['source_hashes_verified'] = True
    exported = read_verified(directory/export['exported_file'], export['exported_sha256'], 'exported_sha256_mismatch')
    independent = read_verified(directory/construction['independent_mask_file'],
                                construction['independent_mask_sha256'], 'independent_mask_sha256_mismatch')
    record['export_hashes_verified'] = True
    mapped = map_mask(independent, exported)
    ones = sitk.Image(independent.GetSize(), sitk.sitkUInt8)+1
    ones.CopyInformation(independent)
    covered = sitk.Resample(ones, exported, sitk.Transform(3, sitk.sitkIdentity), sitk.sitkNearestNeighbor, 0.0,
                            sitk.sitkUInt8)
    exported_array = sitk.GetArrayFromImage(exported)
    source_array = sitk.GetArrayFromImage(image)
    mapped_array = sitk.GetArrayFromImage(mapped)
    source_mask_array = sitk.GetArrayFromImage(mask)
    shapes_equal = exported_array.shape == source_array.shape == mapped_array.shape == source_mask_array.shape
    record['mapping'] = {
        'method': 'sitk.Resample(independent mask, exported image grid, identity transform, sitkNearestNeighbor, '
                  'default 0, mask pixel type)',
        'exported_geometry_sha256': harness.config_digest(geometry(exported)),
        'independent_mask_geometry_sha256': harness.config_digest(geometry(independent)),
        'grid_corner_distance_mm': corner_distance_mm(exported, independent)
        if exported.GetSize() == independent.GetSize() else None,
        'exported_voxels_outside_independent_mask_grid': int(np.count_nonzero(sitk.GetArrayViewFromImage(covered) == 0)),
        'mapped_mask_pixel_type': mapped.GetPixelIDTypeAsString(),
        'source_mask_pixel_type': mask.GetPixelIDTypeAsString(),
        'exported_pixel_type': exported.GetPixelIDTypeAsString(),
        'source_pixel_type': image.GetPixelIDTypeAsString(),
    }
    record['control'] = {
        'shapes_equal': bool(shapes_equal),
        # The gate (Section 12, exactly equal): bitwise on the float64 casts, NaN positions identical.
        'exported_array_equals_source_array': bool(shapes_equal and common.arrays_bitwise_equal(exported_array,
                                                                                                source_array)),
        'exported_array_equals_source_array_by_value': bool(shapes_equal and np.array_equal(
            exported_array.astype(np.float64), source_array.astype(np.float64), equal_nan=True)),
        'mapped_mask_dtype_equals_source_mask_dtype': mapped_array.dtype == source_mask_array.dtype,
        'mapped_mask_equals_source_mask': bool(shapes_equal and mapped_array.dtype == source_mask_array.dtype
                                               and np.array_equal(mapped_array, source_mask_array)),
    }
    record['arrays'] = {'exported_array_sha256': harness_array_digest(exported_array),
                        'mapped_mask_array_sha256': harness_array_digest(mapped_array),
                        'source_array_sha256': harness_array_digest(source_array),
                        'source_mask_array_sha256': harness_array_digest(source_mask_array)}
    record['mask_metrics'] = mask_metrics(mapped_array, source_mask_array, mask)
    mapped_path = directory/MAPPED_MASK
    if mapped_path.exists():
        raise StageError('failed', 'mapped_mask_file_exists')
    sitk.WriteImage(mapped, str(mapped_path), True)
    record['mapped_mask_file'] = {'file': MAPPED_MASK, 'sha256': common.sha256_file(mapped_path)}
    try:
        features = extract(exported, mapped, plan['pyradiomics_config'])
    except Exception as error:
        traceback.print_exc()
        record['extraction'] = {'completed': False, 'exception_type': type(error).__name__}
        raise StageError('failed', 'pyradiomics_extraction_failed')
    record['extraction'] = {'completed': True}
    record['features'] = store_features(directory/FEATURES_FILE, unit['unit'], 'mapped', plan, features)
    if not record['features']['stored_values_reproduce_digest']:
        raise StageError('failed', 'vector_round_trip_failed')


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--plan-private', required=True, type=Path)
    parser.add_argument('--plan-private-sha256', required=True)
    parser.add_argument('--unit', required=True)
    parser.add_argument('--record', required=True, type=Path)
    parser.add_argument('--mirp-record', type=Path)
    parser.add_argument('--mirp-record-sha256')
    args = parser.parse_args()
    started, t0 = now(), time.perf_counter()
    record = {'schema': common.PYRADIOMICS_RECORD_SCHEMA, 'protocol_id': common.PROTOCOL_ID,
              'experiment': common.EXPERIMENT, 'label': common.LABEL, 'unit': args.unit,
              'worker_started_utc': started, 'state': None, 'reason_code': None}
    exit_code = 0
    try:
        try:
            load_runtime()
        except Exception as error:
            traceback.print_exc()
            record['identity'] = {'identity_checks_pass': False, 'failed_checks': ['runtime_import'],
                                  'exception_type': type(error).__name__}
            raise StageError('failed', 'identity_check_failed')
        plan, unit = load_plan(args.plan_private, args.plan_private_sha256, args.unit)
        record['stage'] = 'pyradiomics_source' if unit['kind'] == 'source_extraction' else 'pyradiomics_mapped'
        record.update(source_id=unit['source_id'], case=unit['case'], mirp_version=unit['mirp_version'])
        try:
            identity = identity_checks(plan)
        except Exception as error:
            traceback.print_exc()
            record['identity'] = {'identity_checks_pass': False, 'exception_type': type(error).__name__}
            raise StageError('failed', 'identity_check_failed')
        record['identity'] = identity
        if not identity['identity_checks_pass']:
            raise StageError('failed', 'identity_check_failed')
        if unit['kind'] == 'source_extraction':
            if args.mirp_record is not None:
                raise StageError('failed', 'unexpected_mirp_record')
            run_source(plan, unit, record)
        else:
            if args.mirp_record is None or args.mirp_record_sha256 is None:
                raise StageError('failed', 'mirp_record_missing')
            data = args.mirp_record.read_bytes()
            if common.sha256_bytes(data) != args.mirp_record_sha256:
                raise StageError('failed', 'mirp_record_sha256_mismatch')
            record['mirp_record_sha256'] = args.mirp_record_sha256
            run_mapped(plan, unit, record, json.loads(data.decode('utf-8')))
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
