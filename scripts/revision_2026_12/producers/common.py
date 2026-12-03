"""Helpers shared by the E3 producers and comparators.

Needs only NumPy and nibabel, so it runs in ENV_ORACLE, ENV_TOOLS, ENV_TORCHIO and ENV_PYR.
Arrays are XYZ; NIfTI affines map voxel centres to RAS millimetres. The explicit F1 target grid
and the F5 crop are computed once, here, from the source as decoded by nibabel (the decoding that
RadAccord's readers use), and are then handed to every producer explicitly.
"""
import hashlib
from itertools import product
import json
import math
import os
from pathlib import Path

import numpy as np

GRID_MM = 1.5
MASK_THRESHOLD = 0.5
CROP_MARGIN_VOXELS = 3
SFORM_SHIFT_MM = 5.0
POSITION_ATOL_MM = 1e-4
RAS_LPS = np.diag([-1., -1., 1.])
THREAD_VARIABLES = ('OMP_NUM_THREADS', 'OPENBLAS_NUM_THREADS', 'MKL_NUM_THREADS', 'NUMEXPR_NUM_THREADS',
                    'ITK_GLOBAL_DEFAULT_NUMBER_OF_THREADS')


def single_thread_environment():
    for variable in THREAD_VARIABLES:
        os.environ[variable] = '1'


def sha256_file(path):
    digest = hashlib.sha256()
    with Path(path).open('rb') as stream:
        for block in iter(lambda: stream.read(8 * 1024 * 1024), b''):
            digest.update(block)
    return digest.hexdigest()


def verify_sha256(path, expected, role):
    observed = sha256_file(path)
    if observed != expected:
        raise ValueError(f'The {role} file differs from its recorded SHA-256.')
    return observed


def json_safe(value):
    """JSON form of nested evidence (NumPy scalars and arrays; nonfinite floats as strings)."""
    if value is None or isinstance(value, (str, bool)):
        return value
    if isinstance(value, np.bool_):
        return bool(value)
    if isinstance(value, (int, np.integer)):
        return int(value)
    if isinstance(value, (float, np.floating)):
        number = float(value)
        if math.isfinite(number):
            return number
        return 'nan' if math.isnan(number) else ('inf' if number > 0 else '-inf')
    if isinstance(value, np.ndarray):
        return json_safe(value.tolist())
    if isinstance(value, (list, tuple)):
        return [json_safe(item) for item in value]
    if isinstance(value, dict):
        return {str(key): json_safe(item) for key, item in value.items()}
    if isinstance(value, Path):
        return str(value)
    return repr(value)


def write_json(path, value, exclusive=True):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    text = json.dumps(json_safe(value), indent=1, sort_keys=True, allow_nan=False) + '\n'
    if exclusive:
        with path.open('x', encoding='utf-8', newline='\n') as handle:
            handle.write(text)
    else:
        temporary = path.with_suffix(path.suffix + '.tmp')
        temporary.write_text(text, encoding='utf-8', newline='\n')
        temporary.replace(path)


def spacing_of(affine):
    return np.linalg.norm(np.asarray(affine, dtype=np.float64)[:3, :3], axis=0)


def corner_error(left, right, shape):
    """Maximum physical distance (mm) between two voxel-to-world maps over the grid corners."""
    corners = np.array(list(product(*[(0, int(n) - 1) for n in shape])), dtype=float).T
    left, right = np.asarray(left, dtype=float), np.asarray(right, dtype=float)
    differences = (left[:3, :3] - right[:3, :3]) @ corners + (left[:3, 3] - right[:3, 3])[:, None]
    return float(np.linalg.norm(differences, axis=0).max())


def f1_target_grid(affine, shape, grid_mm=GRID_MM):
    """Explicit isotropic grid: size floor((n-1)s/grid)+1 per axis, origin and direction retained.

    index_map maps candidate indices to source indices (diag(grid/s)); the target affine is
    source_affine @ index_map, so its origin equals the source origin exactly.
    """
    affine = np.asarray(affine, dtype=np.float64)
    shape = np.asarray([int(n) for n in shape], dtype=np.int64)
    spacing = spacing_of(affine)
    size = np.floor((shape - 1) * spacing / grid_mm).astype(np.int64) + 1
    ratio = grid_mm / spacing
    index_map = np.eye(4)
    index_map[:3, :3] = np.diag(ratio)
    target = affine @ index_map
    return {'shape': [int(n) for n in size], 'index_map': index_map, 'affine': target,
            'source_shape': [int(n) for n in shape], 'source_spacing_mm': spacing, 'ratio': ratio,
            'grid_mm': float(grid_mm)}


def f1_target_grid_from_file(image_path):
    import nibabel as nib
    image = nib.load(str(image_path))
    return f1_target_grid(image.affine, image.shape[:3])


def f5_crop_bounds(mask_xyz, label=1, margin=CROP_MARGIN_VOXELS):
    """ROI bounding box plus margin voxels, clipped to the grid (as the frozen crop_plan)."""
    mask_xyz = np.asarray(mask_xyz)
    points = np.argwhere(mask_xyz == label)
    if not len(points):
        raise ValueError('The selected source ROI is empty.')
    start = np.maximum(points.min(axis=0) - margin, 0)
    stop = np.minimum(points.max(axis=0) + margin + 1, mask_xyz.shape)
    return [int(v) for v in start], [int(v) for v in stop - start]


def ras_affine_from_lps_geometry(origin, spacing, direction):
    """RAS affine of an ITK image (identical to the frozen run_sampling_study.affine_of)."""
    affine = np.eye(4)
    affine[:3, :3] = RAS_LPS @ np.asarray(direction, dtype=float).reshape(3, 3) @ np.diag(spacing)
    affine[:3, 3] = RAS_LPS @ np.asarray(origin, dtype=float)
    return affine


def lps_geometry_from_ras_affine(affine):
    affine = np.asarray(affine, dtype=float)
    spacing = spacing_of(affine)
    direction = RAS_LPS @ (affine[:3, :3] / spacing)
    origin = RAS_LPS @ affine[:3, 3]
    return [float(v) for v in origin], [float(v) for v in spacing], [float(v) for v in direction.ravel()]


def nifti_header_record(path):
    """Path-free description of the stored spatial header of one NIfTI file (nibabel)."""
    import nibabel as nib
    image = nib.load(str(path))
    header = image.header
    qform, qcode = header.get_qform(coded=True)
    sform, scode = header.get_sform(coded=True)
    units = header.get_xyzt_units()
    return {'shape': [int(n) for n in image.shape], 'stored_dtype': str(header.get_data_dtype()),
            'xyzt_units': [str(units[0]), str(units[1])], 'qform_code': int(qcode), 'sform_code': int(scode),
            'qform': None if qform is None else np.asarray(qform).tolist(),
            'sform': None if sform is None else np.asarray(sform).tolist(),
            'qform_raw': np.asarray(header.get_qform()).tolist(), 'sform_raw': np.asarray(header.get_sform()).tolist(),
            'nibabel_affine': np.asarray(image.affine).tolist(),
            'scl_slope': json_safe(header['scl_slope'].item()), 'scl_inter': json_safe(header['scl_inter'].item())}


def candidate_files_record(out_image, out_mask):
    return {'image_sha256': sha256_file(out_image), 'mask_sha256': sha256_file(out_mask),
            'image_bytes': Path(out_image).stat().st_size, 'mask_bytes': Path(out_mask).stat().st_size,
            'image_header': nifti_header_record(out_image), 'mask_header': nifti_header_record(out_mask)}
