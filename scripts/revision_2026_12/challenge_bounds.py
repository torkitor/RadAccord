"""Array-returning wrapper of the frozen anatomical-challenge witness (REVISION_PROTOCOL.md Section 6.1).

software/sampling_contracts.py::sampling_witness returns counts only. witness_arrays() runs the same input
validation and the same per-block loop, calls the frozen helpers _sample and _boundary_options unchanged,
and keeps the per-voxel arrays: nominal (floor(q + 1/2)) membership, ambiguous membership, ambiguous
intensity and the nominal mismatches. It then calls sampling_witness itself on the same inputs; the counts
derived from the arrays must equal the witness's own counts.

regenerate() reproduces one challenge candidate with the frozen producer, scripts/run_sampling_study.py,
calling its functions unchanged in the order of run_volume: crop_plan with MARGIN (= 6 source voxels around
the ROI bounding box), to_sitk, SimpleITK RegionOfInterest, from_sitk, the grid of the isotropic cases (size
floor((n - 1) / ratio) + 1, origin and direction kept), declaration and resample. run_volume itself is not
called because it also produces the other challenge cases.

Gates (Section 6.1): the regeneration gate (recorded candidate_roi_voxels exactly; recorded candidate ROI mean
and population variance within 1e-9 relative) and the witness gate (recorded ambiguous_roi_voxels exactly,
0 nominal mismatch). The stricter reading adds, as separately reported criteria: the regenerated declaration,
working-crop shape and candidate shape equal to the recorded ones; the recorded ambiguous_intensity_voxels and
status reproduced; and L subset of the realised mask subset of U.
"""
import hashlib
import json
from pathlib import Path

import numpy as np

GRIDS = {'isotropic_0p8mm': 0.8, 'isotropic_1mm': 1., 'isotropic_2mm': 2.}
RELATIVE_TOLERANCE = 1e-9
COUNT_KEYS = ('nominal_mismatched_intensity_voxels', 'nominal_mismatched_roi_voxels', 'ambiguous_intensity_voxels',
              'ambiguous_roi_voxels', 'violating_intensity_voxels', 'violating_roi_voxels',
              'candidate_voxels_outside_source_support')


def frozen_modules():
    """The frozen producer and witness modules, imported as scripts/run_sampling_study.py imports them."""
    import run_sampling_study
    import sampling_contracts
    return run_sampling_study, sampling_contracts


def regenerate(rss, source, grid):
    """One candidate of the anatomical challenge, regenerated with the frozen producer functions."""
    sitk = rss.sitk
    millimetres = GRIDS[grid]
    if rss.MARGIN != 6:
        raise ValueError('The frozen working-crop margin differs from 6 source voxels.')
    start, size, crop_spec = rss.crop_plan(source, rss.MARGIN)
    full_pair = rss.to_sitk(source)
    working_pair = tuple(sitk.RegionOfInterest(image, size, start) for image in full_pair)
    working, working_paired = rss.from_sitk(working_pair)
    ratio = millimetres / np.asarray(working_pair[0].GetSpacing())
    shape = np.floor((np.asarray(working.data.shape) - 1) / ratio).astype(int) + 1
    b = np.eye(4)
    b[:3, :3] = np.diag(ratio)
    spec = rss.declaration(b, shape, 'linear')
    pair = rss.resample(working_pair, shape, [millimetres] * 3)
    candidate, paired = rss.from_sitk(pair)
    return {'working': working, 'working_pair': working_pair, 'working_paired': working_paired,
            'crop_start': [int(x) for x in start], 'crop_size': [int(x) for x in size], 'crop_spec': crop_spec,
            'spec': spec, 'pair': pair, 'candidate': candidate, 'candidate_paired': paired,
            'moments': rss.moments(candidate)}


