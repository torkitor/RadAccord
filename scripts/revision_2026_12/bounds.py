"""Admissible alternatives of an unresolved native relationship (REVISION_PROTOCOL.md Section 6.2, Appendix A).

analyse() below is the reference function of Appendix A, verbatim. At import, the SHA-256 of its text
(from "def analyse" to its final return line, UTF-8, LF line endings, one trailing newline) is compared
with the value bound in the protocol, and the module refuses to load on any difference.

The other functions use analyse() and the frozen helpers it calls, unchanged, to build from the retained
source and the stored pre-execution declaration:
  * the retained source frame: PyRadiomics, radaccord.evidence.frame_from_sitk of the crop; MIRP, the
    audit_mirp import path (radaccord/mirp.py) applied to scripts/run_native_study.py::mirp_objects;
  * the declaration re-derived from that source and the frozen configuration;
  * L = nominal_roi & ~amb_roi, U = nominal_roi | amb_roi and M_nom (nominal binary64 membership);
  * the admissible stored intensities lo and hi at amb_int voxels;
  * the K seeded random admissible draws of Section 6.2;
  * the one-voxel, 6-connected erosion and dilation used as positive controls.
Arrays are XYZ. SimpleITK and MIRP objects are ZYX; callers transpose (2, 1, 0) at that boundary.
No native feature is extracted here and no file is written outside the caller's private folder.
"""
import ast
from copy import deepcopy
import hashlib
import io
from pathlib import Path

import numpy as np

ANALYSE_TEXT_SHA256 = '227089ecd07fb5d618b2257f5449fe3650d4dbd500a369377987a7c21ac2044c'
SEED_PREFIX = 'radaccord-revision-2026-12|E1'
K_DRAWS = 20
ARRAY_SCHEMA = 'radaccord-revision-e1-bounds-arrays-1'


def analyse(op, nm, source, spec):
    p = op._parse(source, spec)
    prepared = op._prepare(source, p)
    atol = p['intensity_atol']
    band = p['index_boundary_atol']
    if p['antialias_sigma'] is None:
        data_error = np.zeros(source.data.shape)
    else:
        data, data_error = nm._gaussian_envelope(source.data, p['antialias_sigma'], p['antialias_dtype'],
                                                 p['axis_order'], p['gaussian_truncate'], p['antialias_boundary'])
        if p['antialias_quantisation'] == 'nearest_even':
            lo0, hi0 = nm._cast_interval(data.astype(float), data_error, p['antialias_dtype'])
            lo0, hi0 = nm._quantised_interval(lo0, hi0, p['antialias_quantisation'])
            data = np.rint(data)
            data_error = np.maximum(np.abs(lo0-data.astype(float)), np.abs(hi0-data.astype(float)))
        if not np.array_equal(data, prepared[0]):
            raise RuntimeError('Gaussian envelope and nominal stage differ')
    field_error, tail_max = data_error, 0.
    if p['interpolation'] == 'bspline3':
        field_error, tail_max = nm._coefficient_envelope(prepared[0], data_error, p, prepared[2])
    roi_low, roi_high, mask_aa_max = nm._mask_fields(source, p)
    grad = np.maximum(nm._gradient_limits(roi_low), nm._gradient_limits(roi_high))
    shape = tuple(p['candidate_shape'])
    A = {k: np.zeros(shape, dtype=bool) for k in (
        'nominal_roi', 'amb_roi', 'amb_roi_alt', 'amb_roi_thr', 'hl', 'ai', 'edge', 'outside',
        'tie_x', 'tie_y', 'tie_z')}
    F = {k: np.zeros(shape, dtype=float) for k in ('raw', 'lo', 'hi', 'nominal_value')}
    size = np.asarray(source.data.shape)[:, None]
    coord_max = 0.
    for indices in op.base._blocks(shape):
        idx = tuple(indices)
        q = p['index_map'][:3, :3] @ indices + p['index_map'][:3, 3, None]
        qe = nm._coordinate_radius(source, p, indices, q)
        coord_max = max(coord_max, float(qe.max()))
        values, selected, raw, mask_values, inside = op._sample(prepared, q, p)
        ai, ar, ci, cr = op._alternatives(prepared, q, p, values.astype(float), selected, values,
                                          selected, raw, mask_values)
        lo, hi, radius = nm._image_interval(prepared, field_error, q, qe, p)
        near = ((np.abs(q+.5) <= band) | (np.abs(q-(size-.5)) <= band)) if p['boundary'] == 'sitk' \
            else np.zeros(q.shape, bool)
        if p['interpolation'] == 'nearest':
            near |= np.abs(q-(np.floor(q)+.5)) <= band
        positions = np.flatnonzero(np.any(near, axis=0))
        if positions.size:
            from itertools import product
            for signs in product((-1., 1.), repeat=3):
                shifted = q[:, positions] + np.asarray(signs)[:, None]*near[:, positions]*max(2*band, 1e-14)
                ll, hh, _ = nm._image_interval(prepared, field_error, shifted, qe[:, positions], p)
                lo[positions] = np.minimum(lo[positions], ll)
                hi[positions] = np.maximum(hi[positions], hh)
        low_values, _ = op._interpolate(roi_low, q, 'nearest' if p['mask_skip'] else p['mask_interpolation'], p['mask_boundary'])
        high_values, _ = op._interpolate(roi_high, q, 'nearest' if p['mask_skip'] else p['mask_interpolation'], p['mask_boundary'])
        mask_radius = 2.*nm._gamma(16) + grad @ qe
        lower = op._threshold(low_values-mask_radius-p['mask_threshold_atol'], p)
        upper = op._threshold(high_values+mask_radius+p['mask_threshold_atol'], p)
        A['nominal_roi'][idx] = selected
        A['amb_roi'][idx] = (lower != upper) | ar
        A['amb_roi_alt'][idx] = ar
        A['amb_roi_thr'][idx] = (lower != upper)
        A['hl'][idx] = (hi-lo) > atol
        A['ai'][idx] = ai
        A['edge'][idx] = np.any(near, axis=0)
        A['outside'][idx] = ~inside
        tie = np.abs(q-(np.floor(q)+.5)) <= band
        A['tie_x'][idx], A['tie_y'][idx], A['tie_z'][idx] = tie[0], tie[1], tie[2]
        F['raw'][idx] = raw
        F['lo'][idx] = lo
        F['hi'][idx] = hi
        F['nominal_value'][idx] = values
    A['amb_int'] = A['hl'] | A['ai']
    meta = {'atol': atol, 'band': band, 'coord_max': coord_max, 'tail_max': tail_max,
            'mask_aa_max': mask_aa_max, 'image_aa_max': float(np.max(data_error)),
            'interpolation': p['interpolation'], 'mask_interpolation': p['mask_interpolation'],
            'boundary': p['boundary'], 'output_dtype': p['output_dtype']}
    return p, A, F, meta


