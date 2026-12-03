"""E3 comparators, decoder record and activity (REVISION_PROTOCOL.md Sections 8.5 and 8.6).

Runs in ENV_ORACLE, after e3_worker has verified the evaluated checker files and the frozen
scripts/run_sampling_study.py, and has imported radaccord from this repository.

Declaration: fixed from the source (decoded by nibabel, as RadAccord's readers decode it) and the
intended operation of the fault class (e3_design.DECLARATION_RULES); the same for fault and control,
never derived from a candidate. It starts from the frozen run_sampling_study.declaration() (frozen
tolerances 1e-4 mm, 1e-4 intensity, 1e-9 index band) or, for F5, the frozen crop_plan(source, 3).

C1  paired image-mask QA: the frozen run_sampling_study.from_sitk "paired" record (shape, physical
    geometry within 0.0001 mm, finite image and mask, non-empty ROI) on the candidate files decoded
    by SimpleITK (primary decoder); the same checks on the files decoded by nibabel are recorded.
C2  source-aware geometry: the frozen run_sampling_study.source_geometry (declared shape; candidate
    affine within 0.0001 mm at the grid corners of world_map @ source affine @ index_map), applied to
    the candidate image and to the candidate mask (violated if either is); source and candidate
    decoded by the same decoder (SimpleITK primary, nibabel recorded). No voxel values are used.
C3  RadAccord standalone: radaccord.numerics.verify_native_operation (which embeds
    operators.verify_operation as nominal_reference) on the source decoded by
    physical_contracts.read_frame and the candidate decoded by radaccord_sampling._read_candidate;
    both readers refuse conflicting coded qform/sform and non-millimetre units (abstention). The C3
    status is verify_native_operation's (Section 8.5). The readers' candidate image-mask pairing
    checks are recorded (candidate_reader_pairing_all_true) but are not part of the C3 status: the
    image-mask pairing is the subject of C1. In every E3 fault class image and mask headers change
    alike or the reader refuses, so no E3 outcome depends on it.
Default writer (MONAI only): RadAccord's candidate reader is also applied to the files written by
    MONAI's NibabelWriter with its default arguments (no header), and its verdict is recorded.
Activity: fault files against the same producer's control files, decoded independently with nibabel
    and compared with NumPy: any decoded array element differing (bitwise, float64), or a corner
    displacement above 0.0001 mm, makes the fault active.
"""
import time

import nibabel as nib
import numpy as np
import SimpleITK as sitk

from run_sampling_study import (POSITION_ATOL_MM, affine_of, corner_error, crop_plan, declaration, from_sitk,
                                source_geometry)
from physical_contracts import Frame, read_frame
from radaccord_sampling import _read_candidate
from radaccord.numerics import verify_native_operation

import e3_design as design
from producers import common

sitk.ProcessObject.SetGlobalDefaultNumberOfThreads(1)

READER_REASONS = {
    'Conflicting spatial forms are outside this profile.': 'conflicting_qform_sform',
    'Conflicting qform and sform are outside the contract.': 'conflicting_qform_sform',
    'Explicit millimetre spatial units are required.': 'units_not_millimetre',
}
C3_COUNTS = ('violating_intensity_voxels', 'violating_roi_voxels', 'ambiguous_intensity_voxels', 'ambiguous_roi_voxels',
             'nominal_mismatched_intensity_voxels', 'nominal_mismatched_roi_voxels',
             'candidate_voxels_outside_source_support', 'expected_candidate_roi_voxels', 'candidate_roi_voxels')


def reader_reason(error):
    return READER_REASONS.get(str(error), 'reader_exception')


def plain_source_frame(image_path, mask_path):
    """nibabel decoding without acceptance checks (identical fields to physical_contracts.read_frame)."""
    image, mask = nib.load(str(image_path)), nib.load(str(mask_path))
    return Frame(image.get_fdata(), np.asanyarray(mask.dataobj), np.asarray(image.affine, dtype=float), 1)