def witness_arrays(sc, source, observed, spec):
    """Per-voxel arrays of sampling_witness, computed with its frozen helpers; arrays are XYZ."""
    source.validate()
    sc._validate_observed(observed)
    b = sc._affine(spec['index_map'], 'index_map')
    world = sc._affine(spec.get('world_map', np.eye(4)), 'world_map')
    shape = tuple(int(n) for n in spec['candidate_shape'])
    interpolation = spec['interpolation']
    if interpolation not in ('nearest', 'linear') or observed.data.shape != shape:
        raise ValueError('The candidate is outside the witness domain.')
    outside = sc._real(spec['outside_value'], 'outside_value')
    gain = sc._real(spec.get('intensity_gain', 1.), 'intensity_gain', positive=True)
    offset = sc._real(spec.get('intensity_offset', 0.), 'intensity_offset')
    intensity_atol = sc._real(spec['intensity_atol'], 'intensity_atol', nonnegative=True)
    boundary_atol = sc._real(spec.get('index_boundary_atol', 1e-9), 'index_boundary_atol', nonnegative=True)
    sc._validate_observed(sc.Frame(observed.data, observed.mask, world @ source.affine @ b, observed.label))
    arrays = {key: np.zeros(shape, dtype=bool) for key in (
        'nominal_roi', 'amb_roi', 'amb_int', 'nominal_mismatch_roi', 'nominal_mismatch_intensity',
        'violating_roi', 'violating_intensity', 'outside_support', 'realised_roi')}
    arrays['expected'] = np.zeros(shape, dtype=float)
    with np.errstate(over='raise', invalid='raise'):
        for indices in sc._blocks(shape):
            index = tuple(indices)
            coordinates = b[:3, :3] @ indices + b[:3, 3, None]
            expected, selected, _ = sc._sample(source, coordinates, interpolation, outside, gain, offset)
            actual = observed.data[index]
            actual_roi = observed.mask[index] == observed.label
            bad_i = np.abs(actual - expected) > intensity_atol
            bad_r = actual_roi != selected
            ai, ar, ci, cr = sc._boundary_options(source, coordinates, interpolation, outside, gain, offset,
                                                  boundary_atol, actual, actual_roi, intensity_atol)
            size = np.asarray(source.data.shape)[:, None]
            arrays['nominal_roi'][index] = selected
            arrays['amb_roi'][index] = ar
            arrays['amb_int'][index] = ai
            arrays['nominal_mismatch_roi'][index] = bad_r
            arrays['nominal_mismatch_intensity'][index] = bad_i
            arrays['violating_intensity'][index] = np.where(ai, ~ci, bad_i)
            arrays['violating_roi'][index] = np.where(ar, ~cr, bad_r)
            arrays['outside_support'][index] = ~np.all((coordinates >= -0.5) & (coordinates < size - 0.5), axis=0)
            arrays['realised_roi'][index] = actual_roi
            arrays['expected'][index] = expected
    arrays['L'] = arrays['nominal_roi'] & ~arrays['amb_roi']
    arrays['U'] = arrays['nominal_roi'] | arrays['amb_roi']
    counts = {'nominal_mismatched_intensity_voxels': int(np.count_nonzero(arrays['nominal_mismatch_intensity'])),
              'nominal_mismatched_roi_voxels': int(np.count_nonzero(arrays['nominal_mismatch_roi'])),
              'ambiguous_intensity_voxels': int(np.count_nonzero(arrays['amb_int'])),
              'ambiguous_roi_voxels': int(np.count_nonzero(arrays['amb_roi'])),
              'violating_intensity_voxels': int(np.count_nonzero(arrays['violating_intensity'])),
              'violating_roi_voxels': int(np.count_nonzero(arrays['violating_roi'])),
              'candidate_voxels_outside_source_support': int(np.count_nonzero(arrays['outside_support'])),
              'expected_candidate_roi_voxels': int(np.count_nonzero(arrays['nominal_roi'])),
              'candidate_roi_voxels': int(np.count_nonzero(arrays['realised_roi']))}
    witness = sc.sampling_witness(source, observed, spec)
    agreement = {key: counts[key] == witness.get(key) for key in COUNT_KEYS}
    agreement['candidate_roi_voxels'] = counts['candidate_roi_voxels'] == witness['coverage']['candidate_roi_voxels']
    agreement['expected_candidate_roi_voxels'] = \
        counts['expected_candidate_roi_voxels'] == witness['coverage']['expected_candidate_roi_voxels']
    return arrays, counts, {'status': witness['status'], 'counts_agree_with_arrays': agreement,
                            'coverage_status': witness['coverage']['status']}


def relative_close(value, recorded, tolerance=RELATIVE_TOLERANCE):
    if value is None or recorded is None:
        return False
    return abs(float(value) - float(recorded)) <= tolerance * abs(float(recorded))


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':'), allow_nan=False)