def function_text(source_text, name='analyse'):
    """Text of a module-level function, from its def line to its last line, LF endings, one trailing newline."""
    text = source_text.replace('\r\n', '\n').replace('\r', '\n')
    nodes = [node for node in ast.parse(text).body if isinstance(node, ast.FunctionDef) and node.name == name]
    if len(nodes) != 1 or not isinstance(nodes[0].body[-1], ast.Return) or nodes[0].decorator_list:
        raise RuntimeError('The reference function is missing, duplicated or altered.')
    lines = text.split('\n')[nodes[0].lineno-1:nodes[0].end_lineno]
    return '\n'.join(lines)+'\n'


def analyse_text_sha256(path=None):
    path = Path(__file__) if path is None else Path(path)
    return hashlib.sha256(function_text(path.read_bytes().decode('utf-8')).encode('utf-8')).hexdigest()


def verify_analyse(path=None):
    observed = analyse_text_sha256(path)
    if observed != ANALYSE_TEXT_SHA256:
        raise RuntimeError('analyse() differs from Appendix A of the revision protocol; refusing to run.')
    return observed


verify_analyse()


def canonical_equal(left, right):
    """Equality of canonical JSON (radaccord.evidence.config_digest), the form in which reports were stored."""
    from radaccord.evidence import config_digest
    return config_digest(left) == config_digest(right)


FRAME_KEYS = ('frame_sha256', 'image_sha256', 'selected_roi_sha256', 'affine_sha256', 'shape',
              'selected_voxels', 'source_dtype')


def frame_matches(observed, recorded):
    """Every field of a frame record equal to the recorded one (Sections 6.2 and 6.3 gates)."""
    return {key: observed.get(key) == recorded.get(key) for key in FRAME_KEYS}


def pyradiomics_source(image, mask, label=1):
    """Retained PyRadiomics source: the frame audit_pyradiomics builds from the crop pair."""
    from radaccord.evidence import frame_from_sitk
    return frame_from_sitk(image, mask, label)