def build_declaration(fault, producer, source):
    """Fixed from the source and the intended operation (never from a candidate)."""
    if fault == 'F1':
        grid = common.f1_target_grid(source.affine, source.data.shape)
        spec = declaration(grid['index_map'], grid['shape'], 'linear')
        spec['boundary'] = design.F1_BOUNDARY[producer]
        spec['mask_interpolation'] = 'nearest'
    elif fault == 'F5':
        _, _, spec = crop_plan(source, design.CROP_MARGIN_VOXELS)
        spec['boundary'] = 'sitk'
    elif fault in ('F2', 'F3', 'F4', 'F6'):
        spec = declaration(np.eye(4), source.data.shape)
        spec['boundary'] = 'sitk'
    else:
        raise ValueError('Unknown fault class.')
    spec['output_dtype'] = design.output_dtype(fault, producer)
    return spec


def _unavailable(error, stage):
    return {'status': 'unavailable', 'reason_code': stage, 'exception_type': type(error).__name__}


def _combine_geometry(image, mask):
    states = (image['status'], mask['status'])
    return {'status': 'violated' if 'violated' in states else 'satisfied', 'image': image, 'mask': mask}


def comparators_sitk(source_paths, candidate_paths, spec):
    try:
        source_pair = tuple(sitk.ReadImage(str(path)) for path in source_paths)
        source_frame, source_paired = from_sitk(source_pair)
    except Exception as error:  # the decoder could not read the source: both comparators abstain
        failed = _unavailable(error, 'source_not_decoded')
        return failed, dict(failed), {'status': 'unavailable'}
    try:
        candidate_pair = tuple(sitk.ReadImage(str(path)) for path in candidate_paths)
        candidate_frame, paired = from_sitk(candidate_pair)
        mask_frame = Frame(candidate_frame.mask, candidate_frame.mask, affine_of(candidate_pair[1]), 1)
        geometry = _combine_geometry(source_geometry(source_frame, candidate_frame, spec),
                                     source_geometry(source_frame, mask_frame, spec))
    except Exception as error:
        failed = _unavailable(error, 'candidate_not_decoded')
        return failed, dict(failed), source_paired
    return paired, geometry, source_paired


def paired_qa(data, labels, image_affine, mask_affine):
    """The checks of the frozen from_sitk "paired" record, on arrays decoded by another decoder."""
    same_shape = tuple(data.shape) == tuple(labels.shape)
    error = corner_error(image_affine, mask_affine, data.shape) if same_shape else None
    checks = {'same_shape': same_shape, 'same_geometry': error is not None and error <= POSITION_ATOL_MM,
              'finite_image': bool(np.all(np.isfinite(data))), 'finite_mask': bool(np.all(np.isfinite(labels))),
              'nonempty_roi': bool(np.any(labels == 1))}
    return {'status': 'satisfied' if all(checks.values()) else 'violated', 'checks': checks,
            'max_image_mask_corner_error_mm': error}


def comparators_nibabel(source_paths, candidate_paths, spec):
    try:
        source_frame = plain_source_frame(*source_paths)
    except Exception as error:
        failed = _unavailable(error, 'source_not_decoded')
        return failed, dict(failed)
    try:
        image, mask = (nib.load(str(path)) for path in candidate_paths)
        data, labels = image.get_fdata(), np.asanyarray(mask.dataobj)
        paired = paired_qa(data, labels, image.affine, mask.affine)
        geometry = _combine_geometry(source_geometry(source_frame, Frame(data, labels, np.asarray(image.affine), 1), spec),
                                     source_geometry(source_frame, Frame(labels, labels, np.asarray(mask.affine), 1), spec))
    except Exception as error:
        failed = _unavailable(error, 'candidate_not_decoded')
        return failed, dict(failed)
    return paired, geometry