def regeneration_gate(regenerated, frozen):
    """Section 6.1 item 1, with the stricter identity criteria reported separately."""
    moments = regenerated['moments'] or {}
    statistics = frozen['voxel_statistics_candidate']
    recorded_roi = frozen['sampling']['candidate_roi_voxels']
    protocol = {'candidate_roi_voxels_exact': moments.get('roi_voxels') == recorded_roi == statistics['roi_voxels'],
                'mean_within_1e-9_relative': relative_close(moments.get('mean'), statistics['mean']),
                'population_variance_within_1e-9_relative': relative_close(moments.get('population_variance'),
                                                                           statistics['population_variance'])}
    identity = {'declaration_equal_recorded': canonical(regenerated['spec']) == canonical(frozen['declaration']),
                'working_crop_shape_equal_recorded': list(regenerated['working'].data.shape) == frozen['source_shape'],
                'candidate_shape_equal_recorded': list(regenerated['candidate'].data.shape) == frozen['candidate_shape']}
    return {'protocol_criteria': protocol, 'identity_criteria': identity,
            'passed': all(protocol.values()) and all(identity.values()),
            'regenerated': {'roi_voxels': moments.get('roi_voxels'), 'mean': moments.get('mean'),
                            'population_variance': moments.get('population_variance'),
                            'candidate_shape': list(regenerated['candidate'].data.shape),
                            'working_crop_shape': list(regenerated['working'].data.shape)}}


def witness_gate(counts, witness, arrays, frozen):
    """Section 6.1 item 2, with the stricter criteria reported separately."""
    recorded = frozen['sampling']
    protocol = {'ambiguous_roi_voxels_exact': counts['ambiguous_roi_voxels'] == recorded['ambiguous_roi_voxels'],
                'nominal_mismatched_roi_voxels_zero': counts['nominal_mismatched_roi_voxels'] == 0,
                'nominal_mismatched_intensity_voxels_zero': counts['nominal_mismatched_intensity_voxels'] == 0}
    strict = {'recorded_nominal_mismatches_zero': recorded['nominal_mismatched_roi_voxels'] == 0
                                                  and recorded['nominal_mismatched_intensity_voxels'] == 0,
              'ambiguous_intensity_voxels_exact':
                  counts['ambiguous_intensity_voxels'] == recorded['ambiguous_intensity_voxels'],
              'array_counts_equal_frozen_witness': all(witness['counts_agree_with_arrays'].values()),
              'frozen_witness_status_equal_recorded': witness['status'] == recorded['status'],
              'violations_zero': counts['violating_roi_voxels'] == 0 and counts['violating_intensity_voxels'] == 0,
              'L_subset_realised_subset_U': bool(not np.any(arrays['L'] & ~arrays['realised_roi'])
                                                 and not np.any(arrays['realised_roi'] & ~arrays['U']))}
    return {'protocol_criteria': protocol, 'strict_criteria': strict,
            'passed': all(protocol.values()) and all(strict.values())}


def sha256_file(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def mask_image(sitk, array_xyz, reference):
    """uint8 SimpleITK mask on the reference grid from an XYZ boolean array."""
    image = sitk.GetImageFromArray(np.ascontiguousarray(np.asarray(array_xyz, dtype=np.uint8).transpose(2, 1, 0)))
    image.CopyInformation(reference)
    return image


def write_checked(sitk, image, path, array_digest):
    """Write NIfTI, re-read it and require the re-read array to equal the written one bit for bit."""
    written = sitk.GetArrayFromImage(image)
    sitk.WriteImage(image, str(path), True)
    reread_image = sitk.ReadImage(str(path))
    reread = sitk.GetArrayFromImage(reread_image)
    equal = written.dtype == reread.dtype and written.shape == reread.shape and \
        np.array_equal(written, reread, equal_nan=written.dtype.kind == 'f')
    geometry = {name: float(np.max(np.abs(np.asarray(getattr(image, name)()) - np.asarray(getattr(reread_image, name)()))))
                for name in ('GetOrigin', 'GetSpacing', 'GetDirection')}
    dtype = '<f8' if written.dtype.kind == 'f' else 'u1'
    return {'file': Path(path).name, 'sha256': sha256_file(path), 'pixel_type': image.GetPixelIDTypeAsString(),
            'array_digest': array_digest(written.transpose(2, 1, 0), dtype), 'reread_array_equal': bool(equal),
            'reread_geometry_max_abs_difference': geometry, 'size': list(image.GetSize())}