def pyradiomics_settings(config, label=1):
    """Resolved settings exactly as audit_pyradiomics derives them before execute()."""
    from radiomics.featureextractor import RadiomicsFeatureExtractor
    settings = deepcopy(RadiomicsFeatureExtractor(deepcopy(config)).settings)
    settings['label'] = label
    return settings


def pyradiomics_declaration(source, config, label=1):
    from radaccord.pyradiomics import declare_pyradiomics
    return declare_pyradiomics(source, pyradiomics_settings(config, label))


def mirp_source(pair, modality, identity, config):
    """The audit_mirp import path (radaccord/mirp.py lines 278-300) applied to run_native_study.mirp_objects.

    Returns the retained source frame, the resolved MIRP settings and the retained native image.
    """
    import inspect
    from mirp._data_import.read_data import read_image_and_masks
    from mirp._masks.base_mask import BaseMask
    from mirp.data_import.import_image_and_mask import import_image_and_mask
    from mirp.settings.import_config_parameters import import_configuration_settings
    from radaccord.mirp import _frame
    from run_native_study import mirp_objects
    image, mask = mirp_objects(pair, modality, identity)
    image, mask = deepcopy(image), deepcopy(mask)
    options = deepcopy(config or {})
    if not isinstance(mask, BaseMask):
        options['roi_name'] = '1'
    settings = import_configuration_settings(compute_features=True, **options)
    if len(settings) != 1:
        raise ValueError('multiple_configurations')
    import_keys = inspect.signature(import_image_and_mask).parameters
    source_options = {key: deepcopy(value) for key, value in options.items() if key in import_keys}
    inputs = import_image_and_mask(image=deepcopy(image), mask=deepcopy(mask), **source_options)
    if len(inputs) != 1:
        raise ValueError('multiple_input_images')
    retained_image, retained_masks = read_image_and_masks(
        inputs[0], to_numpy=False, pet_suv_conversion=settings[0].post_process.suv_conversion_type)
    if len(retained_masks) != 1:
        raise ValueError('multiple_or_missing_selected_masks')
    if not np.array_equal(retained_image.get_affine_matrix(), retained_masks[0].roi.get_affine_matrix()):
        raise ValueError('distinct_source_image_and_roi_grids_not_covered')
    return _frame(retained_image, retained_masks[0].roi), settings[0], retained_image


def mirp_declaration(source, settings, retained_image):
    from radaccord.mirp import declare_mirp
    return declare_mirp(source, settings, retained_image.modality,
                        native_spacing=retained_image.image_spacing[::-1])


def bbox(mask):
    points = np.argwhere(mask)
    if not len(points):
        return None
    return [points.min(axis=0).tolist(), points.max(axis=0).tolist()]


def admissible_arrays(A, F):
    """L, U, M_nom and the admissible intensities of Section 6.2, from analyse() output."""
    nominal, ambiguous = A['nominal_roi'], A['amb_roi']
    return {'L': nominal & ~ambiguous, 'U': nominal | ambiguous, 'M_nom': nominal.copy(),
            'amb_roi': ambiguous.copy(), 'amb_int': A['amb_int'].copy(), 'edge': A['edge'].copy(),
            'lo': F['lo'].copy(), 'hi': F['hi'].copy(), 'nominal_value': F['nominal_value'].copy(),
            'raw': F['raw'].copy()}


def contained(lower, middle, upper):
    """L subset of M subset of U, elementwise."""
    lower, middle, upper = (np.asarray(x, dtype=bool) for x in (lower, middle, upper))
    return bool(lower.shape == middle.shape == upper.shape and not np.any(lower & ~middle)
                and not np.any(middle & ~upper))


def draw_seed(slot_id, k):
    """Section 6.2: int.from_bytes(sha256(f"radaccord-revision-2026-12|E1|{slot_id}|{k}").digest()[:8], 'little')."""
    text = f'{SEED_PREFIX}|{slot_id}|{k}'
    return int.from_bytes(hashlib.sha256(text.encode()).digest()[:8], 'little')


def random_draw(slot_id, k, n_roi, n_int):
    """One admissible draw: membership bits for the amb_roi voxels, then lo/hi bits for the amb_int voxels.

    Both lists follow the C order of the XYZ arrays (numpy.flatnonzero). Each bit is generator.random() < 0.5,
    so either value has probability 0.5. True means inside (membership) and hi (intensity).
    """
    generator = np.random.default_rng(draw_seed(slot_id, k))
    return generator.random(int(n_roi)) < .5, generator.random(int(n_int)) < .5