def comparator_c3(source_paths, candidate_paths, spec):
    try:
        source, source_pairing = read_frame(*source_paths)
    except Exception as error:
        return {'status': 'unavailable', 'reason_code': 'source_reader_refusal', 'reader_reason': reader_reason(error),
                'exception_type': type(error).__name__}, {'message': str(error)}
    try:
        candidate, candidate_geometry = _read_candidate(candidate_paths[0], candidate_paths[1], 1)
    except Exception as error:
        return {'status': 'unavailable', 'reason_code': 'candidate_reader_refusal', 'reader_reason': reader_reason(error),
                'exception_type': type(error).__name__}, {'message': str(error)}
    started = time.perf_counter()
    result = verify_native_operation(source, candidate, spec)
    seconds = time.perf_counter() - started
    nominal = result.get('nominal_reference') or {}
    envelope = result.get('numerical_envelope') or {}
    coverage = result.get('coverage') or {}
    summary = {'status': result.get('status'), 'reason': result.get('reason'), 'checks': result.get('checks'),
               'strict_nominal_status': result.get('strict_nominal_status'),
               'nominal_status': nominal.get('status', result.get('status')),
               'max_corner_error_mm': result.get('max_corner_error_mm'),
               'max_intensity_error': result.get('max_intensity_error'),
               'coverage_status': coverage.get('status'), 'feature_reuse': (result.get('feature_reuse') or {}).get('decision'),
               'numerical_envelope_status': envelope.get('status'), 'numerical_profile': envelope.get('profile'),
               'max_coordinate_radius_voxels': envelope.get('max_coordinate_radius_voxels'),
               'source_reader_pairing': source_pairing, 'candidate_reader_geometry': candidate_geometry,
               'candidate_reader_pairing_all_true': bool(all(candidate_geometry.values())),
               'declared_output_dtype': spec.get('output_dtype'),
               'candidate_decoded_dtype': str(candidate.data.dtype), 'verify_seconds': seconds}
    for key in C3_COUNTS:
        summary[key] = result.get(key)
    return summary, {'full_result': result}


def reader_verdict(image_path, mask_path):
    """RadAccord's candidate reader on one file pair: accepted, or refused with its reason (no check is run)."""
    try:
        _read_candidate(str(image_path), str(mask_path), 1)
    except Exception as error:
        return {'reader': 'radaccord_sampling._read_candidate', 'accepted': False, 'reader_reason': reader_reason(error),
                'exception_type': type(error).__name__}
    return {'reader': 'radaccord_sampling._read_candidate', 'accepted': True, 'reader_reason': None}


def decoder_record(image_path, mask_path, reference_affine=None):
    """Affines decoded by nibabel and by SimpleITK for each candidate file (the F4 decoder record)."""
    record = {}
    for role, path in (('image', image_path), ('mask', mask_path)):
        header = common.nifti_header_record(path)
        entry = {'nibabel': header}
        try:
            image = sitk.ReadImage(str(path))
            sitk_affine = affine_of(image)
            entry['sitk'] = {'affine_ras': sitk_affine.tolist(), 'origin_lps': list(image.GetOrigin()),
                             'spacing': list(image.GetSpacing()), 'direction_lps': list(image.GetDirection()),
                             'pixel_type': image.GetPixelIDTypeAsString()}
            entry['sitk_minus_nibabel_corner_error_mm'] = corner_error(sitk_affine, np.asarray(header['nibabel_affine']),
                                                                       header['shape'][:3])
            if reference_affine is not None:
                entry['sitk_minus_expected_corner_error_mm'] = corner_error(sitk_affine, reference_affine,
                                                                            header['shape'][:3])
        except Exception as error:
            entry['sitk'] = {'status': 'unavailable', 'exception_type': type(error).__name__}
        if reference_affine is not None:
            entry['nibabel_minus_expected_corner_error_mm'] = corner_error(np.asarray(header['nibabel_affine']),
                                                                           reference_affine, header['shape'][:3])
        record[role] = entry
    return record