def random_draws(slot_id, n_roi, n_int, count=K_DRAWS):
    membership = np.zeros((count, int(n_roi)), dtype=bool)
    intensity = np.zeros((count, int(n_int)), dtype=bool)
    seeds = []
    for k in range(1, count+1):
        membership[k-1], intensity[k-1] = random_draw(slot_id, k, n_roi, n_int)
        seeds.append(str(draw_seed(slot_id, k)))
    return membership, intensity, seeds


def drawn_mask(lower, ambiguous, bits):
    """M = L with every amb_roi voxel set to its drawn membership."""
    mask = np.array(lower, dtype=bool, copy=True)
    positions = np.flatnonzero(ambiguous)
    if positions.size != np.asarray(bits).size:
        raise ValueError('The membership draw does not match the ambiguous voxels.')
    mask.flat[positions] = np.asarray(bits, dtype=bool)
    return mask


def drawn_image(base, ambiguous, lo, hi, bits):
    """The base image with every amb_int voxel set to lo or hi; values must be exact in the base dtype."""
    image = np.array(base, copy=True)
    positions = np.flatnonzero(ambiguous)
    if positions.size != np.asarray(bits).size:
        raise ValueError('The intensity draw does not match the ambiguous voxels.')
    values = np.where(np.asarray(bits, dtype=bool), np.asarray(hi).flat[positions], np.asarray(lo).flat[positions])
    image.flat[positions] = values
    if not np.array_equal(image.flat[positions].astype(float), values.astype(float)):
        raise ValueError('An admissible intensity is not representable in the realised storage type.')
    return image


def endpoint_image(base, ambiguous, values):
    """The base image with every amb_int voxel set to the given endpoint array (lo or hi)."""
    count = int(np.count_nonzero(ambiguous))
    return drawn_image(base, ambiguous, values, values, np.zeros(count, dtype=bool))


def _shifted(mask, axis, step):
    """mask moved by one voxel along axis; voxels shifted in from outside the array are background."""
    out = np.zeros_like(mask)
    source, target = [slice(None)]*3, [slice(None)]*3
    if step > 0:
        target[axis], source[axis] = slice(1, None), slice(None, -1)
    else:
        target[axis], source[axis] = slice(None, -1), slice(1, None)
    out[tuple(target)] = mask[tuple(source)]
    return out


def erode6(mask):
    """One-voxel erosion with the 6-connected structuring element; outside the array counts as background."""
    mask = np.asarray(mask, dtype=bool)
    out = mask.copy()
    for axis in range(3):
        for step in (1, -1):
            out &= _shifted(mask, axis, step)
    return out


def dilate6(mask):
    """One-voxel dilation with the 6-connected structuring element, within the array."""
    mask = np.asarray(mask, dtype=bool)
    out = mask.copy()
    for axis in range(3):
        for step in (1, -1):
            out |= _shifted(mask, axis, step)
    return out


def float32_midpoint_split(raw):
    """Per value: True where the binary64 value lies exactly on a float32 rounding midpoint (M3a)."""
    raw = np.asarray(raw, dtype=float)
    stored = raw.astype(np.float32)
    nearest = stored.astype(float)
    up = np.nextafter(stored, np.float32(np.inf)).astype(float)
    down = np.nextafter(stored, np.float32(-np.inf)).astype(float)
    midpoint = np.where(raw >= nearest, (nearest+up)/2, (nearest+down)/2)
    return (raw-midpoint) == 0


def crop_coverage(op, source, spec, box, stored=None):
    """Would-be feature-input coverage of a PyRadiomics crop to the given bounding box (operators._coverage)."""
    if box is None:
        return None
    lower, upper = np.asarray(box[0]), np.asarray(box[1])
    crop = deepcopy(spec)
    shift = np.eye(4)
    shift[:3, 3] = lower
    crop['index_map'] = (np.asarray(spec['index_map']) @ shift).tolist()
    crop['candidate_shape'] = (upper-lower+1).tolist()
    coverage = op._coverage(source, op._parse(source, crop))
    out = {'bbox': box, 'shape': crop['candidate_shape'], 'status': coverage['status'],
           'source_roi_voxels': coverage['source_roi_voxels'],
           'source_roi_outside_candidate_fov': coverage['source_roi_outside_candidate_fov'],
           'source_roi_definitely_outside_candidate_fov': coverage['source_roi_definitely_outside_candidate_fov'],
           'source_roi_centres_near_fov_boundary': coverage['source_roi_centres_near_fov_boundary']}
    if stored is not None:
        out['matches_stored_feature_declaration'] = bool(
            np.array_equal(np.asarray(crop['index_map']), np.asarray(stored['index_map']))
            and list(crop['candidate_shape']) == list(stored['candidate_shape']))
    return out