def activity(fault_paths, control_paths):
    roles = {}
    for role, fault_path, control_path in (('image', fault_paths[0], control_paths[0]),
                                           ('mask', fault_paths[1], control_paths[1])):
        fault, control = nib.load(str(fault_path)), nib.load(str(control_path))
        a = np.ascontiguousarray(fault.get_fdata(dtype=np.float64))
        b = np.ascontiguousarray(control.get_fdata(dtype=np.float64))
        same_shape = a.shape == b.shape
        entry = {'shape_fault': list(a.shape), 'shape_control': list(b.shape), 'same_shape': same_shape}
        if same_shape:
            differing = int(np.count_nonzero(a.view(np.uint64) != b.view(np.uint64)))
            displacement = corner_error(fault.affine, control.affine, a.shape)
            with np.errstate(invalid='ignore'):
                entry['max_abs_value_difference'] = float(np.nanmax(np.abs(a - b))) if a.size else 0.0
            if role == 'mask':
                entry['changed_roi_membership_voxels'] = int(np.count_nonzero((a == 1) != (b == 1)))
            entry.update(differing_elements=differing, max_corner_displacement_mm=displacement,
                         arrays_differ=differing > 0, geometry_differs=displacement > design.GEOMETRY_TOLERANCE_MM)
        else:
            entry.update(differing_elements=None, max_corner_displacement_mm=None, arrays_differ=True,
                         geometry_differs=True)
        roles[role] = entry
    active = any(entry['arrays_differ'] or entry['geometry_differs'] for entry in roles.values())
    return {'active': bool(active), 'image': roles['image'], 'mask': roles['mask'],
            'definition': 'Active if any decoded array element (image or mask, float64, bitwise) differs from the same '
                          "producer's control output, or the physical geometry differs by more than 0.0001 mm at the "
                          'grid corners; decoded with nibabel, compared with NumPy.'}


def check_arm(fault, producer, arm, source_paths, candidate_paths, control_paths=None, default_writer_paths=None):
    """All comparators for one arm; returns (public record, private record)."""
    source = plain_source_frame(*source_paths)
    spec = build_declaration(fault, producer, source)
    expected_affine = np.asarray(spec['world_map']) @ source.affine @ np.asarray(spec['index_map'])
    started = time.perf_counter()
    c1_sitk, c2_sitk, source_paired_sitk = comparators_sitk(source_paths, candidate_paths, spec)
    c1_nibabel, c2_nibabel = comparators_nibabel(source_paths, candidate_paths, spec)
    c3, c3_private = comparator_c3(source_paths, candidate_paths, spec)
    decoders = decoder_record(candidate_paths[0], candidate_paths[1], expected_affine)
    labels = np.unique(np.asanyarray(nib.load(str(source_paths[1])).dataobj))
    record = {'arm': arm, 'declaration': spec, 'expected_affine_ras': expected_affine.tolist(),
              'source_mask_values': [float(v) for v in labels[:16]], 'source_mask_value_count': int(labels.size),
              'source_mask_binary': bool(np.all(np.isin(labels, (0, 1)))),
              'c1': {'sitk': c1_sitk, 'nibabel': c1_nibabel}, 'c2': {'sitk': c2_sitk, 'nibabel': c2_nibabel},
              'c3': c3, 'decoders': decoders, 'source_paired_sitk': source_paired_sitk}
    if control_paths is not None:
        record['activity'] = activity(candidate_paths, control_paths)
    if default_writer_paths is not None:
        record['default_writer_reader'] = {**reader_verdict(*default_writer_paths),
                                           'headers': {'image': common.nifti_header_record(default_writer_paths[0]),
                                                       'mask': common.nifti_header_record(default_writer_paths[1])}}
    outcome = design.fault_outcome if arm == 'fault' else design.control_outcome
    record['outcomes'] = {'C1': {decoder: outcome(record['c1'][decoder].get('status')) for decoder in design.DECODERS},
                          'C2': {decoder: outcome(record['c2'][decoder].get('status')) for decoder in design.DECODERS},
                          'C3': outcome(c3.get('status'))}
    record['check_seconds'] = time.perf_counter() - started
    return common.json_safe(record), common.json_safe(c3_private)