def inside_box(mask, box):
    """Number of True voxels of mask inside the bounding box (inclusive)."""
    if box is None:
        return 0
    lower, upper = box
    return int(np.count_nonzero(mask[lower[0]:upper[0]+1, lower[1]:upper[1]+1, lower[2]:upper[2]+1]))


def summarise(arrays, recorded_counts):
    """Counts, bounding boxes and mechanism details of one slot, compared with the recorded counts."""
    L, U, nominal = arrays['L'], arrays['U'], arrays['M_nom']
    ambiguous_roi, ambiguous_int = arrays['amb_roi'], arrays['amb_int']
    boxes = {'L': bbox(L), 'nominal': bbox(nominal), 'U': bbox(U)}
    counts = {'ambiguous_roi_voxels': int(np.count_nonzero(ambiguous_roi)),
              'ambiguous_intensity_voxels': int(np.count_nonzero(ambiguous_int)),
              'nominal_roi_voxels': int(np.count_nonzero(nominal)), 'L_voxels': int(np.count_nonzero(L)),
              'U_voxels': int(np.count_nonzero(U))}
    equal = {name: {key: counts[key] == values.get(key) for key in ('ambiguous_roi_voxels', 'ambiguous_intensity_voxels')}
             for name, values in recorded_counts.items()}
    width = arrays['hi']-arrays['lo']
    midpoint = float32_midpoint_split(arrays['raw'][ambiguous_int]) if counts['ambiguous_intensity_voxels'] else \
        np.zeros(0, dtype=bool)
    intensity = {
        'inside_bbox_U': inside_box(ambiguous_int, boxes['U']),
        'inside_nominal_roi': int(np.count_nonzero(ambiguous_int & nominal)),
        'on_support_face_or_nn_tie': int(np.count_nonzero(ambiguous_int & arrays['edge'])),
        'storage': int(np.count_nonzero(ambiguous_int & ~arrays['edge'])),
        'exact_float32_midpoint_M3a': int(np.count_nonzero(midpoint)),
        'straddle_M3b': int(np.count_nonzero(~midpoint)),
        'max_width': float(width[ambiguous_int].max()) if counts['ambiguous_intensity_voxels'] else 0.,
        'abs_value_range': ([float(np.abs(arrays['raw'][ambiguous_int]).min()),
                             float(np.abs(arrays['raw'][ambiguous_int]).max())]
                            if counts['ambiguous_intensity_voxels'] else None)}
    return {'counts': counts, 'recorded_counts': recorded_counts, 'counts_equal_recorded': equal,
            'bbox': boxes, 'crop_dependent': boxes['L'] != boxes['U'],
            'ambiguous_roi_outside_bbox_L': int(counts['ambiguous_roi_voxels']-inside_box(ambiguous_roi, boxes['L'])),
            'ambiguous_intensity': intensity}


def replace_file(temporary, target, attempts=10, pause=0.1):
    """os.replace, retried for about one second while the file is briefly held (PermissionError from an indexer or a
    malware scanner on Windows). This is a file-system operation, not a retry of any experiment item."""
    import time
    for attempt in range(attempts):
        try:
            Path(temporary).replace(target)
            return attempt
        except PermissionError:
            if attempt == attempts-1:
                raise
            time.sleep(pause)


def save_arrays(path, arrays):
    """Write the slot arrays (compressed .npz, no pickling) and return the file's SHA-256."""
    buffer = io.BytesIO()
    np.savez_compressed(buffer, **{key: np.asarray(value) for key, value in arrays.items()})
    data = buffer.getvalue()
    path = Path(path)
    temporary = path.with_suffix('.tmp')
    temporary.write_bytes(data)
    replace_file(temporary, path)
    return hashlib.sha256(data).hexdigest()


def load_arrays(path, sha256):
    data = Path(path).read_bytes()
    if hashlib.sha256(data).hexdigest() != sha256:
        raise ValueError('The stored slot arrays differ from their recorded SHA-256.')
    with np.load(io.BytesIO(data), allow_pickle=False) as stored:
        return {key: stored[key] for key in stored.files}
